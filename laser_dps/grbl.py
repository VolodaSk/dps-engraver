# DPS Engraver – doplnok do KiCadu (laser / CNC gravírovanie DPS)
# Copyright (C) 2026 Vladimír Zibura <vladimir.zibura@gmail.com>
# SPDX-License-Identifier: GPL-3.0-or-later
#
# Tento program je slobodný softvér: môžete ho šíriť a/alebo upravovať podľa
# GNU General Public License verzie 3 alebo (podľa vašej voľby) neskoršej,
# ako ju vydala Free Software Foundation. Program je šírený BEZ AKEJKOĽVEK
# ZÁRUKY. Podrobnosti v súbore LICENSE.
"""Komunikácia s GRBL cez USB (sériový port). Posiela G-kód metódou počítania
znakov (plné využitie 128 B buffera GRBL), priebežne pýta stav cez '?'."""
import os
import sys
import threading
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "_vendor"))
import serial  # noqa: E402
from serial.tools import list_ports  # noqa: E402

RX_BUFFER = 127

ERRORS = {
    "1": "chýba písmeno príkazu",
    "2": "chybné číslo",
    "3": "neznámy $ príkaz",
    "8": "príkaz len v stave Idle",
    "9": "G-kód je zamknutý – laser je v alarme, stlač Domov $H alebo Odomknúť $X",
    "15": "posuv mimo pracovnej plochy",
    "20": "nepodporovaný G-kód",
    "22": "chýba rýchlosť F",
    "24": "dva príkazy používajú rovnakú os",
}


def ports():
    return [(p.device, p.description) for p in list_ports.comports()]


def is_network(port):
    p = port.strip().lower()
    return p.startswith("socket://") or (not p.startswith("com") and ("." in p or ":" in p))


class Grbl:
    def __init__(self, on_log=None, on_status=None):
        self.ser = None
        self.on_log = on_log or (lambda t: None)
        self.on_status = on_status or (lambda st: None)
        self._lock = threading.Lock()
        self._reader = None
        self._job = None
        self._pending = []        # dĺžky riadkov čakajúcich na 'ok'
        self._ok_event = threading.Event()
        self.running = False
        self.paused = False
        self.progress = (0, 0)
        self.state = "Odpojené"
        self.pos = (0.0, 0.0, 0.0)
        self.probes = []             # výsledky G38.2 (strojové x, y, z) – autolevel
        self.wco = None              # posun pracovnej nuly G54 (strojové súradnice nuly), z WCO:
        self.pins = ""              # zopnuté vstupy z GRBL (X, Y, Z = koncové spínače, P = sonda ...)
        self.alarm = ""

    # --- spojenie ---
    def connect(self, port, baud=115200):
        self.disconnect()
        if is_network(port):
            # sieťové GRBL (WiFi modul, telnet) – rovnako ako zariadenie „gravirka“ v LightBurne
            url = port if port.startswith("socket://") else "socket://" + port
            if url.count(":") < 2:
                url += ":23"
            self.ser = serial.serial_for_url(url, timeout=0.1)
            time.sleep(0.5)
        else:
            self.ser = serial.Serial(port, baud, timeout=0.1)
            time.sleep(2.0)      # Arduino sa po otvorení portu resetuje
        self.ser.reset_input_buffer()
        self.ser.write(b"\r\n\r\n")
        self._stop_read = False
        self._reader = threading.Thread(target=self._read_loop, daemon=True)
        self._reader.start()
        threading.Thread(target=self._poll_loop, daemon=True).start()

    def disconnect(self):
        self._stop_read = True
        self.running = False
        if self.ser:
            try:
                self.ser.close()
            except Exception:
                pass
        self.ser = None
        self.state = "Odpojené"

    @property
    def connected(self):
        return self.ser is not None and self.ser.is_open

    # --- čítanie ---
    def _read_loop(self):
        buf = b""
        while not self._stop_read and self.ser:
            try:
                buf += self.ser.read(256)
            except Exception as e:
                self.on_log("Chyba portu: %s" % e)
                self.disconnect()
                return
            while b"\n" in buf:
                line, buf = buf.split(b"\n", 1)
                self._handle(line.decode("ascii", "replace").strip())

    def _handle(self, line):
        if not line:
            return
        if line.startswith("<"):
            self._parse_status(line)
            return
        if line == "ok" or line.startswith("error"):
            with self._lock:
                if self._pending:
                    self._pending.pop(0)
            self._ok_event.set()
            if line.startswith("error"):
                code = line.split(":")[-1].strip()
                self.on_log("GRBL: %s – %s" % (line, ERRORS.get(code, "pozri GRBL chybové kódy")))
                if self.running:
                    # chyba počas úlohy – zastav všetko (aj to, čo už je v bufferi GRBL)
                    self.on_log("Úloha zastavená kvôli chybe.")
                    threading.Thread(target=self.stop, daemon=True).start()
            return
        if line.startswith("[PRB:"):
            # výsledok sondy v strojových súradniciach: [PRB:x,y,z:1]
            try:
                xyz, okf = line[5:].rstrip("]").rsplit(":", 1)
                v = tuple(float(a) for a in xyz.split(","))[:3]
                if okf.strip() == "1":
                    self.probes.append(v)
            except ValueError:
                pass
        if line.startswith("ALARM"):
            self.alarm = line
            self.running = False
        self.on_log("GRBL: %s" % line)

    def _parse_status(self, line):
        body = line.strip("<>").split("|")
        self.state = body[0]
        self.pins = ""                      # Pn: chýba, keď nie je nič zopnuté
        for f in body[1:]:
            if f.startswith("Pn:"):
                self.pins = f[3:]
            if f.startswith("WCO:"):
                try:
                    self.wco = tuple(float(v) for v in f[4:].split(","))[:3]
                except ValueError:
                    pass
            if f.startswith(("WPos:", "MPos:")):
                try:
                    self.pos = tuple(float(v) for v in f[5:].split(","))[:3]
                    self.pos_is_mpos = f.startswith("MPos:")
                except ValueError:
                    pass
        self.on_status(self)

    def _poll_loop(self):
        while not self._stop_read and self.ser:
            self.realtime(b"?")
            time.sleep(0.25)

    # --- posielanie ---
    def realtime(self, ch):
        if self.connected:
            try:
                self.ser.write(ch)
            except Exception:
                pass

    def send_line(self, line, wait=True):
        """Jeden riadok mimo úlohy (posuv, nula ...)."""
        if not self.connected:
            return
        line = line.strip()
        data = (line + "\n").encode("ascii", "replace")
        with self._lock:
            self._pending.append(len(data))
            self._ok_event.clear()
        self.ser.write(data)
        self.on_log("> " + line)

    def stream(self, lines, on_done=None):
        if self.running or not self.connected:
            return
        lines = [ln.split(";")[0].strip() for ln in lines]
        lines = [ln for ln in lines if ln]
        self.running = True
        self.paused = False
        self.alarm = ""
        self.progress = (0, len(lines))

        def run():
            sent = 0
            try:
                for i, ln in enumerate(lines):
                    data = (ln + "\n").encode("ascii", "replace")
                    while self.running:
                        with self._lock:
                            free = RX_BUFFER - sum(self._pending)
                            if len(data) <= free:
                                self._pending.append(len(data))
                                break
                        self._ok_event.wait(0.05)
                        self._ok_event.clear()
                    if not self.running:
                        break
                    self.ser.write(data)
                    sent = i + 1
                    self.progress = (sent, len(lines))
                while self.running and self._pending:
                    time.sleep(0.05)
                while self.running and self.state not in ("Idle", "Alarm"):
                    time.sleep(0.1)
            except Exception as e:
                self.on_log("Chyba pri posielaní: %s" % e)
            ok = self.running
            self.running = False
            if on_done:
                on_done(ok)

        threading.Thread(target=run, daemon=True).start()

    def pause(self):
        self.realtime(b"!")
        self.paused = True

    def resume(self):
        self.realtime(b"~")
        self.paused = False

    def stop(self):
        """Okamžité zastavenie: soft reset GRBL (laser zhasne)."""
        self.running = False
        self.realtime(b"!")
        time.sleep(0.1)
        self.realtime(b"\x18")
        with self._lock:
            self._pending.clear()
        self._ok_event.set()
        self.on_log("STOP – GRBL resetovaný")

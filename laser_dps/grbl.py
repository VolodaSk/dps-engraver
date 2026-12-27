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
import json
import socket
import os
import re
import sys
import threading
import time
import urllib.request
import uuid

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "_vendor"))
import serial  # noqa: E402
from serial.tools import list_ports  # noqa: E402

RX_BUFFER = 127
FILE_NAME = "dps_engraver.nc"      # súbor úlohy v pamäti stroja (FluidNC SD / LocalFS)
STORES = (("sd", "/upload", "$SD/Run=/"), ("fs", "/files", "$LocalFS/Run=/"))


def _T(s):
    """Preklad cez i18n balíka (číta sa až pri volaní – po reštarte doplnku platí nový modul)."""
    m = sys.modules.get((__package__ or "") + ".i18n")
    return m.T(s) if m and hasattr(m, "T") else s


def _bytes(v):
    """Veľkosť z JSON WebUI: číslo alebo text '1.44 MB' / '512 B'."""
    if isinstance(v, (int, float)):
        return float(v)
    m = re.match(r"\s*([\d.,]+)\s*([KMG]?)i?B?", str(v), re.I)
    if not m:
        return None
    n = float(m.group(1).replace(",", "."))
    return n * {"": 1, "K": 1024, "M": 1024 ** 2, "G": 1024 ** 3}[m.group(2).upper()]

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
    return [(p.device, p.description) for p in list_ports.grep('USB Serial' if sys.platform == "darwin" else '.')]


PENDANT_PORT = 8023


def local_nets():
    """Siete /24 tohto počítača (napr. ['192.168.0']) – bez loopbacku a APIPA."""
    ips = set()
    try:
        u = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        u.connect(("10.255.255.255", 1))      # nič sa neposiela, len zistí adresu rozhrania
        ips.add(u.getsockname()[0])
        u.close()
    except OSError:
        pass
    try:
        ips.update(socket.gethostbyname_ex(socket.gethostname())[2])
    except OSError:
        pass
    nets = {ip.rsplit(".", 1)[0] for ip in ips if ip.count(".") == 3 and not ip.startswith(("127.", "169.254."))}
    return sorted(nets), ips


def _probe(ip, port, timeout):
    """Jedno zariadenie: (druh, popis) alebo None. Port 23 = GRBL/FluidNC (len dotaz na stav '?',
    nič sa nevykoná a nepríde 'ok'), port 8023 = ovládač CNC Pendant (len pripojenie)."""
    try:
        c = socket.create_connection((ip, port), timeout)
    except OSError:
        return None
    try:
        if port == PENDANT_PORT:
            return ("pendant", "CNC Pendant")
        c.settimeout(0.3)
        buf = b""
        end = time.time() + 1.2
        sent = False
        while time.time() < end:
            if not sent and time.time() > end - 0.9:
                c.sendall(b"?")
                sent = True
            try:
                d = c.recv(512)
                if not d:
                    break
                buf += d
                if b">" in buf and sent:
                    break
            except socket.timeout:
                pass
        txt = buf.decode("ascii", "ignore")
        if "<" in txt and "|" in txt:
            st = txt[txt.index("<") + 1:].split("|")[0]
            kind = "fluidnc" if "fluidnc" in txt.lower() else "grbl"
            return (kind, "GRBL/FluidNC – %s" % st)
        if "grbl" in txt.lower() or "fluidnc" in txt.lower():
            return ("grbl", txt.strip().splitlines()[0][:60])
        return None
    except OSError:
        return None
    finally:
        try:
            c.close()
        except OSError:
            pass


def _is_fluidnc_web(ip):
    """FluidNC má WebUI so zoznamom súborov (/files) – podľa toho sa odlíši od GRBL."""
    try:
        with urllib.request.urlopen("http://%s/files?path=/" % ip, timeout=1.5) as r:
            return "total" in r.read(4096).decode("utf-8", "ignore")
    except Exception:
        return False


def discover(skip=(), timeout=0.4):
    """Prehľadá miestnu sieť (/24): stroje GRBL/FluidNC (Telnet 23) a ovládač (8023).
    skip = adresy 'ip:port', ktoré sa netestujú (už pripojené). Vráti [(ip:port, druh, popis)]."""
    from concurrent.futures import ThreadPoolExecutor
    nets, mine = local_nets()
    jobs = [("%s.%d" % (n, h), p) for n in nets for h in range(1, 255) for p in (23, PENDANT_PORT)]
    jobs = [(ip, p) for ip, p in jobs if ip not in mine and "%s:%d" % (ip, p) not in skip]
    found = []
    with ThreadPoolExecutor(max_workers=96) as ex:
        for (ip, p), r in zip(jobs, ex.map(lambda a: _probe(a[0], a[1], timeout), jobs)):
            if r:
                found.append(["%s:%d" % (ip, p), r[0], r[1]])
    for f in found:
        if f[1] == "grbl" and _is_fluidnc_web(f[0].split(":")[0]):
            f[1] = "fluidnc"
            f[2] = f[2].replace("GRBL/FluidNC", "FluidNC")
        elif f[1] == "grbl":
            f[2] = f[2].replace("GRBL/FluidNC", "GRBL")
    return [tuple(f) for f in found]


def is_network(port):
    p = port.strip().lower()
    return p.startswith("socket://") or (not p.startswith("com") and ("." in p or ":" in p))


_SAFE = re.compile(r"^G0\s*Z(-?[\d.]+)$", re.I)


def split_chunks(lines, limit):
    """Rozdelí G-kód na časti do limit bajtov. Delí sa len za riadkom „G0 Z<bezpečná výška>“
    (fréza hore medzi drážkami), nie v reze. Vráti [bytes, ...] alebo [] keď sa nedá."""
    zs = [float(m.group(1)) for m in (_SAFE.match(ln) for ln in lines) if m]
    if not zs:
        return []
    top = max(zs) * 0.9 if max(zs) > 0 else max(zs)
    head = []
    for ln in lines:                      # úvodné nastavenia (bez pohybu) idú do každej časti
        if ln.upper().startswith(("G21", "G90", "G94", "M3", "G4")):
            head.append(ln)
        else:
            break
    hb = sum(len(h) + 1 for h in head)
    out, cur, size, last_cut = [], [], 0, None
    for ln in lines:
        cur.append(ln)
        size += len(ln) + 1
        m = _SAFE.match(ln)
        if m and float(m.group(1)) >= top:
            last_cut = len(cur)
        if size + hb > limit:
            if not last_cut:
                return []                 # dlhý úsek bez zdvihu – nedá sa deliť
            part, cur = cur[:last_cut], cur[last_cut:]
            out.append(part)
            size = sum(len(x) + 1 for x in cur)
            last_cut = None
            for i, x in enumerate(cur):
                m2 = _SAFE.match(x)
                if m2 and float(m2.group(1)) >= top:
                    last_cut = i + 1
    if cur:
        out.append(cur)
    res = []
    for i, part in enumerate(out):
        pre = [h for h in head if not h.upper().startswith(("M3", "G4"))] if i else []
        res.append(("\n".join(pre + part) + "\n").encode("ascii", "replace"))
    return res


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
        self.host = None             # IP stroja pri sieťovom spojení (HTTP – nahratie súboru)
        self.file_mode = None        # "sd" / "fs", keď stroj beží zo súboru
        self.file_pct = None         # priebeh súboru zo stavu FluidNC (SD:xx.x,...)
        self.file_lost = False       # spojenie stratené počas behu zo súboru (stroj pokračuje)
        self.on_adopt = None         # dialóg: po pripojení beží úloha zo súboru → vráti on_done
        self._nofile = set()         # hostitelia bez úložiska (aby sa to neskúšalo pri každom Štarte)

    # --- spojenie ---
    def connect(self, port, baud=115200):
        self.disconnect()
        if is_network(port):
            # sieťové GRBL (WiFi modul, telnet) – rovnako ako zariadenie „gravirka“ v LightBurne
            url = port if port.startswith("socket://") else "socket://" + port
            if url.count(":") < 2:
                url += ":23"
            self.host = url[len("socket://"):].rsplit(":", 1)[0]
            self.ser = serial.serial_for_url(url, timeout=0.1)
            time.sleep(0.5)
        else:
            self.host = None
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
        if self.running and self.file_mode:
            self.file_lost = True        # stroj ide ďalej zo súboru, len my sme odpojení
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
        pct = None
        for f in body[1:]:
            if f.startswith("SD:"):          # FluidNC beží zo súboru: SD:percent,meno
                try:
                    pct = float(f[3:].split(",")[0])
                except ValueError:
                    pct = 0.0
            if f.startswith("Pn:"):
                self.pins = f[3:]
            if f.startswith("WCO:"):
                try:
                    self.wco = tuple(float(v) for v in f[4:].split(","))[:3]
                    self.wco_t = time.time()
                except ValueError:
                    pass
            if f.startswith(("WPos:", "MPos:")):
                try:
                    self.pos = tuple(float(v) for v in f[5:].split(","))[:3]
                    self.pos_is_mpos = f.startswith("MPos:")
                except ValueError:
                    pass
        self.file_pct = pct
        if pct is not None and not self.running and self.on_adopt:
            # po (opätovnom) pripojení stroj ešte beží zo súboru – znova sledovať priebeh
            done = self.on_adopt()
            self.running = True
            self.file_mode = self.file_mode or "?"
            self.file_lost = False
            threading.Thread(target=self._watch_file, args=(done, True), daemon=True).start()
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

    # --- úloha zo súboru v stroji (FluidNC: SD karta alebo vnútorná pamäť) ---
    def _http(self, path, data=None, ctype=None, timeout=4.0):
        req = urllib.request.Request("http://%s%s" % (self.host, path), data=data)
        if ctype:
            req.add_header("Content-Type", ctype)
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.read().decode("utf-8", "replace")

    def storage(self, ep):
        """Voľné miesto na úložisku stroja: (voľné B, veľkosť starého súboru úlohy) alebo None."""
        try:
            j = json.loads(self._http(ep + "?path=/"))
        except Exception:
            return None
        total, used = _bytes(j.get("total")), _bytes(j.get("used"))
        if not total or used is None:
            return None
        old = 0.0
        for f in j.get("files") or []:
            if str(f.get("name", "")).strip("/") == FILE_NAME:
                old = _bytes(f.get("size")) or 0.0
        return total - used, old

    def upload(self, ep, data):
        """Nahrá súbor úlohy (multipart ako WebUI) a overí jeho veľkosť v zozname súborov."""
        b = "----dpse" + uuid.uuid4().hex
        parts = [
            ("path", None, b"/"),
            ("/" + FILE_NAME + "S", None, str(len(data)).encode()),
            ("myfile[]", "/" + FILE_NAME, data),
        ]
        body = b""
        for name, fname, val in parts:
            body += ("--%s\r\nContent-Disposition: form-data; name=\"%s\"" % (b, name)).encode()
            if fname:
                body += ('; filename="%s"\r\nContent-Type: application/octet-stream' % fname).encode()
            body += b"\r\n\r\n" + val + b"\r\n"
        body += ("--%s--\r\n" % b).encode()
        self._http(ep, body, "multipart/form-data; boundary=" + b, timeout=15 + len(data) / 20000.0)
        st = self.storage(ep)
        return bool(st) and abs(st[1] - len(data)) <= max(64, len(data) * 0.01)

    def run_job(self, lines, on_done=None, use_file=True):
        """Spustí úlohu: keď stroj vie (FluidNC cez WiFi), nahrá G-kód na SD kartu alebo do vnútornej
        pamäte a spustí ho v stroji – výpadok spojenia s PC úlohu nezastaví. Keď sa celý nezmestí,
        pošle ho po častiach (delí sa len pri fréze hore, vreteno medzi časťami beží ďalej).
        Inak (GRBL, USB, vypnuté) posiela riadky ako doteraz."""
        if self.running or not self.connected:
            return
        clean = [ln.split(";")[0].strip() for ln in lines]
        clean = [ln for ln in clean if ln]
        if not use_file or not self.host or self.host in self._nofile:
            self.stream(lines, on_done)
            return
        self.running = True                 # počas nahrávania nič iné nespúšťať
        self.paused = False
        self.alarm = ""
        self.progress = (0, 1000)

        def fallback():
            self.on_log(_T("Úlohu nejde spustiť zo stroja – posielam ju po riadkoch."))
            self.running = False
            if self.connected:
                self.stream(lines, on_done)
            elif on_done:
                on_done(False)

        def finish(ok):
            if ok:
                self.progress = (1000, 1000)
            self.running = False
            self.file_mode = None
            if ok is None:
                self.on_log(_T("Spojenie so strojom stratené – stroj pokračuje zo súboru. "
                               "Po pripojení sa priebeh znova zobrazí."))
            if on_done:
                on_done(ok)

        def go():
            data = ("\n".join(clean) + "\n").encode("ascii", "replace")
            stores = []
            for key, ep, cmd in STORES:
                st = self.storage(ep)
                if st:
                    stores.append((key, ep, cmd, st[0] + st[1]))
            if not stores:
                self._nofile.add(self.host)
                fallback()
                return
            fit = [s_ for s_ in stores if len(data) + 8192 <= s_[3]]
            for key, ep, cmd, _cap in fit:
                r = self._run_file(key, ep, cmd, data, 0, 1000)
                if r == "upload":
                    continue
                finish(r)
                return
            if fit:
                fallback()
                return
            # celé sa nezmestí → po častiach na najväčšie úložisko
            key, ep, cmd, cap = max(stores, key=lambda s_: s_[3])
            chunks = split_chunks(clean, int((cap - 8192) * 0.95))
            if not chunks:
                self.on_log(_T("Úložisko %s: málo miesta (%.0f kB voľných, treba %.0f kB).")
                            % (key.upper(), cap / 1024.0, len(data) / 1024.0))
                fallback()
                return
            total = float(sum(len(c) for c in chunks))
            done_b = 0.0
            for n, c in enumerate(chunks):
                while self.running and self.paused:     # pauza medzi časťami
                    time.sleep(0.2)
                if not self.running:
                    finish(False)
                    return
                self.on_log(_T("Časť %d / %d") % (n + 1, len(chunks)))
                r = self._run_file(key, ep, cmd, c, int(1000 * done_b / total), int(1000 * len(c) / total))
                if r == "upload":
                    self.send_line("M5")                # ďalšia časť sa nenahrala – vreteno stop
                    r = False
                if r is not True:
                    if r is None and n + 1 < len(chunks):
                        self.on_log(_T("Zostávajúce časti (%d–%d) sa neposlali – stroj zastaví po tejto časti.")
                                    % (n + 2, len(chunks)))
                    finish(r)
                    return
                done_b += len(c)
            finish(True)

        threading.Thread(target=go, daemon=True).start()

    def _run_file(self, key, ep, cmd, data, base, span):
        """Nahrá jeden súbor a spustí ho. Vráti True (hotovo), False (chyba/STOP), None (spojenie
        stratené, stroj ide ďalej) alebo "upload" (nahratie zlyhalo, nič sa nespustilo)."""
        if not self.running:
            return False
        self.on_log(_T("Nahrávam úlohu do stroja (%s, %.0f kB)…") % (key.upper(), len(data) / 1024.0))
        try:
            ok = self.upload(ep, data)
        except Exception as e:
            self.on_log(_T("Nahratie zlyhalo: %s") % e)
            ok = False
        if not ok:
            return "upload"
        if not self.running:                    # STOP počas nahrávania
            return False
        self.file_mode = key
        self.file_lost = False
        self.file_pct = None
        self.send_line(cmd + FILE_NAME)
        if base == 0:
            self.on_log(_T("Úloha beží zo stroja (%s) – výpadok spojenia s PC ju nezastaví.") % key.upper())
        return self._watch(base=base, span=span)

    def _watch(self, adopted=False, base=0, span=1000):
        """Sleduje beh súboru v stroji podľa stavu (SD:…), kým sa nevráti do Idle."""
        t0 = time.time()
        seen = adopted
        idle = 0
        while self.running:
            st = self.state
            if self.file_pct is not None or st.startswith(("Run", "Hold")):
                seen = True
                idle = 0
                self.progress = (base + int(span * (self.file_pct or 0.0) / 100.0), 1000)
            elif st.startswith("Alarm"):
                return False
            elif seen and st.startswith("Idle"):
                idle += 1
                if idle >= 8:                   # 2 s v Idle bez SD: → koniec súboru
                    return True
            elif not seen and time.time() - t0 > 15:
                self.on_log(_T("Stroj súbor nespustil."))
                return False
            time.sleep(0.25)
        return None if self.file_lost else False

    def _watch_file(self, on_done, adopted=False):
        """Po opätovnom pripojení: sleduje bežiaci súbor a potom zavolá on_done."""
        ok = self._watch(adopted=adopted)
        if ok:
            self.progress = (1000, 1000)
        self.running = False
        self.file_mode = None
        if on_done:
            on_done(ok if ok is not None else None)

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

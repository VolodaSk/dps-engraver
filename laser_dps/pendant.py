# DPS Engraver – doplnok do KiCadu (laser / CNC gravírovanie DPS)
# Copyright (C) 2026 Vladimír Zibura <vladimir.zibura@gmail.com>
# SPDX-License-Identifier: GPL-3.0-or-later
#
# Tento program je slobodný softvér: môžete ho šíriť a/alebo upravovať podľa
# GNU General Public License verzie 3 alebo (podľa vašej voľby) neskoršej,
# ako ju vydala Free Software Foundation. Program je šírený BEZ AKEJKOĽVEK
# ZÁRUKY. Podrobnosti v súbore LICENSE.
"""Spojenie s ručným ovládačom CNC Pendant (ESP32-C6, firmvér od v0.8.0).

Doplnok sa pripája ako klient na ovládač (TCP, predvolene 192.168.0.12:8023 – nastavenie "pendant").
Ovládač sa vtedy odpojí od FluidNC a všetko posiela cez doplnok (doplnok počíta autolevel, natočenie strany B).

Doplnok -> ovládač (riadky, polia oddelené tabulátorom, len ASCII):
  ST  stav  x  y  z  posuv  piny  beží(0/1)  pauza(0/1)  percent  pripojené(0/1)
  WZ  i  n  názov  tlačidlo  text          (i = -1: sprievodca nie je otvorený; nový riadok v texte = "|")
  MSG text                                  (okno so správou na ovládači)
  LOG text                                  (posledný riadok logu)
  ZR  x  y  z                               (posledná pracovná nula vo strojových súradniciach – obnova po poruche)
Ovládač -> doplnok:
  JOG X 0.100 | JOGSTOP | HOME | UNLOCK | CONNECT | ZERO XY | PROBE | AUTOLEVEL | FRAME | START | PAUSE
  STOP (okamžite, soft reset) | HOLD (krátky STOP: pauza / pokračovať / odomknúť) | WIZ OPEN|PREV|NEXT|DO
  ZREST (obnoviť poslednú nulu X/Y po HOME, bez otázok – potvrdené na ovládači)
"""
import socket
import threading
import time
import unicodedata

import wx

PORT = 8023
JOG_XY, JOG_Z = 1000, 300

_REPL = {"–": "-", "\u2011": "-", "\u00a0": " ", "—": "-", "‹": "<", "›": ">", "▶": ">", "→": "->", "“": '"', "„": '"', "”": '"',
         "×": "x", "°": " st", "Ø": "pr.", "²": "2", "…": "...", "■": "", "❚": "", "💡": "", "⟳": ""}


def ascii_text(t):
    """Displej ovládača má len ASCII písmo – odstráni diakritiku a symboly."""
    t = "".join(_REPL.get(c, c) for c in str(t))
    t = unicodedata.normalize("NFKD", t)
    t = "".join(c for c in t if not unicodedata.combining(c))
    t = t.replace("\t", " ").replace("\r", "").replace("\n", "|").replace('"', "'")
    return t.encode("ascii", "ignore").decode("ascii").strip()


class Link:
    def __init__(self, dlg):
        self.d = dlg
        self.sock = None
        self.lock = threading.Lock()
        self.stop_flag = False
        self.last_wz = None
        self.up = False
        threading.Thread(target=self._loop, daemon=True).start()

    # ---------- sieť ----------
    def _addr(self):
        a = str(self.d.s.get("pendant", "") or "").strip()
        if not a:
            return None
        host, _, port = a.partition(":")
        return host, int(port or PORT)

    def _loop(self):
        buf = b""
        while not self.stop_flag:
            if self.sock is None:
                addr = self._addr()
                if not addr:
                    time.sleep(3)
                    continue
                try:
                    s = socket.create_connection(addr, timeout=2)
                    s.settimeout(0.2)
                    s.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
                    self.sock, buf, self.last_wz, self.up = s, b"", None, True
                    self.last_zr = None
                    wx.CallAfter(self.d.log, "Ovládač (pendant) pripojený: %s:%d" % addr)
                except OSError:
                    time.sleep(3)
                    continue
            try:
                data = self.sock.recv(512)
                if not data:
                    raise OSError("closed")
                buf += data
                while b"\n" in buf:
                    line, buf = buf.split(b"\n", 1)
                    line = line.decode("ascii", "ignore").strip()
                    if line:
                        wx.CallAfter(handle, self.d, line)
            except socket.timeout:
                pass
            except OSError:
                self._drop()

    def _drop(self):
        s, self.sock = self.sock, None
        if s:
            try:
                s.close()
            except OSError:
                pass
        if self.up:
            self.up = False
            try:
                wx.CallAfter(self.d.log, "Ovládač (pendant) odpojený.")
            except Exception:
                pass

    def send(self, *fields):
        if not self.sock:
            return
        line = "\t".join(ascii_text(f) for f in fields) + "\n"
        try:
            with self.lock:
                self.sock.sendall(line.encode("ascii", "ignore"))
        except OSError:
            self._drop()

    def close(self):
        self.stop_flag = True
        self._drop()

    # ---------- stav ----------
    def tick(self):
        """Volá časovač okna (300 ms): stav stroja a krok sprievodcu."""
        if not self.sock:
            return
        d, g = self.d, self.d.g
        wp = getattr(d.status, "wpos", None) or tuple(g.pos)
        wp = tuple(wp) + (0.0,) * 3
        done, total = g.progress
        pct = int(100 * done / total) if total and g.running else 0
        st = g.state if g.connected else "Offline"
        self.send("ST", st.split(":")[0], "%.3f" % wp[0], "%.3f" % wp[1], "%.3f" % wp[2],
                  "0", getattr(g, "pins", "") or "-", int(bool(g.running)), int(bool(g.paused)), pct,
                  int(bool(g.connected)))
        z = (d.s.get("last_zero") or {}).get("cnc" if d.cnc else "laser")
        zr = ("%.3f" % z["x"], "%.3f" % z["y"], "%.3f" % (z.get("z") or 0.0)) if z else None
        if zr and zr != getattr(self, "last_zr", None):
            self.last_zr = zr
            self.send("ZR", *zr)
        wz = self._wizard()
        if wz != self.last_wz:
            self.last_wz = wz
            self.send("WZ", *wz)

    def _wizard(self):
        w = getattr(self.d, "_wiz", None)
        try:
            if w and w.IsShown():
                name, text, lab = w.steps[w.i][:3]
                return (str(w.i), str(len(w.steps)), name, lab or "", text)
        except RuntimeError:
            pass
        return ("-1", "0", "", "", "")

    def log(self, t):
        self.send("LOG", t)

    def message(self, t):
        self.send("MSG", t)


def _wiz(d):
    d.on_wizard()
    return d._wiz


def handle(d, line):
    """Príkaz z ovládača. Okná so správou idú na ovládač, otázky sa potvrdzujú už na ovládači."""
    orig = wx.MessageBox

    def mb(msg, caption="", style=wx.OK, parent=None, *a, **k):
        if style & wx.YES_NO:
            return wx.YES
        d.log(str(msg))
        d.pend.message(msg)
        return wx.OK

    wx.MessageBox = mb
    try:
        _do(d, line.split())
    except Exception as e:
        d.log("Ovládač: chyba – %s" % e)
        d.pend.message("Chyba: %s" % e)
    finally:
        wx.MessageBox = orig


def _do(d, a):
    c = a[0].upper()
    g = d.g
    if c == "PING":
        return
    if c == "CONNECT":
        if not g.connected:
            d.on_connect(None)
        return
    if c in ("HOME", "JOG", "UNLOCK", "ZERO", "PROBE", "AUTOLEVEL", "FRAME", "START", "ZREST") and not g.connected:
        d.on_connect(None)
        if not g.connected:
            return
    if c == "STOP":
        d.on_stop()
        d.log("Ovládač: STOP")
    elif c == "HOLD":
        if g.running:
            d.on_pause(None)
        elif g.state.startswith("Alarm"):
            g.send_line("$X")
        elif g.state.startswith("Hold"):
            g.realtime(b"~")
        else:
            g.realtime(b"\x85")
            g.realtime(b"!")
    elif c == "JOGSTOP":
        g.realtime(b"\x85")
    elif c == "JOG" and len(a) >= 3:
        if g.running or g.state.startswith(("Alarm", "Home")):
            d.pend.message("Stroj je v stave %s - posuv nejde." % g.state)
            return
        ax = a[1].upper()[:1]
        if ax in "XYZ":
            g.send_line("$J=G21 G91 %s%.3f F%d" % (ax, float(a[2]), JOG_Z if ax == "Z" else JOG_XY))
    elif c == "HOME":
        if not g.running:
            g.send_line("$H")
    elif c == "UNLOCK":
        g.send_line("$X")
    elif c == "ZERO":
        d.zero_axes(a[1].upper() if len(a) > 1 else "XY")
    elif c == "PROBE":
        d.probe_z()
    elif c == "ZREST":
        d.restore_zero(pendant=True)
    elif c == "AUTOLEVEL":
        d.autolevel()
    elif c == "FRAME":
        d.log("Ovládač: RÁM")
        if g.running and not getattr(d, "_frame_on", False):
            d.pend.message("Stroj prave pracuje - ram nejde.")
            return
        was = g.running
        d.on_frame(None)          # druhe stlacenie = koniec po tomto kole (ako v doplnku)
        if not was and not g.running and not getattr(d, "_frame_on", False):
            d.pend.message("Ram sa nespustil - pozri log v doplnku na PC.")
    elif c == "START":
        d.on_start(None)
    elif c == "PAUSE":
        if g.running:
            d.on_pause(None)
    elif c == "WIZ" and len(a) > 1:
        w = _wiz(d)
        s = a[1].upper()
        if s == "PREV":
            w.go(w.i - 1)
        elif s == "NEXT":
            w.go(w.i + 1)
        elif s == "DO":
            w.on_do(None)
        d.pend.last_wz = None

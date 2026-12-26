# DPS Engraver – doplnok do KiCadu (laser / CNC gravírovanie DPS)
# Copyright (C) 2026 Vladimír Zibura <vladimir.zibura@gmail.com>
# SPDX-License-Identifier: GPL-3.0-or-later
#
# Tento program je slobodný softvér: môžete ho šíriť a/alebo upravovať podľa
# GNU General Public License verzie 3 alebo (podľa vašej voľby) neskoršej,
# ako ju vydala Free Software Foundation. Program je šírený BEZ AKEJKOĽVEK
# ZÁRUKY. Podrobnosti v súbore LICENSE.
"""3D simulácia CNC: doska, vreteno s nástrojom a prehrávanie G-kódu (play, pauza, rýchlosť, posuvník).
Kreslí sa priamo cez wx (bez OpenGL) – perspektíva počítaná v numpy."""
import math
import re
import time

import numpy as np
import wx

from .i18n import T

_W = re.compile(r"([GXYZFPM])\s*(-?\d*\.?\d+)", re.I)
SPEEDS = (0.25, 0.5, 1.0, 2.0, 5.0, 10.0, 25.0, 50.0, 100.0)

C_BG = wx.Colour(40, 44, 52)
C_COPPER = wx.Colour(196, 120, 60)
C_FR4_SIDE = wx.Colour(150, 140, 80)
C_GROOVE = wx.Colour(222, 205, 150)       # izolácia: odkrytý FR4
C_DEEP = wx.Colour(110, 92, 55)           # výrez / hlboko
C_HOLE = wx.Colour(25, 22, 18)
C_PATH = wx.Colour(95, 105, 120)
C_MOVE = wx.Colour(78, 92, 112)          # presuny / nájazdy (nefrézuje sa) – slabo, bodkovane
C_TOOL = wx.Colour(205, 210, 220)
C_NUT = wx.Colour(200, 170, 90)
C_SPINDLE = wx.Colour(170, 180, 195)
C_TEXT = wx.Colour(230, 232, 236)


def _mt(d, v, acc):
    """Čas pohybu dĺžky d pri max. rýchlosti v a zrýchlení acc (trojuholník / lichobežník)."""
    if d <= 0:
        return 0.0
    if d >= v * v / acc:
        return d / v + v / acc
    return 2.0 * math.sqrt(d / acc)


def parse(lines, s):
    """G-kód → pohyby. Vráti (seg, spindle, total):
    seg = numpy (N, 10): x0 y0 z0 x1 y1 z1 t0 t1 režim(0 presun / 1 posuv) riadok;
    spindle = [(čas, zapnuté)]. Súradnice sú pracovné (bez autolevelu – Z voči povrchu medi)."""
    vmax = max(1.0, float(s.get("max_rate", 1000.0)) / 60.0)
    acc = max(1.0, float(s.get("accel", 100.0)))
    vz = min(vmax, 800.0 / 60.0)
    x = y = 0.0
    z = float(s.get("cnc_safe_z", 2.0))
    f = 100.0
    mode = 0
    absolute = True
    t = 0.0
    seg, spindle = [], [(0.0, False)]
    for idx, raw in enumerate(lines):
        ln = raw.split(";")[0].strip().upper()
        if not ln or ln.startswith(("$", "(")):
            continue
        if any(k in ln for k in ("G53", "G10", "G28", "G92", "G38")):
            continue
        gs, w = [], {}
        for k, v in _W.findall(ln):
            k = k.upper()
            if k == "G":
                gs.append(float(v))
            elif k == "M":
                m = int(float(v))
                if m in (3, 4):
                    spindle.append((t, True))
                elif m in (5, 2, 30):
                    spindle.append((t, False))
            else:
                w[k] = float(v)
        if 91.0 in gs:
            absolute = False
        if 90.0 in gs:
            absolute = True
        if 4.0 in gs:                         # G4 P = čakanie (rozbeh vretena)
            t += max(0.0, w.get("P", 0.0))
            continue
        for g in gs:
            if g in (0.0, 1.0):
                mode = int(g)
        if "F" in w and w["F"] > 0:
            f = w["F"]
        if not any(k in w for k in "XYZ"):
            continue
        nx = (w.get("X", x) if absolute else x + w.get("X", 0.0))
        ny = (w.get("Y", y) if absolute else y + w.get("Y", 0.0))
        nz = (w.get("Z", z) if absolute else z + w.get("Z", 0.0))
        dxy = math.hypot(nx - x, ny - y)
        d = math.sqrt(dxy * dxy + (nz - z) ** 2)
        if d < 1e-9:
            continue
        if mode == 0:
            v = vz if dxy < 1e-6 else vmax
        else:
            v = min(vmax, f / 60.0)
        dur = _mt(d, v, acc)
        seg.append((x, y, z, nx, ny, nz, t, t + dur, mode, idx))
        t += dur
        x, y, z = nx, ny, nz
    arr = np.array(seg, dtype=float) if seg else np.zeros((0, 10))
    return arr, spindle, t


def _hull(pts):
    """Konvexný obal 2D bodov (monotónny reťazec) – pre valce a kužele nástroja."""
    pts = sorted(set(pts))
    if len(pts) < 3:
        return pts

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo, hi = [], []
    for p in pts:
        while len(lo) >= 2 and cross(lo[-2], lo[-1], p) <= 0:
            lo.pop()
        lo.append(p)
    for p in reversed(pts):
        while len(hi) >= 2 and cross(hi[-2], hi[-1], p) <= 0:
            hi.pop()
        hi.append(p)
    return lo[:-1] + hi[:-1]


class Canvas(wx.Panel):
    def __init__(self, parent, sim):
        super().__init__(parent, style=wx.BORDER_NONE)
        self.SetBackgroundStyle(wx.BG_STYLE_PAINT)
        self.sim = sim
        self._drag = None
        self.Bind(wx.EVT_PAINT, self.on_paint)
        self.Bind(wx.EVT_SIZE, lambda e: (self.sim.invalidate(), self.Refresh(), e.Skip()))
        self.Bind(wx.EVT_LEFT_DOWN, lambda e: self._down(e, "rot"))
        self.Bind(wx.EVT_RIGHT_DOWN, lambda e: self._down(e, "pan"))
        self.Bind(wx.EVT_MIDDLE_DOWN, lambda e: self._down(e, "pan"))
        for ev in (wx.EVT_LEFT_UP, wx.EVT_RIGHT_UP, wx.EVT_MIDDLE_UP):
            self.Bind(ev, self._up)
        self.Bind(wx.EVT_MOTION, self._move)
        self.Bind(wx.EVT_MOUSEWHEEL, self._wheel)

    def _down(self, e, kind):
        self._drag = (kind, e.GetPosition())
        if not self.HasCapture():
            self.CaptureMouse()

    def _up(self, _e):
        self._drag = None
        if self.HasCapture():
            self.ReleaseMouse()

    def _move(self, e):
        if not self._drag or not e.Dragging():
            return
        kind, p0 = self._drag
        p = e.GetPosition()
        dx, dy = p.x - p0.x, p.y - p0.y
        self._drag = (kind, p)
        sim = self.sim
        if kind == "rot":
            sim.yaw = (sim.yaw - dx * 0.4) % 360.0
            sim.pitch = min(89.5, max(5.0, sim.pitch + dy * 0.3))
        else:
            k = sim.dist / max(200.0, self.GetSize().height) * 1.2
            r, u, _f = sim.basis()
            sim.target = sim.target - r * dx * k + u * dy * k
        sim.invalidate()
        self.Refresh()

    def _wheel(self, e):
        n = e.GetWheelRotation() / max(1, e.GetWheelDelta())
        self.sim.dist = min(3000.0, max(8.0, self.sim.dist * (0.85 ** n)))
        self.sim.invalidate()
        self.Refresh()

    def on_paint(self, _e):
        dc = wx.AutoBufferedPaintDC(self)
        self.sim.draw(dc, self.GetClientSize())


class Sim3D(wx.Frame):
    def __init__(self, parent, lines, s, job, title, drill_d=None, zshift=0.0, surface=None):
        super().__init__(parent, title=T("3D simulácia – %s") % title, size=(1000, 720),
                         style=wx.DEFAULT_FRAME_STYLE | wx.FRAME_FLOAT_ON_PARENT)
        self.s = s
        # povrch: DPS (meď), hliníkový stôl alebo obetná podložka (zarovnanie stola)
        self.c_top = {"alu": wx.Colour(185, 190, 198), "mdf": wx.Colour(176, 140, 96)}.get(surface, C_COPPER)
        self.drill_d = drill_d               # None = V-fréza, inak priemer vrtáka (vŕtanie)
        self.lines = lines
        self.seg, self.spindle, self.total = parse(lines, s)
        if zshift and len(self.seg):          # povrch = zshift (napr. najvyšší bod stola) → zobrazí sa ako Z 0
            self.seg[:, 2] -= zshift
            self.seg[:, 5] -= zshift
        self.t = 0.0
        self.playing = False
        self.speed_i = SPEEDS.index(5.0)
        self._last = None
        self._cache = None
        self.show_path = True
        self.show_moves = True
        self.thick = float(s.get("pcb_thick", 1.6))
        self.tool_w = float(s.get("cnc_tool_w", 0.13))
        self.iso_d = abs(float(s.get("cnc_depth", 0.05)))
        # doska: polotovar, inak obrys DPS + okraj (ref. diery sú mimo dosky)
        if job is not None and getattr(job, "blank", None):
            bx0, by0, bx1, by1 = job.blank
        elif job is not None:
            gap = float(s.get("reg_gap", 3.0)) + 3.0 if s.get("reg_on") else 3.0
            x0, y0, x1, y1 = job.bounds
            bx0, by0, bx1, by1 = x0 - gap, y0 - gap, x1 + gap, y1 + gap
        else:
            bx0, by0, bx1, by1 = 0.0, 0.0, 50.0, 50.0
        if len(self.seg):                    # aby bola na doske aj celá dráha
            bx0 = min(bx0, float(self.seg[:, [0, 3]].min()) - 1)
            by0 = min(by0, float(self.seg[:, [1, 4]].min()) - 1)
            bx1 = max(bx1, float(self.seg[:, [0, 3]].max()) + 1)
            by1 = max(by1, float(self.seg[:, [1, 4]].max()) + 1)
        self.board = (bx0, by0, bx1, by1)
        size = max(bx1 - bx0, by1 - by0, 10.0)
        self.target = np.array([(bx0 + bx1) / 2.0, (by0 + by1) / 2.0, 0.0])
        self.yaw, self.pitch, self.dist = -60.0, 45.0, size * 1.9 + 120.0
        self._prep()

        p = wx.Panel(self)
        p.SetBackgroundColour(C_BG)
        v = wx.BoxSizer(wx.VERTICAL)
        self.canvas = Canvas(p, self)
        v.Add(self.canvas, 1, wx.EXPAND)
        self.slider = wx.Slider(p, value=0, minValue=0, maxValue=1000)
        self.slider.Bind(wx.EVT_SLIDER, self.on_slider)
        v.Add(self.slider, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.TOP, 6)
        h = wx.BoxSizer(wx.HORIZONTAL)

        def btn(label, fn, w=-1):
            b = wx.Button(p, label=label, size=(w, -1))
            b.Bind(wx.EVT_BUTTON, lambda e: fn())
            h.Add(b, 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 3)
            return b
        btn("⏮", self.to_start, 44)
        self.b_play = btn(T("▶ Prehrať"), self.toggle, 110)
        btn("⏭", self.to_end, 44)
        h.AddSpacer(12)
        btn("−", lambda: self.set_speed(-1), 36)
        self.lbl_speed = wx.StaticText(p, label="", size=(110, -1), style=wx.ALIGN_CENTER_HORIZONTAL)
        self.lbl_speed.SetForegroundColour(C_TEXT)
        h.Add(self.lbl_speed, 0, wx.ALIGN_CENTER_VERTICAL)
        btn("+", lambda: self.set_speed(1), 36)
        h.AddSpacer(12)
        btn(T("Pohľad zhora"), lambda: self.view(89.5), -1)
        btn(T("3D pohľad"), lambda: self.view(45.0), -1)
        self.cb_path = wx.CheckBox(p, label=T("Dráha"))
        self.cb_path.SetForegroundColour(C_TEXT)
        self.cb_path.SetValue(True)
        self.cb_path.Bind(wx.EVT_CHECKBOX, lambda e: self._set_path(self.cb_path.GetValue()))
        h.Add(self.cb_path, 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 6)
        self.cb_moves = wx.CheckBox(p, label=T("Presuny"))
        self.cb_moves.SetForegroundColour(C_TEXT)
        self.cb_moves.SetValue(True)
        self.cb_moves.SetToolTip(T("Presuny a nájazdy nad meďou (fréza nereže) – slabo bodkovane."))
        self.cb_moves.Bind(wx.EVT_CHECKBOX, lambda e: self._set_moves(self.cb_moves.GetValue()))
        h.Add(self.cb_moves, 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 6)
        v.Add(h, 0, wx.LEFT | wx.RIGHT, 4)
        self.info = wx.StaticText(p, label="")
        self.info.SetForegroundColour(C_TEXT)
        v.Add(self.info, 0, wx.ALL, 6)
        hint = wx.StaticText(p, label=T("Ľavé tlačidlo = otáčať, pravé = posun, koliesko = zoom. "
                                        "Z je voči povrchu medi (bez autolevelu)."))
        hint.SetForegroundColour(wx.Colour(160, 166, 176))
        v.Add(hint, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 6)
        p.SetSizer(v)
        self.set_speed(0)
        self.timer = wx.Timer(self)
        self.Bind(wx.EVT_TIMER, self.on_timer, self.timer)
        self.Bind(wx.EVT_CLOSE, self.on_close)
        self.timer.Start(40)
        self._update_info()
        if not len(self.seg):
            self.info.SetLabel(T("Žiadny pohyb v G-kóde."))

    # ---------- príprava dát ----------
    def _prep(self):
        seg = self.seg
        n = len(seg)
        self.t1 = seg[:, 7] if n else np.zeros(0)
        zmin = np.minimum(seg[:, 2], seg[:, 5]) if n else np.zeros(0)
        # rezy: posuv pod povrchom medi
        self.cut_idx = np.nonzero((seg[:, 8] == 1) & (zmin < -0.005))[0] if n else np.zeros(0, int)
        depth = -zmin[self.cut_idx] if n else np.zeros(0)
        if self.drill_d:
            w = np.full(len(depth), float(self.drill_d))
        else:                                 # V-fréza 30°: hlbšie = širšie
            w = self.tool_w + 2.0 * np.maximum(0.0, depth - self.iso_d) * math.tan(math.radians(15.0))
        self.cut_w = w
        self.cut_deep = depth > max(0.1, self.iso_d * 2.0 + 0.02)
        # diery: zvislé zanorenia hlbšie ako 0,3 mm (vŕtanie) – zobrazia sa po skončení zanorenia
        holes = {}
        if n:
            vert = (np.abs(seg[:, 0] - seg[:, 3]) < 1e-6) & (np.abs(seg[:, 1] - seg[:, 4]) < 1e-6) & (seg[:, 5] < -0.3)
            for k in np.nonzero(vert)[0]:
                key = (round(seg[k, 3], 3), round(seg[k, 4], 3))
                if key not in holes:
                    holes[key] = seg[k, 7]
        self.holes = sorted(((t_, x_, y_) for (x_, y_), t_ in holes.items()))
        self.hole_t = np.array([h[0] for h in self.holes]) if self.holes else np.zeros(0)
        self.hole_d = float(self.drill_d) if self.drill_d else 0.8

    def invalidate(self):
        self._cache = None

    def _set_path(self, on):
        self.show_path = on
        self.canvas.Refresh()

    def _set_moves(self, on):
        self.show_moves = on
        self.canvas.Refresh()

    # ---------- kamera ----------
    def basis(self):
        y, p = math.radians(self.yaw), math.radians(self.pitch)
        d = np.array([math.cos(p) * math.cos(y), math.cos(p) * math.sin(y), math.sin(p)])   # od cieľa ku kamere
        f = -d
        r = np.cross(f, np.array([0.0, 0.0, 1.0]))
        r /= np.linalg.norm(r)
        u = np.cross(r, f)
        return r, u, f

    def _cam(self, size):
        r, u, f = self.basis()
        eye = self.target - f * self.dist
        focal = size.height / (2.0 * math.tan(math.radians(17.5)))
        return eye, r, u, f, focal, size.width / 2.0, size.height / 2.0

    def project(self, P, cam):
        """Body (N, 3) → obrazovka (N, 2) a hĺbka (N,)."""
        eye, r, u, f, focal, cx, cy = cam
        V = np.asarray(P, dtype=float) - eye
        zc = np.maximum(V @ f, 0.5)
        sx = cx + focal * (V @ r) / zc
        sy = cy - focal * (V @ u) / zc
        return np.stack([sx, sy], axis=1), zc

    def view(self, pitch):
        self.pitch = pitch
        self.invalidate()
        self.canvas.Refresh()

    # ---------- prehrávanie ----------
    def set_speed(self, d):
        self.speed_i = min(len(SPEEDS) - 1, max(0, self.speed_i + d))
        sp = SPEEDS[self.speed_i]
        self.lbl_speed.SetLabel(T("Rýchlosť %s×") % (("%g" % sp).replace(".", ",")))

    def toggle(self):
        if not self.playing and self.t >= self.total:
            self.t = 0.0
        self.playing = not self.playing
        self._last = time.monotonic()
        self.b_play.SetLabel(T("⏸ Pauza") if self.playing else T("▶ Prehrať"))

    def to_start(self):
        self.t = 0.0
        self._refresh()

    def to_end(self):
        self.t = self.total
        self._refresh()

    def on_slider(self, _e):
        self.t = self.total * self.slider.GetValue() / 1000.0
        self._refresh(slider=False)

    def on_timer(self, _e):
        if not self.playing:
            return
        now = time.monotonic()
        dt = now - (self._last or now)
        self._last = now
        self.t = min(self.total, self.t + dt * SPEEDS[self.speed_i])
        if self.t >= self.total:
            self.playing = False
            self.b_play.SetLabel(T("▶ Prehrať"))
        self._refresh()

    def _refresh(self, slider=True):
        if slider and self.total > 0:
            self.slider.SetValue(int(1000 * self.t / self.total))
        self._update_info()
        self.canvas.Refresh()

    def on_close(self, e):
        self.timer.Stop()
        e.Skip()

    def state(self):
        """Poloha nástroja v čase t: (x, y, z, index úseku alebo -1)."""
        if not len(self.seg):
            return 0.0, 0.0, float(self.s.get("cnc_safe_z", 2.0)), -1
        k = int(np.searchsorted(self.t1, self.t, side="left"))
        if k >= len(self.seg):
            s_ = self.seg[-1]
            return s_[3], s_[4], s_[5], len(self.seg) - 1
        s_ = self.seg[k]
        if self.t <= s_[6]:
            return s_[0], s_[1], s_[2], k
        a = (self.t - s_[6]) / max(1e-9, s_[7] - s_[6])
        return s_[0] + (s_[3] - s_[0]) * a, s_[1] + (s_[4] - s_[1]) * a, s_[2] + (s_[5] - s_[2]) * a, k

    def spindle_on(self):
        on = False
        for t_, v in self.spindle:
            if t_ <= self.t + 1e-9:
                on = v
        return on

    def _update_info(self):
        if not len(self.seg):
            return
        x, y, z, k = self.state()
        ln = int(self.seg[k, 9]) + 1 if k >= 0 else 0

        def fmt(sec):
            sec = int(round(sec))
            return "%d:%02d:%02d" % (sec // 3600, sec // 60 % 60, sec % 60) if sec >= 3600 else "%d:%02d" % (sec // 60, sec % 60)
        self.info.SetLabel(T("Čas %s / %s · riadok %d · X %.3f  Y %.3f  Z %.3f · vreteno %s")
                           % (fmt(self.t), fmt(self.total), ln, x, y, z,
                              T("ZAP") if self.spindle_on() else T("VYP")))

    # ---------- kreslenie ----------
    def _build_cache(self, size):
        cam = self._cam(size)
        seg = self.seg
        c = {"cam": cam, "size": (size.width, size.height)}
        if len(self.cut_idx):
            cs = seg[self.cut_idx]
            a, za = self.project(np.stack([cs[:, 0], cs[:, 1], np.zeros(len(cs))], axis=1), cam)
            b, zb = self.project(np.stack([cs[:, 3], cs[:, 4], np.zeros(len(cs))], axis=1), cam)
            px = np.maximum(1, np.round(self.cut_w * cam[4] / ((za + zb) / 2.0))).astype(int)
            pens = {}
            plist = []
            for wpx, deep in zip(px.tolist(), self.cut_deep.tolist()):
                key = (min(wpx, 40), deep)
                pen = pens.get(key)
                if pen is None:
                    pen = wx.Pen(C_DEEP if deep else C_GROOVE, key[0])
                    pen.SetCap(wx.CAP_ROUND)
                    pens[key] = pen
                plist.append(pen)
            c["cut_lines"] = [tuple(int(v) for v in row) for row in np.hstack([a, b]).tolist()]
            c["cut_pens"] = plist
            c["cut_t"] = cs[:, 7]
            c["cut_t0"] = cs[:, 6]
        else:
            c["cut_lines"], c["cut_pens"], c["cut_t"], c["cut_t0"] = [], [], np.zeros(0), np.zeros(0)
        if len(seg):
            a, _ = self.project(seg[:, 0:3], cam)
            b, _ = self.project(seg[:, 3:6], cam)
            ln = np.hstack([a, b]).astype(int).tolist()
            is_cut = np.zeros(len(seg), bool)
            is_cut[self.cut_idx] = True          # rez = posuv pod povrchom medi, všetko ostatné = presun
            c["path_cut"] = [tuple(ln[i]) for i in range(len(seg)) if is_cut[i]]
            c["path_move"] = [tuple(ln[i]) for i in range(len(seg)) if not is_cut[i]]
        else:
            c["path_cut"], c["path_move"] = [], []
        # diery ako elipsy (12 bodov) na povrchu
        ang = np.linspace(0, 2 * math.pi, 13)[:-1]
        r = self.hole_d / 2.0
        polys = []
        for _t, hx, hy in self.holes:
            P = np.stack([hx + r * np.cos(ang), hy + r * np.sin(ang), np.zeros(12)], axis=1)
            q, _ = self.project(P, cam)
            polys.append([wx.Point(int(px_), int(py_)) for px_, py_ in q])
        c["holes"] = polys
        self._cache = c
        return c

    def _board(self, dc, cam):
        x0, y0, x1, y1 = self.board
        th = self.thick
        top = np.array([[x0, y0, 0], [x1, y0, 0], [x1, y1, 0], [x0, y1, 0]], float)
        bot = top - np.array([0, 0, th])
        eye = cam[0]
        # bočné steny otočené ku kamere
        sides = [(0, 1, np.array([0, -1, 0])), (1, 2, np.array([1, 0, 0])),
                 (2, 3, np.array([0, 1, 0])), (3, 0, np.array([-1, 0, 0]))]
        dc.SetPen(wx.Pen(wx.Colour(90, 84, 50), 1))
        dc.SetBrush(wx.Brush(C_FR4_SIDE))
        for i, j, nrm in sides:
            mid = (top[i] + top[j]) / 2.0
            if np.dot(nrm, eye - mid) <= 0:
                continue
            q, _ = self.project(np.array([top[i], top[j], bot[j], bot[i]]), cam)
            dc.DrawPolygon([wx.Point(int(a), int(b)) for a, b in q])
        q, _ = self.project(top, cam)
        dc.SetPen(wx.Pen(wx.Colour(120, 100, 80), 1))
        dc.SetBrush(wx.Brush(self.c_top))
        dc.DrawPolygon([wx.Point(int(a), int(b)) for a, b in q])

    def _cyl(self, dc, cam, x, y, z0, z1, r0, r1, col, fill=True):
        """Valec / kužeľ (r0 dole, r1 hore) ako konvexný obal + vrchná elipsa."""
        ang = np.linspace(0, 2 * math.pi, 25)[:-1]
        ring = []
        for zz, rr in ((z0, r0), (z1, r1)):
            ring.append(np.stack([x + rr * np.cos(ang), y + rr * np.sin(ang), np.full(24, zz)], axis=1))
        q0, _ = self.project(ring[0], cam)
        q1, _ = self.project(ring[1], cam)
        hull = _hull([(int(a), int(b)) for a, b in np.vstack([q0, q1])])
        if len(hull) < 3:
            return
        dark = wx.Colour(int(col.Red() * 0.55), int(col.Green() * 0.55), int(col.Blue() * 0.55))
        dc.SetPen(wx.Pen(dark if fill else col, 1))
        dc.SetBrush(wx.Brush(col) if fill else wx.TRANSPARENT_BRUSH)
        dc.DrawPolygon([wx.Point(a, b) for a, b in hull])
        if r1 > 0.05:
            light = wx.Colour(min(255, col.Red() + 30), min(255, col.Green() + 30), min(255, col.Blue() + 30))
            dc.SetBrush(wx.Brush(light) if fill else wx.TRANSPARENT_BRUSH)
            dc.DrawPolygon([wx.Point(int(a), int(b)) for a, b in q1])

    def _tool(self, dc, cam, x, y, z):
        if self.drill_d:                      # vrták: valec
            r = float(self.drill_d) / 2.0
            self._cyl(dc, cam, x, y, z, z + 14.0, r, r, C_TOOL)
            top = z + 14.0
        else:                                 # V-fréza: kužeľ 30° + stopka 3,175 mm
            rs = 1.5875
            hc = rs / math.tan(math.radians(15.0))
            self._cyl(dc, cam, x, y, z, z + hc, 0.0, rs, C_TOOL)
            self._cyl(dc, cam, x, y, z + hc, z + 16.0, rs, rs, C_TOOL)
            top = z + 16.0
        self._cyl(dc, cam, x, y, top, top + 9.0, 9.5, 9.5, C_NUT)          # matica ER11
        self._cyl(dc, cam, x, y, top + 9.0, top + 35.0, 26.0, 26.0, C_SPINDLE, fill=False)   # spodok vretena Ø52 (obrys)

    def draw(self, dc, size):
        dc.SetBackground(wx.Brush(C_BG))
        dc.Clear()
        if size.width < 10 or size.height < 10:
            return
        c = self._cache
        if c is None or c["size"] != (size.width, size.height):
            c = self._build_cache(size)
        cam = c["cam"]
        self._board(dc, cam)
        # plánovaná dráha (slabo)
        if self.show_moves and c["path_move"]:
            dc.DrawLineList(c["path_move"], wx.Pen(C_MOVE, 1, wx.PENSTYLE_DOT))
        if self.show_path and c["path_cut"]:
            dc.DrawLineList(c["path_cut"], wx.Pen(C_PATH, 1))
        # hotové rezy do času t (+ rozpracovaný úsek po aktuálnu polohu)
        k = int(np.searchsorted(c["cut_t"], self.t, side="right"))
        if k:
            dc.DrawLineList(c["cut_lines"][:k], c["cut_pens"][:k])
        x, y, z, _i = self.state()
        if k < len(c["cut_t0"]) and c["cut_t0"][k] < self.t:
            s_ = self.seg[self.cut_idx[k]]
            q, _ = self.project(np.array([[s_[0], s_[1], 0.0], [x, y, 0.0]]), cam)
            dc.SetPen(c["cut_pens"][k])
            dc.DrawLine(int(q[0, 0]), int(q[0, 1]), int(q[1, 0]), int(q[1, 1]))
        # vyvŕtané diery
        nh = int(np.searchsorted(self.hole_t, self.t, side="right")) if len(self.hole_t) else 0
        if nh:
            dc.SetPen(wx.Pen(C_HOLE, 1))
            dc.SetBrush(wx.Brush(C_HOLE))
            for poly in c["holes"][:nh]:
                dc.DrawPolygon(poly)
        self._tool(dc, cam, x, y, z)
        # značka hrotu
        q, _ = self.project(np.array([[x, y, z]]), cam)
        dc.SetPen(wx.Pen(wx.Colour(255, 80, 80), 2))
        dc.DrawLine(int(q[0, 0]) - 5, int(q[0, 1]), int(q[0, 0]) + 6, int(q[0, 1]))
        dc.DrawLine(int(q[0, 0]), int(q[0, 1]) - 5, int(q[0, 0]), int(q[0, 1]) + 6)
        dc.SetTextForeground(C_TEXT)
        dc.DrawText(T("ZAP") if self.spindle_on() else T("VYP"), 10, 8)

# DPS Engraver – doplnok do KiCadu (laser / CNC gravírovanie DPS)
# Copyright (C) 2026 Vladimír Zibura <vladimir.zibura@gmail.com>
# SPDX-License-Identifier: GPL-3.0-or-later
#
# Tento program je slobodný softvér: môžete ho šíriť a/alebo upravovať podľa
# GNU General Public License verzie 3 alebo (podľa vašej voľby) neskoršej,
# ako ju vydala Free Software Foundation. Program je šírený BEZ AKEJKOĽVEK
# ZÁRUKY. Podrobnosti v súbore LICENSE.
"""Náhled výsledku: z G-kódu nakreslí, jak bude DPS vypadat, a spočítá čas (z dráhy, posuvů a zrychlení)."""
import math
import re

import wx

from .i18n import T
from .i18n_ext import L

_W = re.compile(r"([GXYZFSP])\s*(-?\d*\.?\d+)", re.I)


def simulate(lines, s, cnc):
    """Vráti (cesty, body, čas_s, dĺžka_rezu_mm, dĺžka_presunov_mm).
    cesty = [[(x, y), ...]] – kde sa reže (CNC: G1 so Z < 0, laser: G1 s S > 0), body = zanorenia na mieste."""
    vmax = float(s.get("max_rate", 1000.0)) / 60.0
    acc = max(1.0, float(s.get("accel", 100.0)))
    vz = min(vmax, 800.0 / 60.0) if cnc else vmax
    x = y = z = 0.0
    f = 100.0
    sp = 0.0
    mode = 0
    t = 0.0
    cut_len = move_len = 0.0
    paths, dots, kinds = [], [], []
    cur = None
    ck = None
    half = float(s.get("pcb_thick", 1.6)) / 2.0 if (cnc and s.get("cnc_cut")) else None
    groove = abs(float(s.get("cnc_depth", 0.05))) * 2 + 0.05

    def kind(zz):
        """0 = drážka/izolácia, 1 = výrez do polovice hrúbky, 2 = výrez nie celý (môstik / vyššia vrstva)."""
        if half is None or zz >= -groove:
            return 0
        return 1 if zz <= -half + 1e-4 else 2

    def mt(d, v):
        if d <= 0:
            return 0.0
        if d >= v * v / acc:
            return d / v + v / acc
        return 2.0 * math.sqrt(d / acc)

    for raw in lines:
        ln = raw.split(";")[0].strip().upper()
        if not ln:
            continue
        w = {}
        gs = []
        for k, v in _W.findall(ln):
            if k == "G":
                gs.append(float(v))
            else:
                w[k] = float(v)
        if 4.0 in gs:
            t += w.get("P", 0.0)
            continue
        if any(g in gs for g in (10.0, 53.0, 38.2, 92.0)) or ln.startswith("$"):
            continue
        for g in gs:
            if g in (0.0, 1.0):
                mode = int(g)
        if "F" in w:
            f = w["F"]
        if "S" in w:
            sp = w["S"]
        nx, ny, nz = w.get("X", x), w.get("Y", y), w.get("Z", z)
        dxy = math.hypot(nx - x, ny - y)
        dz = abs(nz - z)
        d = math.sqrt(dxy * dxy + dz * dz)
        if d > 0:
            if mode == 0:
                v = vz if dxy < 1e-9 else vmax
                move_len += d
            else:
                v = min(f / 60.0, vz if dxy < 1e-9 else vmax)
            t += mt(d, max(v, 1e-3))
        cutting = mode == 1 and ((nz < 0 and z < 0) if cnc else sp > 0)
        if cutting and dxy > 0:
            kk = kind(max(z, nz)) if cnc else 0
            if cur is None or kk != ck:
                cur = [(x, y)]
                paths.append(cur)
                kinds.append(kk)
                ck = kk
            cur.append((nx, ny))
            cut_len += dxy
        elif cnc and mode == 1 and nz < 0 and dxy == 0 and dz > 0:
            if half is None or nz > -abs(float(s.get("cnc_drill_depth", 0.2))) - 1e-4:
                dots.append((nx, ny, nz))      # zanorenie (značka diery / začiatok drážky), nie výrez
            cur = None
        else:
            cur = None
        x, y, z = nx, ny, nz
    return paths, dots, t, cut_len, move_len, kinds


class ResultDialog(wx.Dialog):
    def __init__(self, parent, job, lines, s, cnc):
        super().__init__(parent, title=L("r_title"), size=(1000, 760),
                         style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER | wx.MAXIMIZE_BOX)
        self.job, self.s, self.cnc = job, s, cnc
        self.paths, self.dots, t, cl, ml, self.kinds = simulate(lines, s, cnc)
        self.w = float(s["cnc_tool_w"]) if cnc else max(0.05, float(s.get("line_step", 0.05)) * 1.5)
        self.depth = abs(float(s.get("cnc_depth", 0.05)))
        v = wx.BoxSizer(wx.VERTICAL)
        t = int(round(t))
        info = (L("r_th") % (t // 3600, t // 60 % 60, t % 60) if t >= 3600 else
                L("r_tm") % (t // 60, t % 60))
        info += L("r_len") % (cl, ml, len(lines))
        lab = wx.StaticText(self, label=info)
        fnt = lab.GetFont()
        fnt.SetPointSize(fnt.GetPointSize() + 3)
        fnt.SetWeight(wx.FONTWEIGHT_BOLD)
        lab.SetFont(fnt)
        v.Add(lab, 0, wx.ALL, 10)
        note = wx.StaticText(self, label=L("r_cnc") + (
            L("r_cut") if s.get("cnc_cut") else "")
                             if cnc else
                             L("r_las"))
        v.Add(note, 0, wx.LEFT | wx.BOTTOM, 10)
        self.pnl = wx.Panel(self)
        self.pnl.SetBackgroundStyle(wx.BG_STYLE_PAINT)
        self.pnl.Bind(wx.EVT_PAINT, self.on_paint)
        self.pnl.Bind(wx.EVT_SIZE, lambda e: self.pnl.Refresh())
        self.pnl.Bind(wx.EVT_MOUSEWHEEL, self.on_wheel)
        self.pnl.Bind(wx.EVT_LEFT_DOWN, self.on_down)
        self.pnl.Bind(wx.EVT_MOTION, self.on_move)
        self.pnl.Bind(wx.EVT_LEFT_DCLICK, lambda e: self._reset())
        v.Add(self.pnl, 1, wx.EXPAND | wx.LEFT | wx.RIGHT, 10)
        b = wx.Button(self, wx.ID_CLOSE, L("r_close"))
        b.Bind(wx.EVT_BUTTON, lambda e: self.Destroy())
        v.Add(b, 0, wx.ALIGN_RIGHT | wx.ALL, 10)
        self.SetSizer(v)
        self._reset()

    def _reset(self):
        self.zoom, self.cx, self.cy = 1.0, None, None
        self.pnl.Refresh()

    def _view(self):
        w, h = self.pnl.GetClientSize()
        x0, y0, x1, y1 = self.job.bounds
        k = min((w - 30) / max(1e-6, x1 - x0), (h - 30) / max(1e-6, y1 - y0)) * self.zoom
        if self.cx is None:
            self.cx, self.cy = (x0 + x1) / 2, (y0 + y1) / 2
        return w, h, k

    def P(self, x, y):
        w, h, k = self._view()
        return w / 2 + (x - self.cx) * k, h / 2 - (y - self.cy) * k

    def on_wheel(self, e):
        w, h, k = self._view()
        mx, my = e.GetPosition()
        ax, ay = self.cx + (mx - w / 2) / k, self.cy - (my - h / 2) / k
        f = 1.25 if e.GetWheelRotation() > 0 else 0.8
        self.zoom = max(0.5, min(200.0, self.zoom * f))
        w, h, k = self._view()
        self.cx, self.cy = ax - (mx - w / 2) / k, ay + (my - h / 2) / k
        self.pnl.Refresh()

    def on_down(self, e):
        self._drag = e.GetPosition()

    def on_move(self, e):
        if e.Dragging() and e.LeftIsDown() and getattr(self, "_drag", None) is not None:
            p = e.GetPosition()
            k = self._view()[2]
            self.cx -= (p.x - self._drag.x) / k
            self.cy += (p.y - self._drag.y) / k
            self._drag = p
            self.pnl.Refresh()

    def on_paint(self, _):
        dc = wx.AutoBufferedPaintDC(self.pnl)
        dc.SetBackground(wx.Brush(wx.Colour(40, 42, 48)))
        dc.Clear()
        gc = wx.GraphicsContext.Create(dc)
        w, h, k = self._view()
        fr4 = wx.Colour(196, 188, 120)
        cu = wx.Colour(206, 132, 64)
        # deska (obrys Edge.Cuts = obdĺžnik dosky) – celá pomedená
        x0, y0, x1, y1 = self.job.bounds
        a, b = self.P(x0, y1)
        gc.SetPen(wx.TRANSPARENT_PEN)
        gc.SetBrush(wx.Brush(cu))
        gc.DrawRectangle(a, b, (x1 - x0) * k, (y1 - y0) * k)
        # vyfrézované / vypálené
        pw = max(1.0, self.w * k)
        pen = wx.GraphicsPenInfo(fr4).Width(pw).Cap(wx.CAP_ROUND).Join(wx.JOIN_ROUND)
        cols = {0: fr4, 2: wx.Colour(120, 95, 50), 1: wx.Colour(25, 25, 28)}
        order = sorted(range(len(self.paths)), key=lambda i: (0, 2, 1).index(self.kinds[i]) if i < len(self.kinds) else 0)
        for i in order:
            p = self.paths[i]
            if len(p) < 2:
                continue
            kk = self.kinds[i] if i < len(self.kinds) else 0
            gc.SetPen(gc.CreatePen(wx.GraphicsPenInfo(cols[kk]).Width(pw).Cap(wx.CAP_ROUND).Join(wx.JOIN_ROUND)))
            path = gc.CreatePath()
            path.MoveToPoint(*self.P(*p[0]))
            for q in p[1:]:
                path.AddLineToPoint(*self.P(*q))
            gc.StrokePath(path)
        # značky dier / zanorenia – priemer podľa hĺbky (V-fréza)
        gc.SetPen(wx.TRANSPARENT_PEN)
        gc.SetBrush(wx.Brush(wx.Colour(60, 55, 30)))
        tan = math.tan(math.radians(10))
        for x, y, z in self.dots:
            if z < -self.depth - 1e-6:
                r = max(1.5, (0.05 + abs(z) * tan) * k)
                c = self.P(x, y)
                gc.DrawEllipse(c[0] - r, c[1] - r, 2 * r, 2 * r)
        # mierka
        gc.SetFont(wx.Font(9, wx.FONTFAMILY_SWISS, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_NORMAL), wx.Colour(200, 200, 200))
        gc.DrawText(T("%.1f × %.1f mm   zoom %.1f×") % (x1 - x0, y1 - y0, self.zoom), 6, h - 18)

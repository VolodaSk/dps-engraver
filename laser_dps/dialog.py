# DPS Engraver – doplnok do KiCadu (laser / CNC gravírovanie DPS)
# Copyright (C) 2026 Vladimír Zibura <vladimir.zibura@gmail.com>
# SPDX-License-Identifier: GPL-3.0-or-later
#
# Tento program je slobodný softvér: môžete ho šíriť a/alebo upravovať podľa
# GNU General Public License verzie 3 alebo (podľa vašej voľby) neskoršej,
# ako ju vydala Free Software Foundation. Program je šírený BEZ AKEJKOĽVEK
# ZÁRUKY. Podrobnosti v súbore LICENSE.
"""Okno doplnku: nastavenia, náhľad, uloženie G-kódu a ovládanie lasera."""
import glob
import math

import numpy as np
import os
import time
import wx

_DIR = os.path.dirname(os.path.abspath(__file__))


def code_mtime():
    """Čas poslednej zmeny zdrojákov doplnku (= „verzia“)."""
    return max(os.path.getmtime(f) for f in glob.glob(os.path.join(_DIR, "*.py")))

from . import geometry, gcode, settings
from . import grbl as grbl_mod
from . import spacemouse
from . import ui
from . import tips
from . import pendant
from .version import __version__
from .i18n import T
from . import i18n

FIELDS = [
    # (kľúč, popis, typ, min, max, krok)
    (T("Výplň (farba okolo medi)"), None),
    ("fill", T("Plná výplň"), bool),
    ("power", T("Výkon %"), float, 0, 100, 1),
    ("speed", T("Rýchlosť mm/min"), float, 10, 20000, 50),
    ("line_step", T("Rozostup riadkov mm"), float, 0.02, 1, 0.01),
    ("iso_mode", T("Úsporný režim (len linky)"), bool),
    ("iso_lines", T("Počet liniek"), int, 1, 50, 1),
    ("iso_step", T("Rozostup liniek mm"), float, 0.02, 2, 0.01),
    ("iso_group", T("Po spojoch (každý spoj celý)"), bool),
    ("passes", T("Počet prechodov"), int, 1, 20, 1),
    ("overscan", T("Prebeh mm"), float, 0, 10, 0.5),
    ("bidirectional", T("Obojsmerne"), bool),
    (T("Obtiahnutie okrajov medi"), None),
    ("outline", T("Obtiahnuť okraje"), bool),
    ("outline_power", T("Výkon %"), float, 0, 100, 1),
    ("outline_speed", T("Rýchlosť mm/min"), float, 10, 20000, 50),
    ("outline_passes", T("Počet prechodov"), int, 1, 20, 1),
    (T("Okraj dosky a rohové značky"), None),
    ("edge_mark", T("Označiť okraj dosky"), bool),
    ("corner_marks", T("Rohové značky L (F.Cu aj B.Cu)"), bool),
    ("mark_len", T("Dĺžka L mm"), float, 1, 30, 0.5),
    ("mark_gap", T("Odstup L od okraja mm"), float, 0, 10, 0.5),
    ("edge_power", T("Výkon %"), float, 0, 100, 1),
    ("edge_speed", T("Rýchlosť mm/min"), float, 10, 20000, 50),
    ("edge_passes", T("Počet prechodov"), int, 1, 20, 1),
    (T("Polotovar (veľký kus DPS pri doraze)"), None),
    ("blank_on", T("Kus priložený k dorazu (roh = nula)"), bool),
    ("blank_w", T("Šírka kusu mm"), float, 5, 500, 1),
    ("blank_h", T("Výška kusu mm"), float, 5, 500, 1),
    (T("Meď a umiestnenie"), None),
    ("compensation", T("Zväčšenie medi mm"), float, -0.5, 0.5, 0.01),
    ("drill_mark", T("Značka otvoru Ø mm (0=nie)"), float, 0, 3, 0.1),
    ("offset_x", T("Posun X mm"), float, -500, 500, 1),
    ("offset_y", T("Posun Y mm"), float, -500, 500, 1),
    ("mirror_bottom", T("Zrkadliť B.Cu"), bool),
    (T("Stroj"), None),
    ("s_max", "S max ($30)", int, 1, 100000, 1),
    ("max_rate", T("Max rýchlosť ($110) mm/min"), float, 100, 50000, 100),
    ("accel", T("Zrýchlenie ($120) mm/s²"), float, 1, 10000, 10),
    ("area_x", T("Plocha X mm"), float, 10, 2000, 1),
    ("area_y", T("Plocha Y mm"), float, 10, 2000, 1),
    ("frame_power", T("Výkon rámu %"), float, 0, 5, 0.5),
    ("frame_speed", T("Rýchlosť rámu"), float, 100, 20000, 100),
    ("frame_loop", T("Rám opakovať dookola"), bool),
    (T("CNC gravírka – izolácia"), None),
    ("cnc_tool_w", T("Šírka drážky mm"), float, 0.02, 3, 0.01),
    ("cnc_lines", T("Počet drážok"), int, 1, 20, 1),
    ("cnc_overlap", T("Prekrytie drážok %"), float, 0, 80, 5),
    ("cnc_depth", T("Hĺbka izolácie mm"), float, 0.01, 1, 0.01),
    ("cnc_feed", T("Posuv mm/min"), float, 10, 3000, 10),
    ("cnc_plunge", T("Zanorenie mm/min"), float, 5, 1000, 5),
    ("cnc_safe_z", T("Bezpečná výška Z mm"), float, 0.5, 20, 0.5),
    ("cnc_rpm", T("Otáčky vretena"), int, 0, 30000, 500),
    ("cnc_dwell", T("Rozbeh vretena s"), float, 0, 30, 0.5),
    ("cnc_drill_mark", T("Naznačiť diery"), bool),
    ("cnc_drill_depth", T("Hĺbka značky diery mm"), float, 0.05, 2, 0.05),
    ("cnc_edge_depth", T("Hĺbka ryhy okraja/L mm"), float, 0.02, 2, 0.01),
    (T("CNC – výrez obrysu (Edge.Cuts)"), None),
    ("cnc_cut", T("Vyrezať obrys dosky (polovica hrúbky)"), bool),
    ("pcb_thick", T("Hrúbka DPS mm"), float, 0.2, 5, 0.1),
    ("cut_step", T("Výrez – hĺbka na prechod mm"), float, 0.02, 1, 0.01),
    ("cut_feed", T("Výrez – posuv mm/min"), float, 5, 1000, 5),
    ("cut_plunge", T("Výrez – zanorenie mm/min"), float, 2, 500, 1),
    ("tab_n", T("Počet môstikov"), int, 0, 20, 1),
    ("tab_w", T("Šírka môstika mm"), float, 0.5, 20, 0.5),
    ("tab_h", T("Výška môstika mm"), float, 0.1, 3, 0.1),
    ("cnc_probe_h", T("Hrúbka sondy mm"), float, 0, 30, 0.1),
    ("travel_z", T("Zdvih Z stroja mm"), float, 1, 300, 0.5),
    ("reg_on", T("Obojstranná – referenčné diery"), bool),
    ("reg_gap", T("Ref. diery – odstup od rohov mm"), float, 1, 30, 0.5),
    ("reg_depth", T("Ref. diery – hĺbka vŕtania mm"), float, 0.5, 5, 0.1),
    ("al_use", T("Autolevel – použiť mesh pri štarte"), bool),
    ("al_nx", T("Mesh – bodov X"), int, 1, 40, 1),
    ("al_ny", T("Mesh – bodov Y"), int, 1, 40, 1),
    ("al_margin", T("Mesh – odstup od okraja mm"), float, 0, 20, 0.5),
    ("al_clear", T("Mesh – výška presunu mm"), float, 0.3, 5, 0.1),
    ("al_feed", T("Mesh – rýchlosť sondy mm/min"), float, 5, 300, 5),
    ("al_depth", T("Mesh – max hĺbka pod Z0 mm"), float, 0.3, 5, 0.1),
]

LASER_ONLY = ("fill", "power", "speed", "line_step", "iso_mode", "iso_lines", "iso_step", "passes", "overscan",
              "bidirectional", "outline", "outline_power", "outline_speed", "outline_passes", "edge_power",
              "edge_speed", "edge_passes", "compensation", "drill_mark", "frame_power", "frame_loop", "s_max")


def _tab_pts(ring, tabs):
    """Stredy môstikov na krúžku (pre náhľad)."""
    out = []
    seg = np.hypot(*np.diff(ring, axis=0).T)
    cum = np.concatenate([[0.0], np.cumsum(seg)])
    for t0, t1 in tabs:
        c = (t0 + t1) / 2.0
        i = int(np.clip(np.searchsorted(cum, c) - 1, 0, len(seg) - 1))
        u = (c - cum[i]) / seg[i] if seg[i] > 0 else 0.0
        out.append(tuple(ring[i] + (ring[i + 1] - ring[i]) * u))
    return out


class Preview(wx.Panel):
    """Náhľad: koliesko = zoom k myši, ťahanie (ľavé/stredné tlačidlo) = posun,
    dvojklik alebo Home = celý stôl. SpaceMouse: posiela koliesko (zoom) a
    vodorovné/Shift koliesko (posun) – funguje cez emuláciu myši v 3DxWare."""

    def __init__(self, parent):
        super().__init__(parent, size=(460, 400), style=wx.WANTS_CHARS)
        self.SetBackgroundStyle(wx.BG_STYLE_PAINT)
        self.job = None
        self.passes = (1, 1, False, 1)   # (výplň, obtiahnutie, úsporný režim, okraj) – len na zobrazenie
        self.holes = False          # CNC: kresliť značky dier
        self.mesh_fn = None         # funkcia → body meshu [(x, y, dz)]
        self.done_path = []         # CNC: už vyfrézované dráhy [[(x, y), ...], ...] (pracovné súradnice)
        self.done_w = 0.13          # mm – šírka drážky na kreslenie
        self.cnc_info = ""
        self.area = (170, 140)
        self.pos = None
        self.zoom = 1.0          # násobok voči „celý stôl“
        self.cx = self.cy = None  # stred pohľadu v mm (None = stred stola)
        self._drag = None
        self.eraser = False       # nástroj aktívny (guma / kreslenie): ľavé ťahanie upravuje pálenie
        self.tool = "erase"       # "erase" | "line" | "fill" | "pick"
        self.sel_pad = None       # index vybranej plôšky
        self.erase_r = 0.25       # mm – polomer gumy
        self.on_erase = None      # callback(list kruhov) počas ťahania
        self.on_erase_done = None # callback() po pustení
        self._mouse = None
        self._erase_last = None
        self.Bind(wx.EVT_PAINT, self.on_paint)
        self.Bind(wx.EVT_SIZE, lambda e: self.Refresh())
        self.Bind(wx.EVT_MOUSEWHEEL, self.on_wheel)
        for ev in (wx.EVT_LEFT_DOWN, wx.EVT_MIDDLE_DOWN):
            self.Bind(ev, self.on_down)
        for ev in (wx.EVT_LEFT_UP, wx.EVT_MIDDLE_UP):
            self.Bind(ev, self.on_up)
        self.Bind(wx.EVT_MOTION, self.on_motion)
        self.Bind(wx.EVT_LEFT_DCLICK, lambda e: self.reset())
        self.Bind(wx.EVT_KEY_DOWN, self.on_key)
        self.Bind(wx.EVT_ENTER_WINDOW, lambda e: self.SetFocus())
        self.sm = None
        self._sm_busy = 0.0       # čas posledného pohybu SpaceMouse
        self.sm_timer = wx.Timer(self)
        self.Bind(wx.EVT_TIMER, self.on_sm, self.sm_timer)

    # --- SpaceMouse ---
    SM_DEAD = 10        # mŕtva zóna (jednotky osi, plný rozsah ~350)
    SM_FULL = 350.0
    SM_PAN = 1.75       # pri plnom vychýlení: šírok okna za sekundu
    SM_ZOOM = 9.5       # pri plnom vychýlení: násobok zoomu za sekundu
    SM_ZCURVE = 1.0     # os Z má malý zdvih – lineárna krivka
    SM_CURVE = 1.6      # >1 = jemné pri malom vychýlení, rýchle pri plnom

    def start_spacemouse(self, log):
        self.sm = spacemouse.SpaceMouse(on_log=log)
        self._sm_t = None
        if self.sm.start():
            self.sm_timer.Start(10)
        else:
            self.sm = None              # skúsi sa znova automaticky (retry_spacemouse)

    def retry_spacemouse(self, log):
        """SpaceMouse nebola pri štarte (spala / odpojená) – potichu skúšaj znova."""
        if self.sm is not None:
            return
        sm = spacemouse.SpaceMouse(on_log=lambda t: None)
        if sm.start():
            self.sm = sm
            sm.on_log = log
            self._sm_t = None
            self.sm_timer.Start(10)
            log("SpaceMouse: pripojená")

    def stop_spacemouse(self):
        self.sm_timer.Stop()
        if self.sm:
            self.sm.stop()
            self.sm = None

    def _sm_axis(self, v, curve=None):
        """-1..1 s mŕtvou zónou a krivkou."""
        a = abs(v)
        if a < self.SM_DEAD:
            return 0.0
        x = min(1.0, (a - self.SM_DEAD) / (self.SM_FULL - self.SM_DEAD))
        return (x ** (curve or self.SM_CURVE)) * (1 if v > 0 else -1)

    def on_sm(self, _):
        now = time.perf_counter()
        last, self._sm_t = self._sm_t, now
        if not self.sm or not self.GetTopLevelParent().IsActive():
            return
        tx, ty = self._sm_axis(self.sm.axes[0]), self._sm_axis(self.sm.axes[1])
        tz = self._sm_axis(self.sm.axes[2], self.SM_ZCURVE)
        if not (tx or ty or tz) or last is None:
            return
        self._sm_busy = now
        dt = min(0.05, now - last)          # pohyb podľa času, nie počtu tikov
        w, h = self.GetClientSize()
        if tz:
            # vytiahnutie čiapky hore = priblížiť, stlačenie dole = oddialiť
            self.zoom_at(self.SM_ZOOM ** (-tz * dt))
        if tx or ty:
            s = self.SM_PAN * max(w, h) * dt
            self.pan_px(tx * s, ty * s)
        self.Update()                       # prekresli hneď, nečakaj na frontu udalostí

    # --- transformácia mm <-> pixely ---
    def _view(self):
        w, h = self.GetClientSize()
        ax, ay = self.area
        k = min((w - 20) / ax, (h - 20) / ay) * self.zoom
        cx = ax / 2 if self.cx is None else self.cx
        cy = ay / 2 if self.cy is None else self.cy
        return w, h, k, cx, cy

    def to_px(self, x, y):
        w, h, k, cx, cy = self._view()
        return wx.Point(int(w / 2 + (x - cx) * k), int(h / 2 - (y - cy) * k))

    def to_mm(self, px, py):
        w, h, k, cx, cy = self._view()
        return cx + (px - w / 2) / k, cy - (py - h / 2) / k

    def reset(self):
        self.zoom, self.cx, self.cy = 1.0, None, None
        self.Refresh()

    def zoom_at(self, factor, px=None, py=None):
        w, h = self.GetClientSize()
        if px is None:
            px, py = w / 2, h / 2
        mx, my = self.to_mm(px, py)
        self.zoom = max(0.5, min(200.0, self.zoom * factor))
        # bod pod myšou ostane na mieste
        w, h, k, _, _ = self._view()
        self.cx = mx - (px - w / 2) / k
        self.cy = my + (py - h / 2) / k
        self.Refresh()

    def pan_px(self, dx, dy):
        _, _, k, cx, cy = self._view()
        self.cx, self.cy = cx - dx / k, cy + dy / k
        self.Refresh()

    # --- udalosti ---
    def sm_moving(self):
        """SpaceMouse sa hýbe (alebo pred chvíľou hýbala) – 3DxWare vtedy
        posiela aj emulované koliesko, ktoré by zoomovalo k myši a skákalo."""
        if not self.sm:
            return False
        if any(abs(a) >= self.SM_DEAD for a in self.sm.axes[:3]):
            return True
        return time.perf_counter() - self._sm_busy < 0.3

    def on_wheel(self, e):
        if self.sm_moving():
            return
        rot = e.GetWheelRotation() / max(1, e.GetWheelDelta())
        if e.GetWheelAxis() == wx.MOUSE_WHEEL_HORIZONTAL:
            self.pan_px(-rot * 40, 0)
        elif e.ShiftDown():
            self.pan_px(0, rot * 40)
        else:
            self.zoom_at(1.25 ** -rot, e.GetX(), e.GetY())   # koliesko k sebe = priblížiť

    def _erase_at(self, p):
        """Pridá kruhy gumy od poslednej polohy po p (krok = polovica polomeru)."""
        x, y = self.to_mm(p.x, p.y)
        pts = [(x, y)]
        if self.tool == "line":
            # linka: len body ťahu (žiadne zahusťovanie), min. 0,05 mm od posledného
            if self._erase_last is not None and math.hypot(x - self._erase_last[0], y - self._erase_last[1]) < 0.05:
                return
            self._erase_last = (x, y)
            if self.on_erase:
                self.on_erase([(x, y, 0.0)])
            return
        if self._erase_last is not None:
            lx, ly = self._erase_last
            d = math.hypot(x - lx, y - ly)
            n = int(d / (self.erase_r / 2)) if self.erase_r > 0 else 0
            pts = [(lx + (x - lx) * i / (n + 1), ly + (y - ly) * i / (n + 1)) for i in range(1, n + 1)] + pts
        self._erase_last = (x, y)
        if self.on_erase:
            self.on_erase([(a, b, self.erase_r) for a, b in pts])

    def on_down(self, e):
        self.SetFocus()
        if self.eraser and self.tool == "pick" and e.LeftDown() and self.job:
            x, y = self.to_mm(e.GetX(), e.GetY())
            self.sel_pad = geometry.pick_pad(self.job, x, y)
            p = self.GetTopLevelParent()
            if hasattr(p, "on_pad_picked"):
                p.on_pad_picked(self.sel_pad)
            self.Refresh()
            return
        if self.eraser and self.tool in ("seg", "rect", "circle", "ellipse") and e.LeftDown() and self.job:
            self._shape0 = self.to_mm(e.GetX(), e.GetY())
            self._shape1 = self._shape0
            if not self.HasCapture():
                self.CaptureMouse()
            return
        if self.eraser and e.LeftDown() and self.job:
            self._erasing = True
            self._erase_last = None
            self._erase_at(e.GetPosition())
        else:
            self._drag = e.GetPosition()
        if not self.HasCapture():
            self.CaptureMouse()

    def on_up(self, e):
        self._drag = None
        if getattr(self, "_shape0", None) is not None:
            p0, p1 = self._shape0, self.to_mm(e.GetX(), e.GetY())
            self._shape0 = None
            if self.HasCapture():
                self.ReleaseMouse()
            if math.hypot(p1[0] - p0[0], p1[1] - p0[1]) > 0.05:
                p = self.GetTopLevelParent()
                if hasattr(p, "on_shape"):
                    p.on_shape(self.tool, p0, p1)
            self.Refresh()
            return
        if getattr(self, "_erasing", False):
            self._erasing = False
            self._erase_last = None
            if self.on_erase_done:
                self.on_erase_done()
        if self.HasCapture():
            self.ReleaseMouse()

    def on_motion(self, e):
        if getattr(self, "_shape0", None) is not None and e.Dragging():
            self._shape1 = self.to_mm(e.GetX(), e.GetY())
            self.Refresh()
            return
        if self.eraser:
            self._mouse = e.GetPosition()
            if getattr(self, "_erasing", False) and e.Dragging():
                self._erase_at(e.GetPosition())
                return
            self.Refresh()
        if self._drag is not None and e.Dragging():
            p = e.GetPosition()
            self.pan_px(p.x - self._drag.x, p.y - self._drag.y)
            self._drag = p

    def on_key(self, e):
        c = e.GetKeyCode()
        if c in (ord("Z"), ord("Y")) and e.ControlDown():
            p = self.GetTopLevelParent()
            if c == ord("Z") and hasattr(p, "erase_undo"):
                p.erase_undo()
            elif c == ord("Y") and hasattr(p, "erase_redo"):
                p.erase_redo()
            return
        step = 40
        if c in (ord("+"), wx.WXK_NUMPAD_ADD, ord("=")):
            self.zoom_at(1.25)
        elif c in (ord("-"), wx.WXK_NUMPAD_SUBTRACT):
            self.zoom_at(0.8)
        elif c in (wx.WXK_HOME, ord("0")):
            self.reset()
        elif c == wx.WXK_LEFT:
            self.pan_px(step, 0)
        elif c == wx.WXK_RIGHT:
            self.pan_px(-step, 0)
        elif c == wx.WXK_UP:
            self.pan_px(0, step)
        elif c == wx.WXK_DOWN:
            self.pan_px(0, -step)
        else:
            e.Skip()

    def _cache(self, j):
        """Predpočítané numpy polia pre rýchle kreslenie (raz na úlohu)."""
        if getattr(self, "_cj", None) is j:
            return self._c
        sa, sb, sy, sr = [], [], [], []
        for i, (y, segs) in enumerate(j.raster):
            for a, b in segs:
                sa.append(a); sb.append(b); sy.append(y); sr.append(i)
        ol = [np.column_stack([r[:-1], r[1:]]) for r in list(j.outlines) + list(j.contours) + list(j.drawn)
              if len(r) > 1]
        ys = [y for y, _ in j.raster]
        self._c = {"sa": np.array(sa, float), "sb": np.array(sb, float), "sy": np.array(sy, float),
                   "sr": np.array(sr, np.int64),
                   "step": (ys[1] - ys[0]) if len(ys) > 1 else 0.1,
                   "ol": np.vstack(ol) if ol else np.zeros((0, 4)),
                   "ed": [r for r in j.edges if len(r) > 1] + [r for r, _tb in getattr(j, "cut", [])],
                   "tabs": [p for r, tb in getattr(j, "cut", []) for p in _tab_pts(r, tb)]}
        self._cj = j
        return self._c

    def on_paint(self, _):
        dc = wx.AutoBufferedPaintDC(self)
        w, h = self.GetClientSize()
        self.draw(dc, w, h)

    def draw(self, dc, w, h):
        dc.SetBackground(wx.Brush(wx.Colour(40, 40, 40)))
        dc.Clear()
        ax, ay = self.area
        k = self._view()[2]
        P = self.to_px

        dc.SetPen(wx.Pen(wx.Colour(90, 90, 90), 1))
        dc.SetBrush(wx.Brush(wx.Colour(55, 55, 55)))
        dc.DrawRectangle(P(0, ay), wx.Size(int(ax * k), int(ay * k)))
        dc.SetTextForeground(wx.Colour(150, 150, 150))
        dc.DrawText("0,0", P(0, 0) + wx.Point(2, -16))
        j = self.job
        if j and j.blank:
            bx0, by0, bx1, by1 = j.blank
            dc.SetBrush(wx.Brush(wx.Colour(70, 90, 70)))      # kus DPS
            dc.SetPen(wx.Pen(wx.Colour(140, 200, 140), 1))
            dc.DrawRectangle(P(bx0, by1), wx.Size(max(1, int((bx1 - bx0) * k)), max(1, int((by1 - by0) * k))))
        if j:
            x0, y0, x1, y1 = j.bounds
            dc.SetBrush(wx.Brush(wx.Colour(184, 115, 51)))   # meď
            dc.SetPen(wx.TRANSPARENT_PEN)
            dc.DrawRectangle(P(x0, y1), wx.Size(max(1, int((x1 - x0) * k)), max(1, int((y1 - y0) * k))))
            c = self._cache(j)
            w_, h_, k, cx, cy = self._view()
            vx0, vy1 = self.to_mm(0, 0)
            vx1, vy0 = self.to_mm(w, h)

            def tx(xs):
                return (w_ / 2 + (xs - cx) * k).astype(np.int32)

            def ty(ys):
                return (h_ / 2 - (ys - cy) * k).astype(np.int32)
            # výplň: kresli len toľko riadkov, koľko je pixelov (inak 200 000 čiar = sekanie)
            if len(c["sy"]):
                step = max(1e-6, c["step"])
                n = max(1, int(1.0 / (step * k)))
                m = (c["sr"] % n == 0) & (c["sy"] >= vy0 - 1) & (c["sy"] <= vy1 + 1) \
                    & (c["sb"] >= vx0 - 1) & (c["sa"] <= vx1 + 1)
                if m.any():
                    yy = ty(c["sy"][m])
                    arr = np.column_stack([tx(c["sa"][m]), yy, tx(c["sb"][m]), yy])
                    dc.SetPen(wx.Pen(wx.Colour(20, 20, 20), max(1, int(max(0.08, n * step) * k + 0.5))))
                    dc.DrawLineList(arr.tolist())
            # obrysy medi – len viditeľné úsečky
            o = c["ol"]
            if len(o):
                m = (np.maximum(o[:, 0], o[:, 2]) >= vx0) & (np.minimum(o[:, 0], o[:, 2]) <= vx1) \
                    & (np.maximum(o[:, 1], o[:, 3]) >= vy0) & (np.minimum(o[:, 1], o[:, 3]) <= vy1)
                if m.any():
                    s = o[m]
                    arr = np.column_stack([tx(s[:, 0]), ty(s[:, 1]), tx(s[:, 2]), ty(s[:, 3])])
                    arr = np.clip(arr, -30000, 30000)
                    # úsporný režim má desaťtisíce krátkych úsečiek – kresli len tie, ktoré majú
                    # aspoň 1 px a každú pixelovú úsečku len raz (inak sa náhľad zasekáva)
                    arr = arr[(arr[:, 0] != arr[:, 2]) | (arr[:, 1] != arr[:, 3])]
                    if len(arr) > 2000:
                        u = (arr + 32768).astype(np.int64)
                        key = (u[:, 0] << 48) | (u[:, 1] << 32) | (u[:, 2] << 16) | u[:, 3]
                        _, idx = np.unique(key, return_index=True)
                        arr = arr[idx]
                    # hrúbka čiary = počet prechodov obtiahnutia (max 6 px)
                    dc.SetPen(wx.Pen(wx.Colour(0, 200, 255), max(1, min(6, int(self.passes[1])))))
                    dc.DrawLineList(arr.tolist())
            # okraj dosky – žltá čiara (hrúbka = počet prechodov)
            if c["ed"]:
                dc.SetPen(wx.Pen(wx.Colour(255, 220, 0), max(1, min(6, int(self.passes[3])))))
                for r in c["ed"]:
                    pts = np.column_stack([tx(r[:, 0]), ty(r[:, 1])])
                    pts = np.clip(pts, -30000, 30000)
                    dc.DrawLines([wx.Point(int(x), int(y)) for x, y in pts])
            # CNC výrez: môstiky – oranžové krúžky
            if c.get("tabs"):
                dc.SetPen(wx.Pen(wx.Colour(255, 140, 0), 2))
                dc.SetBrush(wx.TRANSPARENT_BRUSH)
                for mx, my in c["tabs"]:
                    dc.DrawCircle(P(mx, my), 5)
            # CNC: značky dier – červené krížiky
            if getattr(self, "holes", False) and j.holes:
                dc.SetPen(wx.Pen(wx.Colour(255, 70, 70), 2))
                for hx, hy, _d in j.holes:
                    if vx0 <= hx <= vx1 and vy0 <= hy <= vy1:
                        q = P(hx, hy)
                        dc.DrawLine(q + wx.Point(-4, 0), q + wx.Point(5, 0))
                        dc.DrawLine(q + wx.Point(0, -4), q + wx.Point(0, 5))
        if j and self.done_path:
            # vyfrézované – žltozelená stopa v šírke drážky
            dc.SetPen(wx.Pen(wx.Colour(170, 255, 60), max(2, int(self.done_w * k + 0.5))))
            for path in self.done_path:
                if len(path) == 1:
                    q = P(*path[0])
                    dc.DrawCircle(q, 1)
                elif path:
                    dc.DrawLines([P(x_, y_) for x_, y_ in path])
        mp_ = self.mesh_fn() if self.mesh_fn else []
        if mp_:
            dzs = [p[2] for p in mp_]
            lo, hi = min(dzs), max(dzs)
            dc.SetTextForeground(wx.Colour(220, 255, 220))
            for x_, y_, dz in mp_:
                f = 0.5 if hi - lo < 1e-6 else (dz - lo) / (hi - lo)
                dc.SetBrush(wx.Brush(wx.Colour(int(60 + 195 * f), int(200 - 80 * f), int(255 - 200 * f))))
                dc.SetPen(wx.Pen(wx.Colour(20, 20, 20), 1))
                q = P(x_, y_)
                dc.DrawCircle(q, 4)
                if k > 6:
                    dc.DrawText("%+.2f" % dz, q + wx.Point(5, -6))
        if self.pos:
            dc.SetPen(wx.Pen(wx.Colour(255, 60, 60), 2))
            c = P(self.pos[0], self.pos[1])
            dc.DrawLine(c + wx.Point(-8, 0), c + wx.Point(8, 0))
            dc.DrawLine(c + wx.Point(0, -8), c + wx.Point(0, 8))
        if j:
            pf, po, iso = self.passes[:3]
            txt = (T("Úsporný režim – linky") if iso else T("Výplň: %d× prechod") % pf) + \
                  T("   |   obtiahnutie/linky: %d× prechod (hrúbka modrej čiary)") % po
            if getattr(self, "holes", None) is not None and self.cnc_info:
                txt = self.cnc_info
            dc.SetTextForeground(wx.Colour(0, 200, 255))
            dc.DrawText(txt, wx.Point(6, h - 20))
        if j and j.pads:
            # len vybraná plôška (fialová) a pri výbere plôška pod kurzorom (tenký biely obrys)
            show = []
            if self.sel_pad is not None and self.sel_pad < len(j.pads):
                show.append((self.sel_pad, True))
            if self.eraser and self.tool == "pick" and self._mouse is not None:
                hv = geometry.pick_pad(j, *self.to_mm(self._mouse.x, self._mouse.y))
                if hv is not None and hv != self.sel_pad:
                    show.append((hv, False))
            for i, sel in show:
                dc.SetBrush(wx.TRANSPARENT_BRUSH)
                dc.SetPen(wx.Pen(wx.Colour(255, 0, 255) if sel else wx.Colour(255, 255, 255), 3 if sel else 1))
                for r in j.pads[i]:
                    pts = np.clip(np.column_stack([w / 2 + (r[:, 0] - self._view()[3]) * k,
                                                   h / 2 - (r[:, 1] - self._view()[4]) * k]), -30000, 30000)
                    dc.DrawPolygon([wx.Point(int(a), int(b)) for a, b in pts])
        if getattr(self, "_shape0", None) is not None:
            pts = geometry.shape_points(self.tool, self._shape0, self._shape1)
            sc = np.column_stack([w / 2 + (pts[:, 0] - self._view()[3]) * k, h / 2 - (pts[:, 1] - self._view()[4]) * k])
            dc.SetPen(wx.Pen(wx.Colour(0, 220, 255), 1, wx.PENSTYLE_SHORT_DASH))
            dc.SetBrush(wx.TRANSPARENT_BRUSH)
            dc.DrawLines([wx.Point(int(a), int(b)) for a, b in np.clip(sc, -30000, 30000)])
        if self.eraser and self._mouse is not None and self.tool not in ("pick", "seg", "rect", "circle", "ellipse"):
            col = {"erase": wx.Colour(255, 80, 200), "line": wx.Colour(0, 200, 255), "fill": wx.Colour(255, 255, 255)}
            dc.SetPen(wx.Pen(col.get(self.tool, wx.WHITE), 1))
            dc.SetBrush(wx.TRANSPARENT_BRUSH)
            dc.DrawCircle(self._mouse, 2 if self.tool == "line" else max(2, int(self.erase_r * k)))
        dc.SetTextForeground(wx.Colour(130, 130, 130))
        dc.DrawText(T("zoom %.1f×   koliesko = zoom, ťahaj = posun, dvojklik = celé") % self.zoom, wx.Point(6, 4))


class LaserDialog(wx.Dialog):
    def __init__(self, parent, source, name=""):
        ver = code_mtime()
        super().__init__(parent, title=T("DPS Engraver – pálenie farby (GRBL)   v%s  (%s)")
                         % (__version__, time.strftime("%d.%m.%Y %H:%M", time.localtime(ver))), size=(1100, 760),
                         style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER | wx.MAXIMIZE_BOX)
        self.code_ver = ver
        self.source = source          # funkcia(layer, compensation) -> (board, copper, drills, center)
        self.name = name
        self.s, self.presets = settings.load()
        self.job = None
        self.lines = []
        self.g = grbl_mod.Grbl(on_log=lambda t: wx.CallAfter(self.log, t),
                               on_status=lambda st: wx.CallAfter(self.on_status))
        self.ctrls = {}
        self._build()
        self.load_ctrls()
        self.Bind(wx.EVT_CLOSE, self.on_close)
        self.timer = wx.Timer(self)
        self.Bind(wx.EVT_TIMER, self.on_timer, self.timer)
        self.timer.Start(300)
        self.pend = pendant.Link(self)      # ručný ovládač CNC Pendant (TCP klient)
        wx.CallAfter(self.recompute)
        wx.CallAfter(self.preview.start_spacemouse, lambda t: wx.CallAfter(self.log, t))

    # ---------- UI ----------
    def _build(self):
        self.SetBackgroundColour(ui.BG)
        root = wx.BoxSizer(wx.HORIZONTAL)

        # ===== ľavý stĺpec – predvoľba, vrstva, nastavenia v záložkách =====
        lp = wx.Panel(self)
        lp.SetBackgroundColour(ui.BG)
        ls = wx.BoxSizer(wx.VERTICAL)
        title = wx.StaticText(lp, label="DPS Engraver")
        f = title.GetFont()
        f.SetPointSize(f.GetPointSize() + 6)
        f.SetWeight(wx.FONTWEIGHT_BOLD)
        title.SetFont(f)
        title.SetForegroundColour(ui.TEXT)
        sub = wx.StaticText(lp, label="v%s · GRBL" % __version__)
        sub.SetForegroundColour(ui.MUTED)
        th = wx.BoxSizer(wx.HORIZONTAL)
        th.Add(title, 0, wx.ALIGN_BOTTOM)
        th.Add(sub, 0, wx.ALIGN_BOTTOM | wx.LEFT | wx.BOTTOM, 6)
        th.AddStretchSpacer()
        self.lang = wx.Choice(lp, choices=i18n.NAMES)
        self.lang.SetSelection(i18n.LANGS.index(i18n.LANG) if i18n.LANG in i18n.LANGS else 0)
        self.lang.SetToolTip(T("Jazyk"))
        self.lang.Bind(wx.EVT_CHOICE, self.on_lang)
        th.Add(self.lang, 0, wx.ALIGN_CENTER_VERTICAL)
        ls.Add(th, 0, wx.EXPAND | wx.ALL, 8)

        row = wx.BoxSizer(wx.HORIZONTAL)
        self.preset = wx.Choice(lp, choices=list(self.presets))
        self.preset.Bind(wx.EVT_CHOICE, self.on_preset)
        row.Add(wx.StaticText(lp, label=T("Predvoľba")), 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 6)
        row.Add(self.preset, 1)
        b = ui.FlatButton(lp, T("Uložiť…"), ui.SLATE, icon="save")
        b.Bind(wx.EVT_BUTTON, self.on_save_preset)
        row.Add(b, 0, wx.LEFT, 6)
        ls.Add(row, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)

        self.machine = wx.RadioBox(lp, label=T("Stroj"), choices=[T("Laser"), T("CNC gravírka")],
                                   majorDimension=2, style=wx.RA_SPECIFY_COLS)
        self.machine.SetToolTip(T("Laser = pálenie farby (GRBL). CNC gravírka = izolačné frézovanie V-frézou a naznačenie dier\n"
                                  "(FluidNC). Každý stroj má vlastnú adresu, plochu a dráhu (záložka Stroj)."))
        self.machine.SetSelection(1 if self.s.get("machine") == "cnc" else 0)
        self.machine.Bind(wx.EVT_RADIOBOX, self.on_machine)
        ls.Add(self.machine, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)

        self.layer = wx.RadioBox(lp, label=T("Vrstva"), choices=["F.Cu", "B.Cu", "F.Mask", "B.Mask"],
                                 majorDimension=4, style=wx.RA_SPECIFY_COLS)
        self.layer.SetToolTip(T("F.Mask / B.Mask: páli výplň len na plôškach (otvory masky) – odstráni ochrannú vrstvu\n"
                              "tam, kde sa spájkuje. Výkon/rýchlosť/rozostup z časti Výplň. B.Mask sa zrkadlí ako B.Cu."))
        self.layer.Bind(wx.EVT_RADIOBOX, lambda e: (self.update_modes(), self.recompute()))
        ls.Add(self.layer, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)

        # záložky: sekcia FIELDS → záložka
        nb = wx.Notebook(lp)
        self.nb = nb
        tabs = [(T("Meď"), None), (T("Okraj"), None), (T("Doska"), None), (T("Stroj"), None), ("CNC", None)]
        # sekcie FIELDS v poradí: Výplň, Obtiahnutie, Okraj, Polotovar, Meď a umiestnenie, Stroj, CNC → záložka
        sec_tab = [0, 0, 1, 2, 2, 3, 4]
        sec_i = [0]
        pages, sizers = {}, {}
        for name, _ in tabs:
            pg = wx.ScrolledWindow(nb)
            pg.SetScrollRate(0, 10)
            pg.SetBackgroundColour(ui.CARD)
            sz = wx.BoxSizer(wx.VERTICAL)
            pg.SetSizer(sz)
            nb.AddPage(pg, name)
            pages[name], sizers[name] = pg, sz
        self.pages = list(pages.values())

        def tab_of(section):
            i = sec_tab[min(sec_i[0], len(sec_tab) - 1)]
            sec_i[0] += 1
            return tabs[i][0]

        grid = pw = None
        for fdef in FIELDS:
            if fdef[1] is None:
                t = tab_of(fdef[0])
                pg = pages[t]
                hdr = wx.StaticText(pg, label=fdef[0].upper())
                hf = hdr.GetFont()
                hf.SetWeight(wx.FONTWEIGHT_BOLD)
                hf.SetPointSize(hf.GetPointSize() - 1)
                hdr.SetFont(hf)
                hdr.SetForegroundColour(ui.BLUE)
                sizers[t].Add(hdr, 0, wx.LEFT | wx.TOP, 10)
                grid = wx.FlexGridSizer(2, 6, 8)
                grid.AddGrowableCol(0)
                sizers[t].Add(grid, 0, wx.EXPAND | wx.ALL, 8)
                pw = pg
                continue
            key, label, typ = fdef[0], fdef[1], fdef[2]
            if typ is bool:
                c = wx.CheckBox(pw, label=label)
                grid.Add(c, 0, wx.ALIGN_CENTER_VERTICAL)
                grid.Add((0, 0))
            else:
                lab = wx.StaticText(pw, label=label)
                lab.SetForegroundColour(ui.TEXT)
                grid.Add(lab, 0, wx.ALIGN_CENTER_VERTICAL)
                if typ is int:
                    c = wx.SpinCtrl(pw, min=fdef[3], max=fdef[4], size=(95, -1))
                else:
                    c = wx.SpinCtrlDouble(pw, min=fdef[3], max=fdef[4], inc=fdef[5], size=(95, -1))
                    c.SetDigits(2 if fdef[5] < 0.1 else 1 if fdef[5] < 1 else 0)
                grid.Add(c, 0, wx.ALIGN_RIGHT)
            self.ctrls[key] = (c, typ)
            tt = tips.tip(key)
            if tt:
                c.SetToolTip(tt)
                if typ is not bool:
                    lab.SetToolTip(tt)
            # každá zmena = hneď nový náhľad (s malým oneskorením pri písaní čísla)
            if typ is bool:
                c.Bind(wx.EVT_CHECKBOX, self.on_ctrl)
            elif typ is int:
                c.Bind(wx.EVT_SPINCTRL, self.on_ctrl)
                c.Bind(wx.EVT_TEXT, self.on_ctrl)
            else:
                c.Bind(wx.EVT_SPINCTRLDOUBLE, self.on_ctrl)
                c.Bind(wx.EVT_TEXT, self.on_ctrl)
        wmin = 0
        for pg in self.pages:
            pg.FitInside()
            wmin = max(wmin, pg.GetSizer().GetMinSize().width)
        nb.SetMinSize((wmin + wx.SystemSettings.GetMetric(wx.SYS_VSCROLL_X) + 16, -1))
        ls.Add(nb, 1, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)
        lp.SetSizer(ls)
        self.left = lp
        root.Add(lp, 0, wx.EXPAND)

        # ===== pravý stĺpec =====
        right = wx.BoxSizer(wx.VERTICAL)

        # nástroje nad náhľadom
        r1 = wx.BoxSizer(wx.HORIZONTAL)
        for label, fn, ic in ((T("Prepočítať"), self.recompute, "calc"), (T("Uložiť G-kód…"), self.on_save, "save"),
                              (T("Náhľad výsledku"), self.on_result, "frame"),
                              (T("Sprievodca obojstrannou DPS"), self.on_wizard, "corner")):
            b = ui.FlatButton(self, label, ui.SLATE, icon=ic)
            b.Bind(wx.EVT_BUTTON, lambda e, f=fn: f())
            r1.Add(b, 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 3)
        r1b = wx.BoxSizer(wx.HORIZONTAL)   # druhý riadok: manuálne úpravy
        r1b.Add(wx.StaticText(self, label=T("Manuálne úpravy")), 0, wx.ALIGN_CENTER_VERTICAL | wx.LEFT, 4)
        self.tool = wx.Choice(self, choices=[T("◎ Vybrať plôšku"), T("⌫ Guma"), T("✎ Voľná čiara"), T("▦ Štetec (výplň)"),
                                             T("╱ Úsečka"), T("▭ Obdĺžnik"), T("◯ Kruh"), T("⬭ Elipsa")])
        self.tool.SetSelection(0)
        self.shape_mode = wx.Choice(self, choices=[T("Linka"), T("Výplň")])
        self.shape_mode.SetSelection(0)
        self.shape_mode.SetToolTip(T("Uzavretý tvar (obdĺžnik, kruh, elipsa): obrys linkou (výkon obtiahnutia) "
                                     "alebo plná výplň (výkon výplne)."))
        self.tool.SetToolTip(T("Ľavým tlačidlom v náhľade: plôška = klik, guma/čiara/štetec = ťahanie,\n"
                               "úsečka/obdĺžnik/kruh/elipsa = ťahaj od rohu (kruh od stredu).\n"
                               "Posun náhľadu stredným tlačidlom alebo SpaceMouse. Ctrl+Z = späť."))
        self.tool.Bind(wx.EVT_CHOICE, self.on_eraser)
        r1b.Add(self.tool, 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 3)
        r1b.Add(self.shape_mode, 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 3)
        r1b.Add(wx.StaticText(self, label="Ø mm"), 0, wx.ALIGN_CENTER_VERTICAL | wx.LEFT, 4)
        self.erase_d = wx.SpinCtrlDouble(self, min=0.1, max=10, inc=0.1, initial=0.5, size=(70, -1))
        self.erase_d.SetDigits(1)
        self.erase_d.Bind(wx.EVT_SPINCTRLDOUBLE, lambda e: self._erase_size())
        self.erase_d.Bind(wx.EVT_TEXT, lambda e: self._erase_size())
        r1b.Add(self.erase_d, 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 3)
        b = ui.FlatButton(self, T("↶ Späť"), ui.SLATE, icon="undo")
        b.SetToolTip("Ctrl+Z")
        b.Bind(wx.EVT_BUTTON, lambda e: self.erase_undo())
        r1b.Add(b, 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 3)
        b = ui.FlatButton(self, T("↷ Dopredu"), ui.SLATE, icon="redo")
        b.SetToolTip("Ctrl+Y")
        b.Bind(wx.EVT_BUTTON, lambda e: self.erase_redo())
        r1b.Add(b, 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 3)
        b = ui.FlatButton(self, T("Zrušiť úpravy"), ui.SLATE, icon="trash")
        b.Bind(wx.EVT_BUTTON, lambda e: self.erase_clear())
        r1b.Add(b, 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 3)
        b = ui.FlatButton(self, T("Podporiť vývoj"), ui.PINK, bold=True, icon="heart")
        b.SetToolTip(T("Doplnok je zadarmo. Ak ti šetrí čas, môžeš podporiť ďalší vývoj dobrovoľným príspevkom."))
        b.Bind(wx.EVT_BUTTON, lambda e: self.on_donate())
        r1.Add(b, 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 3)
        self.btn_restart = ui.FlatButton(self, T("⟳ Nová verzia – reštartovať doplnok"), ui.YELLOW, fg=ui.TEXT, bold=True, icon="refresh")
        self.btn_restart.Bind(wx.EVT_BUTTON, self.on_restart)
        self.btn_restart.Hide()
        r1.Add(self.btn_restart, 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 3)
        right.Add(r1, 0, wx.TOP | wx.LEFT, 5)
        right.Add(r1b, 0, wx.LEFT, 5)

        self.preview = Preview(self)
        self.preview.mesh_fn = self.mesh_preview
        right.Add(self.preview, 1, wx.EXPAND | wx.ALL, 6)
        self.info = wx.StaticText(self, label="")
        right.Add(self.info, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, 8)

        # ===== laser =====
        mp = wx.Panel(self)
        mp.SetBackgroundColour(ui.CARD)
        mb = wx.BoxSizer(wx.VERTICAL)

        self.status = ui.StatusPanel(mp)
        mb.Add(self.status, 0, wx.EXPAND | wx.ALL, 8)

        r2 = wx.BoxSizer(wx.HORIZONTAL)
        self.port = wx.ComboBox(mp, size=(190, -1))
        r2.Add(self.port, 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 3)
        b = ui.FlatButton(mp, "↻", ui.SLATE, size=(36, 34), icon="refresh")
        b.Bind(wx.EVT_BUTTON, lambda e: self.refresh_ports())
        r2.Add(b, 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 3)
        self.btn_conn = ui.FlatButton(mp, T("Pripojiť"), ui.BLUE, size=(140, 34), bold=True, icon="plug")
        self.btn_conn.Bind(wx.EVT_BUTTON, self.on_connect)
        r2.Add(self.btn_conn, 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 3)
        mb.Add(r2, 0, wx.LEFT | wx.RIGHT, 5)

        # posuv ako šípky na klávesnici, v strede veľký Home
        jog = wx.BoxSizer(wx.HORIZONTAL)
        pad = wx.FlexGridSizer(3, 3, 4, 4)
        cell = {"↑": (76, 46), "↓": (76, 46), "←": (60, 62), "→": (60, 62)}
        for r_ in range(3):
            for c_ in range(3):
                key = {(0, 1): "↑", (1, 0): "←", (1, 2): "→", (2, 1): "↓", (1, 1): "home"}.get((r_, c_))
                if key is None:
                    pad.Add((60 if c_ != 1 else 76, 46 if r_ != 1 else 62))
                elif key == "home":
                    b = ui.FlatButton(mp, T("⌂ Home"), ui.BLUE, size=(76, 62), bold=True, pt=10, icon="home")
                    b.SetToolTip(T("Home – nájde domovskú polohu ($H)"))
                    b.Bind(wx.EVT_BUTTON, lambda e: self.g.send_line("$H"))
                    pad.Add(b)
                else:
                    dx, dy = {"↑": (0, 1), "↓": (0, -1), "←": (-1, 0), "→": (1, 0)}[key]
                    glyph = {"↑": "▲", "↓": "▼", "←": "◀", "→": "▶"}[key]
                    b = ui.FlatButton(mp, glyph, ui.SLATE, size=cell[key], bold=True, pt=15,
                                      icon={"↑": "up", "↓": "down", "←": "left", "→": "right"}[key])
                    b.SetToolTip({"←": "X −", "→": "X +", "↓": "Y −", "↑": "Y +"}[key])
                    b.Bind(wx.EVT_BUTTON, lambda e, a=dx, c=dy: self.jog(a, c))
                    pad.Add(b)
        jog.Add(pad, 0, wx.ALL, 6)

        side = wx.BoxSizer(wx.VERTICAL)
        r3a = wx.BoxSizer(wx.HORIZONTAL)
        r3a.Add(wx.StaticText(mp, label=T("Krok mm")), 0, wx.ALIGN_CENTER_VERTICAL | wx.ALL, 3)
        self.step = wx.Choice(mp, choices=["0.1", "1", "10", "50"])
        self.step.SetSelection(2)
        r3a.Add(self.step, 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 3)
        b = ui.FlatButton(mp, T("Odomknúť $X"), ui.SLATE, size=(170, 34), icon="unlock")
        b.Bind(wx.EVT_BUTTON, lambda e: self.g.send_line("$X"))
        r3a.Add(b, 0, wx.LEFT | wx.ALIGN_CENTER_VERTICAL, 12)
        side.Add(r3a, 0, wx.BOTTOM, 4)
        # ručné nulovanie osí (pracovná nula G54 na aktuálnej polohe)
        r0 = wx.BoxSizer(wx.HORIZONTAL)
        r0.Add(wx.StaticText(mp, label=T("Nula")), 0, wx.ALIGN_CENTER_VERTICAL | wx.ALL, 3)
        self.zero_btns = {}
        for ax, col in (("X", wx.Colour(200, 70, 70)), ("Y", wx.Colour(60, 150, 70)), ("Z", wx.Colour(60, 110, 200)),
                        ("XYZ", ui.SLATE)):
            b = ui.FlatButton(mp, ax + "0" if len(ax) == 1 else T("Všetko 0"), col, size=(54 if len(ax) == 1 else 86, 32),
                              bold=True)
            b.SetToolTip(T("Aktuálna poloha = pracovná nula osi %s (G10 L20 P1)") % ax)
            b.Bind(wx.EVT_BUTTON, lambda e, a=ax: self.zero_axes(a))
            r0.Add(b, 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 3)
            self.zero_btns[ax] = b
        side.Add(r0, 0, wx.BOTTOM, 4)
        r3 = wx.BoxSizer(wx.HORIZONTAL)
        r3.Add(wx.StaticText(mp, label=T("Lúč %")), 0, wx.ALIGN_CENTER_VERTICAL | wx.ALL, 3)
        self.fire_pw = wx.SpinCtrlDouble(mp, min=0.1, max=100, inc=0.5, initial=float(self.s.get("fire_power", 1.0)),
                                         size=(75, -1))
        self.fire_pw.SetDigits(1)
        self.fire_pw.SetToolTip(T("Výkon ručne zapnutého lúča (ostrenie). Zmena platí hneď aj pri zapnutom lúči."))
        self.fire_pw.Bind(wx.EVT_SPINCTRLDOUBLE, self.on_fire_power)
        self.fire_pw.Bind(wx.EVT_TEXT, self.on_fire_power)
        r3.Add(self.fire_pw, 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 3)
        self.btn_fire = ui.FlatButton(mp, T("💡 Zapnúť lúč"), ui.PURPLE, size=(170, 34), bold=True, icon="bulb")
        self.btn_fire.SetToolTip(T("Ručne zapne laser na mieste (na zaostrenie). Pri posuve, ráme, štarte alebo STOP sa vypne.\n"
                                 "POZOR: nastav malý výkon a používaj ochranné okuliare."))
        self.btn_fire.Bind(wx.EVT_BUTTON, self.on_fire)
        r3.Add(self.btn_fire, 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 3)
        side.Add(r3, 0, wx.BOTTOM, 4)
        self.r3 = r3
        rz = wx.BoxSizer(wx.HORIZONTAL)
        for lab, dz, ic in (("Z ▲", 1, "up"), ("Z ▼", -1, "down")):
            b = ui.FlatButton(mp, lab, ui.SLATE, size=(64, 34), bold=True, icon=ic)
            b.SetToolTip(T("Posun Z o krok (max 1 mm na krok)"))
            b.Bind(wx.EVT_BUTTON, lambda e, d=dz: self.jog_z(d))
            rz.Add(b, 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 3)
        b = ui.FlatButton(mp, T("Sonda Z"), ui.PURPLE, size=(100, 34), bold=True, icon="down")
        b.SetToolTip(T("G38.2: nástroj pomaly klesá, kým sa nedotkne medi (krokosvorka na fréze),\n"
                       "druhý dotyk kúsok vyššie pomalšie (presne), Z0 = povrch medi + hrúbka sondy, potom 5 mm hore."))
        b.Bind(wx.EVT_BUTTON, lambda e: self.probe_z())
        rz.Add(b, 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 3)
        b = ui.FlatButton(mp, T("Autolevel"), ui.ORANGE, size=(110, 34), bold=True, icon="frame")
        b.SetToolTip(T("Osonduje celú DPS v mriežke (záložka CNC – Mesh) a uloží mapu výšok.\n"
                       "Pred tým: X/Y nula v ľavom dolnom rohu DPS, Z0 sondou, krokosvorka na fréze.\n"
                       "Štart potom frézuje s prepočtom Z podľa mapy."))
        b.Bind(wx.EVT_BUTTON, lambda e: self.autolevel())
        rz.Add(b, 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 3)
        side.Add(rz, 0, wx.BOTTOM, 4)
        self.rz = rz
        rr = wx.BoxSizer(wx.HORIZONTAL)
        b = ui.FlatButton(mp, T("Vŕtať ref. diery"), ui.SLATE, size=(130, 32), icon="down")
        b.SetToolTip(T("Strana F.Cu: vyvŕta 2 referenčné diery skrz kus (vrták upnúť, Z0 sondou)."))
        b.Bind(wx.EVT_BUTTON, lambda e: self.reg_drill())
        rr.Add(b, 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 3)
        for i in (1, 2):
            b = ui.FlatButton(mp, T("Bod %d = tu") % i, ui.PURPLE, size=(92, 32), bold=True)
            b.SetToolTip(T("Strana B.Cu: najeď hrotom presne nad dieru %s a stlač.") %
                         (T("vpravo dole") if i == 1 else T("vľavo hore")))
            b.Bind(wx.EVT_BUTTON, lambda e, n=i: self.reg_point(n))
            rr.Add(b, 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 3)
        side.Add(rr, 0, wx.BOTTOM, 4)
        self.rr = rr

        self.origin_cur = wx.CheckBox(mp, label=T("Roh dosky = poloha hlavy"))
        self.origin_cur.SetToolTip(T("Ľavý dolný roh dosky = aktuálna poloha hlavy (inak absolútne súradnice + posun X/Y, ako v LightBurne)"))
        self.origin_cur.Bind(wx.EVT_CHECKBOX, self.on_ctrl)
        side.Add(self.origin_cur, 0, wx.ALL, 4)
        jog.Add(side, 0, wx.ALIGN_CENTER_VERTICAL | wx.LEFT, 14)
        mb.Add(jog, 0, wx.LEFT | wx.RIGHT, 5)

        # hlavné tlačidlá
        # hlavné tlačidlá a rámy v jednej mriežke 4 stĺpce – zarovnané pod sebou
        r4 = wx.GridSizer(0, 4, 6, 6)
        BW = 140
        self.btn_frame = ui.FlatButton(mp, T("Rám"), ui.ORANGE, size=(BW, 46), bold=True, pt=11, icon="frame")
        self.btn_frame.Bind(wx.EVT_BUTTON, self.on_frame)
        self.btn_start = ui.FlatButton(mp, T("▶ Štart"), ui.GREEN, size=(BW, 46), bold=True, pt=11, icon="play")
        self.btn_start.Bind(wx.EVT_BUTTON, self.on_start)
        self.btn_pause = ui.FlatButton(mp, T("❚❚ Pauza"), ui.SLATE, size=(BW, 46), bold=True, pt=11, icon="pause")
        self.btn_pause.Bind(wx.EVT_BUTTON, self.on_pause)
        self.btn_stop = ui.FlatButton(mp, "■ STOP", ui.RED, size=(BW, 46), bold=True, pt=11, icon="stop")
        self.btn_stop.Bind(wx.EVT_BUTTON, self.on_stop)
        for b in (self.btn_frame, self.btn_start, self.btn_pause, self.btn_stop):
            r4.Add(b, 0, wx.EXPAND)
        r4b = r4
        self.corner = wx.Choice(mp, choices=[T("↙ ľavý dolný"), T("↘ pravý dolný"), T("↗ pravý horný"), T("↖ ľavý horný")])
        self.corner.SetSelection(0)
        r4b.Add(self.corner, 0, wx.ALIGN_CENTER_VERTICAL | wx.EXPAND)
        self.btn_corner = ui.FlatButton(mp, T("Rám rohu"), ui.ORANGE, size=(BW, 36), icon="corner")
        self.btn_corner.SetToolTip(T("Laser (výkon rámu) kreslí dookola L presne v rohu dosky – prilož k nemu roh DPS."))
        self.btn_corner.Bind(wx.EVT_BUTTON, lambda e: self.on_frame(e, corner=True))
        r4b.Add(self.btn_corner, 0, wx.EXPAND)
        self.btn_blank = ui.FlatButton(mp, T("Rám kusu"), ui.ORANGE, size=(BW, 36), icon="blank")
        self.btn_blank.SetToolTip(T("Laser (výkon rámu) obieha dookola celý kus DPS – skontroluj, že leží pri doraze."))
        self.btn_blank.Bind(wx.EVT_BUTTON, lambda e: self.on_frame(e, corner="blank"))
        r4b.Add(self.btn_blank, 0, wx.EXPAND)
        self.btn_pad = ui.FlatButton(mp, T("Rám plôšky"), ui.ORANGE, size=(BW, 36), icon="pad")
        self.btn_pad.SetToolTip(T("Nástroj „◎ Vybrať plôšku“ → klikni na plôšku v náhľade. Laser (výkon rámu) ju obkresľuje\n"
                                "dookola – posuň hotovú DPS tak, aby svetlo sedelo presne na plôške."))
        self.btn_pad.Bind(wx.EVT_BUTTON, lambda e: self.on_frame(e, corner="pad"))
        r4b.Add(self.btn_pad, 0, wx.EXPAND)
        self.btn_fix = ui.FlatButton(mp, T("Opraviť plôšku"), ui.PURPLE, size=(BW, 36), icon="pad")
        self.btn_fix.SetToolTip(T("Nástroj „◎ Vybrať plôšku“ → klikni na plôšku (spoj), ktorá sa nevyfrézovala / nevypálila dobre.\n"
                                "Stroj prejde znova len dráhy okolo nej (s tou istou nulou, zarovnaním a autolevelom).\n"
                                "Tip: pre CNC najprv pridaj 0,01–0,02 mm do hĺbky frézovania."))
        self.btn_fix.Bind(wx.EVT_BUTTON, lambda e: self.on_repair())
        r4b.Add(self.btn_fix, 0, wx.EXPAND)
        mb.Add(r4, 0, wx.ALL, 8)
        self.gauge = wx.Gauge(mp, range=1000, size=(160, 8))
        mb.Add(self.gauge, 0, wx.EXPAND | wx.ALL, 8)
        mp.SetSizer(mb)
        right.Add(mp, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, 6)

        # log + konzola
        self.logbox = wx.TextCtrl(self, style=wx.TE_MULTILINE | wx.TE_READONLY | wx.BORDER_NONE, size=(-1, 100))
        self.logbox.SetBackgroundColour(ui.DARK)
        self.logbox.SetForegroundColour(wx.Colour(190, 230, 200))
        self.logbox.SetFont(wx.Font(9, wx.FONTFAMILY_TELETYPE, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_NORMAL))
        right.Add(self.logbox, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.TOP, 6)
        r5 = wx.BoxSizer(wx.HORIZONTAL)
        r5.Add(wx.StaticText(self, label=T("Príkaz")), 0, wx.ALIGN_CENTER_VERTICAL | wx.ALL, 3)
        self.cmd = wx.TextCtrl(self, style=wx.TE_PROCESS_ENTER)
        self.cmd.SetToolTip(T("Príkaz pre GRBL, Enter = poslať (napr. $$, ?, $X)"))
        self.cmd.Bind(wx.EVT_TEXT_ENTER, self.on_cmd)
        r5.Add(self.cmd, 1, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 3)
        b = ui.FlatButton(self, T("Poslať"), ui.SLATE, icon="send")
        b.Bind(wx.EVT_BUTTON, self.on_cmd)
        r5.Add(b, 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 3)
        b = ui.FlatButton(self, T("$$ nastavenia"), ui.SLATE, icon="gear")
        b.Bind(wx.EVT_BUTTON, lambda e: self.send_cmd("$$"))
        r5.Add(b, 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 3)
        right.Add(r5, 0, wx.EXPAND | wx.ALL, 4)
        root.Add(right, 1, wx.EXPAND)
        self.SetSizer(root)
        # okno nesmie byť väčšie ako obrazovka
        d = wx.GetClientDisplayRect()
        self.SetSize((min(self.GetSize().width, d.width), min(self.GetSize().height, d.height)))
        # koliesko nad nastavením mení hodnotu len po kliknutí do poľa (inak roluje záložku)
        wheel_ctrls = [c for c, _ in self.ctrls.values() if not isinstance(c, wx.CheckBox)]
        wheel_ctrls += [self.preset, self.erase_d, self.step, self.corner, self.tool, self.port, self.fire_pw]
        for c in wheel_ctrls:
            # SpinCtrlDouble je na Windows text + šípky – koliesko chodí aj do detí
            for w in [c] + list(c.GetChildren()):
                w.Bind(wx.EVT_MOUSEWHEEL, lambda e, c=c: self._ctrl_wheel(e, c))
        wx.CallAfter(self.on_eraser)
        self.refresh_ports()

    def load_ctrls(self):
        for k, (c, typ) in self.ctrls.items():
            c.SetValue(typ(self.s[k]) if typ is not bool else bool(self.s[k]))
        self.layer.SetSelection((1 if self.s["layer"] == "B.Cu" else 0) +
                                (2 if self.s.get("mask_job") and not self.cnc else 0))
        if self.s["port"]:
            self.port.SetValue(self.s["port"])
        self.origin_cur.SetValue(bool(self.s["origin_current"]))
        if self.s["fill"] and self.s["iso_mode"]:
            self.ctrls["fill"][0].SetValue(False)
        self.update_modes()

    def read_ctrls(self):
        self.s["lang"] = i18n.LANG
        for k, (c, typ) in self.ctrls.items():
            self.s[k] = typ(c.GetValue())
        sel = self.layer.GetStringSelection()
        self.s["layer"] = "B.Cu" if sel.startswith("B") else "F.Cu"   # meď danej strany (zrkadlenie, plôšky)
        self.s["mask_job"] = sel.endswith("Mask") and not self.cnc
        self.s["machine"] = "cnc" if self.machine.GetSelection() == 1 else "laser"
        self.s["port"] = self.port.GetValue().split(" ")[0]
        self.s["origin_current"] = self.origin_cur.GetValue()

    # ---------- guma ----------
    def _strokes(self):
        """Ťahy (guma / linka / výplň) pre aktuálnu vrstvu – (druh, body relatívne k ľavému dolnému rohu dosky)."""
        if not hasattr(self, "_erase"):
            self._erase = {"F.Cu": [], "B.Cu": []}
        key = self.layer.GetStringSelection()
        return self._erase.setdefault(key, [])

    def _apply(self, job, kind, pts):
        """pts v súradniciach úlohy."""
        if kind == "erase":
            geometry.erase_job(job, pts)
        elif kind == "fill":
            geometry.fill_job(job, pts)
        elif kind in ("line", "poly") and len(pts) >= 2:
            job.drawn.append(geometry.simplify(np.array([(x, y) for x, y, _ in pts], float), 0.01))
        elif kind == "polyfill" and len(pts) >= 3:
            geometry.fill_poly(job, [(x, y) for x, y, _ in pts])

    def _apply_strokes(self, job):
        bx, by = job.bounds[:2]
        for kind, st in self._strokes():
            self._apply(job, kind, [(x + bx, y + by, r) for x, y, r in st])

    def _erase_size(self):
        try:
            self.preview.erase_r = float(self.erase_d.GetValue()) / 2
        except (TypeError, ValueError):
            pass
        self.preview.Refresh()

    def on_eraser(self, _=None):
        i = self.tool.GetSelection()
        self.preview.eraser = True          # nástroj je vždy aktívny (posun náhľadu = stredné tlačidlo)
        self.preview.tool = ["pick", "erase", "line", "fill", "seg", "rect", "circle", "ellipse"][max(0, i)]
        self._erase_size()
        self.preview.on_erase = self._erase_live
        self.preview.on_erase_done = self._erase_end
        cur = wx.CURSOR_DEFAULT
        if self.preview.eraser:
            cur = wx.CURSOR_BLANK if self.preview.tool in ("erase", "line", "fill") else wx.CURSOR_CROSS
        self.preview.SetCursor(wx.Cursor(cur))
        self.preview.Refresh()

    def _erase_live(self, circles):
        if not self.job or self.g.running:
            return
        kind = self.preview.tool
        if not getattr(self, "_stroke", None):
            self._stroke = []
            if kind == "line":
                self.job.drawn.append(np.zeros((0, 2)))      # rozpracovaná linka
        bx, by = self.job.bounds[:2]
        self._stroke.extend((x - bx, y - by, r) for x, y, r in circles)
        if kind == "line":
            self.job.drawn[-1] = np.array([(x + bx, y + by) for x, y, _ in self._stroke], float)
        else:
            self._apply(self.job, kind, circles)
        self.preview._cj = None          # prepočítať cache kreslenia
        self.preview.Refresh()
        self.preview.Update()

    def _erase_end(self):
        if getattr(self, "_stroke", None):
            kind = self.preview.tool
            if kind == "line":
                bx, by = self.job.bounds[:2]
                if len(self._stroke) >= 2:
                    self.job.drawn[-1] = geometry.simplify(
                        np.array([(x + bx, y + by) for x, y, _ in self._stroke], float), 0.01)
                else:
                    self.job.drawn.pop()
                    self._stroke = []
                    return
            self._strokes().append((kind, self._stroke))
            self._redo_list().clear()       # nový ťah ruší „dopredu“
            self._stroke = []
            self.preview._cj = None
            self.preview.Refresh()
            self._after_edit()

    def _after_edit(self):
        """Po gumovaní: nový G-kód a odhad času (bez novej extrakcie z KiCadu)."""
        if not self.job:
            return
        self.lines = self._gen()
        length, t = self._stats()
        self.log(T("Úpravy: %d ťahov, %d riadkov G-kódu, odhad %d min %02d s") % (len(self._strokes()), len(self.lines), t // 60, t % 60))

    def _redo_list(self):
        if not hasattr(self, "_redo"):
            self._redo = {}
        return self._redo.setdefault(self.layer.GetStringSelection(), [])

    def erase_undo(self):
        st = self._strokes()
        if st:
            self._redo_list().append(st.pop())
            self.recompute()

    def erase_redo(self):
        rd = self._redo_list()
        if rd:
            self._strokes().append(rd.pop())
            self.recompute()

    def erase_clear(self):
        st = self._strokes()
        if st:
            self._redo_list().extend(reversed(st))     # „Dopredu“ vráti ťahy späť po jednom
            st.clear()
            self.recompute()

    def on_lang(self, _=None):
        code = i18n.LANGS[self.lang.GetSelection()]
        if code == i18n.LANG:
            return
        if self.g.running:
            wx.MessageBox(T("Pálenie beží – reštart až po dokončení."), "DPS Engraver", parent=self)
            self.lang.SetSelection(i18n.LANGS.index(i18n.LANG))
            return
        self.s["lang"] = code
        i18n.set_lang(code)
        self.on_restart()             # okno sa postaví znova v novom jazyku

    def on_shape(self, kind, p0, p1):
        """Hotový tvar z náhľadu: uzavretý → linka alebo výplň podľa voľby, úsečka → linka."""
        if not self.job or self.g.running:
            return
        pts = geometry.shape_points(kind, p0, p1)
        fill = kind != "seg" and self.shape_mode.GetSelection() == 1
        bx, by = self.job.bounds[:2]
        rel = [(x - bx, y - by, 0.0) for x, y in pts]
        st = ("polyfill" if fill else "poly", rel)
        self._strokes().append(st)
        self._redo_list().clear()
        self._apply(self.job, st[0], [(x + bx, y + by, 0.0) for x, y, _ in rel])
        self.preview._cj = None
        self.preview.Refresh()
        self._after_edit()

    def on_pad_picked(self, i):
        if i is None:
            self.log(T("Plôška: nič pod kurzorom."))
            return
        a = np.vstack(self.job.pads[i])
        x0, y0 = a.min(axis=0)
        x1, y1 = a.max(axis=0)
        self.log(T("Vybraná plôška: stred X %.2f Y %.2f, %.2f × %.2f mm – teraz „Rám plôšky“.")
                 % ((x0 + x1) / 2, (y0 + y1) / 2, x1 - x0, y1 - y0))

    def _ctrl_wheel(self, e, c):
        f = wx.Window.FindFocus()
        if f is not None and (f is c or f.GetParent() is c):
            e.Skip()                     # pole má focus (klikol si doň) – koliesko mení hodnotu
            return
        w = c.GetParent()
        while w is not None and not isinstance(w, wx.ScrolledWindow):
            w = w.GetParent()
        if w is not None:
            rot = e.GetWheelRotation() / max(1, e.GetWheelDelta())
            x, y = w.GetViewStart()
            w.Scroll(x, max(0, y - int(rot * 3)))
        # inak koliesko zahoď – hodnota sa nezmení

    def ctrl_values(self):
        v = {}
        for k, (c, typ) in self.ctrls.items():
            try:
                v[k] = typ(c.GetValue())
            except (TypeError, ValueError):
                v[k] = None
        v["layer"] = self.layer.GetStringSelection()
        v["origin_current"] = self.origin_cur.GetValue()
        v["machine"] = self.machine.GetSelection()
        return v

    def update_modes(self, changed=None):
        """Plná výplň a úsporný režim sa vylučujú; nastavenia neaktívneho režimu sú sivé."""
        fill, iso = self.ctrls["fill"][0], self.ctrls["iso_mode"][0]
        if changed is fill and fill.GetValue():
            iso.SetValue(False)
        elif changed is iso and iso.GetValue():
            fill.SetValue(False)
        mask = hasattr(self, "layer") and self.layer.GetStringSelection().endswith("Mask")
        for k in ("power", "speed", "line_step", "passes", "overscan", "bidirectional"):
            self.ctrls[k][0].Enable(fill.GetValue() or mask)      # maska páli výplňou
        for k in ("iso_lines", "iso_step", "iso_group"):
            self.ctrls[k][0].Enable(iso.GetValue())
        # pri „Roh dosky = poloha hlavy“ sa posun nepoužíva (je 0) – sivé
        if hasattr(self, "origin_cur"):
            for k in ("offset_x", "offset_y"):
                self.ctrls[k][0].Enable(not self.origin_cur.GetValue() or self.ctrls["blank_on"][0].GetValue())
        for k in ("blank_w", "blank_h"):
            self.ctrls[k][0].Enable(self.ctrls["blank_on"][0].GetValue())
        if hasattr(self, "btn_blank"):
            self.btn_blank.Enable(self.ctrls["blank_on"][0].GetValue() and not getattr(self, "_frame_on", False))
        cm = self.ctrls["corner_marks"][0].GetValue()
        e = self.ctrls["edge_mark"][0].GetValue() or cm
        for k in ("edge_power", "edge_speed", "edge_passes"):
            self.ctrls[k][0].Enable(e)
        for k in ("mark_len", "mark_gap"):
            self.ctrls[k][0].Enable(cm)
        cnc = self.cnc
        for k in LASER_ONLY:
            if cnc:
                self.ctrls[k][0].Enable(False)
            elif k in ("compensation", "drill_mark", "frame_power", "frame_loop", "s_max", "fill", "iso_mode",
                       "outline", "outline_power", "outline_speed", "outline_passes"):
                self.ctrls[k][0].Enable(True)
        for k, (c, _t) in self.ctrls.items():
            if k.startswith(("cnc_", "al_", "reg_")) or k == "travel_z":
                c.Enable(cnc)
        if cnc:
            self.ctrls["cnc_overlap"][0].Enable(self.ctrls["cnc_lines"][0].GetValue() > 1)
            self.ctrls["cnc_drill_depth"][0].Enable(self.ctrls["cnc_drill_mark"][0].GetValue())
            self.ctrls["cnc_edge_depth"][0].Enable(e)
            cc = self.ctrls["cnc_cut"][0].GetValue()
            tb = cc and self.ctrls["tab_n"][0].GetValue() > 0
            for k in ("pcb_thick", "cut_step", "cut_feed", "cut_plunge", "tab_n"):
                self.ctrls[k][0].Enable(cc)
            for k in ("tab_w", "tab_h"):
                self.ctrls[k][0].Enable(tb)
        else:
            for k in ("cnc_cut", "pcb_thick", "cut_step", "cut_feed", "cut_plunge", "tab_n", "tab_w", "tab_h"):
                self.ctrls[k][0].Enable(False)
        if hasattr(self, "layer"):
            for i in (2, 3):
                self.layer.EnableItem(i, not cnc)
        if hasattr(self, "status"):
            self.status.cnc = cnc
            self.status.Refresh()
        if hasattr(self, "zero_btns"):
            self.zero_btns["Z"].Show(cnc)
            self.zero_btns["XYZ"].SetLabel(T("Všetko 0") if cnc else "XY0")
        if hasattr(self, "rz"):
            self._show_sizer(self.r3, not cnc)
            self._show_sizer(self.rz, cnc)
            self._show_sizer(self.rr, cnc and self.ctrls["reg_on"][0].GetValue())
            self.Layout()

    @property
    def cnc(self):
        return hasattr(self, "machine") and self.machine.GetSelection() == 1

    @staticmethod
    def _show_sizer(sz, show):
        for it in sz.GetChildren():
            w = it.GetWindow()
            if w:
                w.Show(show)

    def on_machine(self, _=None):
        """Prepnutie Laser ↔ CNC: vymení adresu, plochu a dráhu stroja, odpojí sa."""
        new = "cnc" if self.machine.GetSelection() == 1 else "laser"
        cur = self.s.get("machine", "laser")
        if self.g.running or getattr(self, "_frame_on", False):
            self.machine.SetSelection(1 if cur == "cnc" else 0)
            wx.MessageBox(T("Počas práce stroja sa prepnúť nedá."), "DPS Engraver", parent=self)
            return
        self.beam_off()
        if self.g.connected:
            self.on_connect(None)          # odpojiť – iný stroj má inú adresu
        self.machine.SetSelection(1 if cur == "cnc" else 0)
        self.read_ctrls()                  # uloží hodnoty pod pôvodný stroj
        self.machine.SetSelection(1 if new == "cnc" else 0)
        settings.switch_machine(self.s, new)
        if new == "cnc":
            self.s["mask_job"] = False
        self.load_ctrls()
        self.refresh_ports()
        self.port.SetValue(self.s["port"] or "")
        self.update_modes()
        if new == "cnc":
            self.nb.SetSelection(4)
        self.log(T("Stroj: %s (%s)") % (T("CNC gravírka") if new == "cnc" else T("Laser"), self.s["port"]))
        self.recompute()

    def on_ctrl(self, e=None):
        if e is not None:
            e.Skip()
            if e.GetEventObject() in (self.ctrls["fill"][0], self.ctrls["iso_mode"][0], self.ctrls["edge_mark"][0],
                                      self.ctrls["corner_marks"][0], self.ctrls["blank_on"][0],
                                      self.ctrls["reg_on"][0],
                                      getattr(self, "origin_cur", None)):
                self.update_modes(e.GetEventObject())
        t = getattr(self, "_auto", None)
        if t is not None and t.IsRunning():
            t.Restart(250)
        else:
            self._auto = wx.CallLater(250, self.auto_recompute)

    def auto_recompute(self):
        if not self or self.g.running:
            return
        if self.ctrl_values() != getattr(self, "_last_vals", None):
            self.recompute()

    def log(self, t):
        self.logbox.AppendText(t + "\n")
        p = getattr(self, "pend", None)
        if p:
            p.log(t)

    # ---------- výpočet ----------
    def recompute(self, use_head=False):
        self.read_ctrls()
        self.s["_mirrored"] = self.s["layer"] == "B.Cu" and self.s["mirror_bottom"]
        if self.s["origin_current"] and not self.s["blank_on"]:
            # ľavý dolný roh dosky = pracovná nula (G10 L20 P1 X0 Y0 na mieste hlavy).
            # Pozor: po $H je strojová poloha záporná (napr. -199), preto sa NEpoužíva MPos.
            self.s["offset_x"], self.s["offset_y"] = 0.0, 0.0
            self.load_ctrls()
            if use_head:
                self.log(T("Pôvod úlohy = poloha hlavy (stroj X %.2f Y %.2f)") % self.g.pos[:2])
        try:
            with wx.BusyCursor():
                mask = bool(self.s["mask_job"])
                self.s["_mask"] = mask
                ctx = (self.s["layer"], mask)
                if getattr(self, "_sel_ctx", None) != ctx:     # iná vrstva/úloha = iné plôšky
                    self.preview.sel_pad = None
                    self._sel_ctx = ctx
                es = self.eff()
                offs = [es["iso_step"] * (k + 1) for k in range(int(es["iso_lines"]))] \
                    if es["iso_mode"] and not mask else []
                r = self.source(es["layer"], 0.0 if mask else es["compensation"], offs, mask)
                b, c, d, (cx, cy) = r[:4]
                cont = r[4] if len(r) > 4 else []
                pads = r[5] if len(r) > 5 else []
                mirror = self.s["layer"] == "B.Cu" and self.s["mirror_bottom"]
                b = geometry.transform(b, mirror, cx)
                c = geometry.transform(c, mirror, cx)
                d = [((2 * cx - x) if mirror else x, -y, dia) for x, y, dia in d]
                cont = [geometry.transform(rr, mirror, cx) for rr in cont]
                pads = [geometry.transform(p, mirror, cx) for p in pads]
                self.job = geometry.build_job(b, c, d, es, cont, pads)
                self._apply_strokes(self.job)
                if self.cnc and self.s.get("reg_on"):
                    if self.s["layer"] == "F.Cu":
                        a_, b_ = gcode.reg_points(self.job.bounds, float(self.s["reg_gap"]))
                        self.s["reg_data"] = {"a": list(a_), "b": list(b_), "bounds": list(self.job.bounds)}
                        self.job.holes = list(self.job.holes) + [(a_[0], a_[1], 1.0), (b_[0], b_[1], 1.0)]
                    elif self.s.get("reg_data"):
                        for x_, y_ in gcode.reg_expected(self.s["reg_data"], self.job.bounds):
                            self.job.holes = list(self.job.holes) + [(x_, y_, 1.0)]
                self.lines = self._gen()
        except Exception as e:
            self.job = None
            self.lines = []
            self.info.SetLabel(T("Chyba: %s") % e)
            self.log(T("Chyba výpočtu: %s") % e)
            self.preview.job = None
            self.preview.Refresh()
            self._last_vals = self.ctrl_values()
            return
        x0, y0, x1, y1 = self.job.bounds
        length, t = self._stats()
        fits = x0 >= 0 and y0 >= 0 and x1 <= self.s["area_x"] and y1 <= self.s["area_y"]
        msg = T("zmestí sa") if fits else T("!!! MIMO PRACOVNEJ PLOCHY !!!")
        if self.job.blank:
            bw, bh = self.job.blank[2:]
            on_blank = x0 >= 0 and y0 >= 0 and x1 <= bw and y1 <= bh
            fits = fits and on_blank
            if not on_blank:
                msg = T("!!! DOSKA PRESAHUJE KUS DPS !!!")
        self.info.SetLabel(T("Doska %.1f × %.1f mm, poloha X %.1f–%.1f  Y %.1f–%.1f\n%d riadkov, odhad %d min %02d s   |   %s")
                           % (x1 - x0, y1 - y0, x0, x1, y0, y1, len(self.lines), t // 60, t % 60, msg))
        self.info.SetForegroundColour(wx.Colour(0, 120, 0) if fits else wx.RED)
        self.Layout()
        self.preview.job = self.job
        es = self.eff()
        self.preview.holes = self.cnc and bool(es.get("cnc_drill_mark"))
        self.preview.cnc_info = (T("CNC: %d drážok × %.2f mm, hĺbka %.2f mm, %d dier") % (
            int(es["cnc_lines"]), es["cnc_tool_w"], es["cnc_depth"],
            len(self.job.holes) if es.get("cnc_drill_mark") else 0)) if self.cnc else ""
        self.preview.passes = (int(es["passes"]), int(es["outline_passes"]), bool(es["iso_mode"]),
                               int(es["edge_passes"]))
        self.preview.area = (self.s["area_x"], self.s["area_y"])
        self.preview.Refresh()
        self._last_vals = self.ctrl_values()
        settings.save(self.s, self.presets)

    def eff(self):
        """Nastavenia pre výpočet. CNC: obrys medi posunutý o polovicu drážky + ďalšie drážky
        (úsporný režim s rozostupom šírka × (1 − prekrytie)), bez výplne, rám bez lúča."""
        es = dict(self.s)
        if not self.cnc:
            return es
        w = float(self.s["cnc_tool_w"])
        es.update(fill=False, iso_mode=True, iso_lines=max(0, int(self.s["cnc_lines"]) - 1),
                  iso_step=max(0.01, w * (1.0 - self.s["cnc_overlap"] / 100.0)), compensation=w / 2.0,
                  outline=True, outline_passes=1, passes=1, edge_passes=1, drill_mark=0.0, mask_job=False,
                  _mask=False, outline_speed=self.s["cnc_feed"], edge_speed=self.s["cnc_feed"],
                  frame_power=0.0, speed=self.s["cnc_feed"], overscan=0.0,
                  line_step=max(0.01, w * (1.0 - self.s["cnc_overlap"] / 100.0)), _cut_r=w / 2.0)
        return es

    def _gen(self):
        es = self.eff()
        if self.cnc:                   # ručná výplň = vyfrézovanie plochy riadkami (rozostup drážok)
            return gcode.generate_cnc(self.job, es, self.name)
        return gcode.generate(self.job, es, self.name)

    def _stats(self):
        es = self.eff()
        length, t = geometry.job_stats(self.job, es)
        if self.cnc:
            t += int(es["cnc_dwell"]) + (2 * len(self.job.holes) if es.get("cnc_drill_mark") else 0)
            if es.get("cnc_cut") and self.job.cut:
                layers = math.ceil(es["pcb_thick"] / 2.0 / max(0.02, es["cut_step"]) - 1e-6)
                d = sum(float(np.sum(np.hypot(*np.diff(r, axis=0).T))) for r, _tb in self.job.cut)
                length += d * layers
                t += d * layers / max(1.0, es["cut_feed"]) * 60.0 + layers * len(self.job.cut) * (
                    es["pcb_thick"] / 2.0 / max(1.0, es["cut_plunge"]) * 60.0)
        return length, int(t)

    def on_donate(self):
        """Okno podpory: poďakovanie, príspevok cez PayPal, nahlásenie chyby / námetu."""
        from . import version
        url = getattr(version, "DONATE_URL", "")
        mail = getattr(version, "CONTACT_EMAIL", "")
        dlg = wx.Dialog(self, title=T("Podporiť vývoj") + " – DPS Engraver")
        v = wx.BoxSizer(wx.VERTICAL)
        h = wx.StaticText(dlg, label=T("Ďakujem, že používaš DPS Engraver! ❤"))
        f = h.GetFont()
        f.SetPointSize(f.GetPointSize() + 4)
        f.SetWeight(wx.FONTWEIGHT_BOLD)
        h.SetFont(f)
        v.Add(h, 0, wx.ALL, 14)
        txt = T("Doplnok je zadarmo a vyvíjam ho vo voľnom čase. Budem rád za každý dar – aj malý príspevok "
                "mi veľmi pomôže pokračovať vo vývoji a pridávať nové funkcie.\n\n"
                "Rovnako ma poteší, keď mi pošleš nájdenú chybu alebo námet na zlepšenie. "
                "Napíš, čo sa stalo, verziu doplnku (v%s) a ak môžeš, pridaj obrázok alebo log.") % version.__version__
        st = wx.StaticText(dlg, label=txt)
        st.Wrap(460)
        v.Add(st, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 14)
        row = wx.BoxSizer(wx.HORIZONTAL)
        if url:
            b = ui.FlatButton(dlg, T("Prispieť cez PayPal"), ui.PINK, size=(190, 40), bold=True, icon="heart")
            b.Bind(wx.EVT_BUTTON, lambda e: (wx.LaunchDefaultBrowser(url), self.log(T("Ďakujem za podporu! ❤"))))
            row.Add(b, 0, wx.RIGHT, 8)
        if mail:
            subj = "DPS Engraver v%s" % version.__version__
            b = ui.FlatButton(dlg, T("Nahlásiť chybu / námet"), ui.BLUE, size=(200, 40), bold=True, icon="send")
            b.Bind(wx.EVT_BUTTON, lambda e: wx.LaunchDefaultBrowser("mailto:%s?subject=%s" % (mail, subj.replace(" ", "%20"))))
            row.Add(b, 0, wx.RIGHT, 8)
        v.Add(row, 0, wx.LEFT | wx.RIGHT, 14)
        if mail:
            m = wx.StaticText(dlg, label=T("E-mail: %s") % mail)
            v.Add(m, 0, wx.LEFT | wx.TOP, 14)
        b = wx.Button(dlg, wx.ID_CLOSE, T("Zavrieť"))
        b.Bind(wx.EVT_BUTTON, lambda e: dlg.Destroy())
        v.Add(b, 0, wx.ALIGN_RIGHT | wx.ALL, 14)
        dlg.SetSizerAndFit(v)
        dlg.CentreOnParent()
        dlg.Show()

    def on_wizard(self):
        from . import wizard
        w = getattr(self, "_wiz", None)
        if w:
            try:
                w.Raise()
                return
            except RuntimeError:
                pass
        self._wiz = wizard.Wizard(self)
        self._wiz.Show()

    def on_result(self):
        """Okno s výsledkom (ako bude DPS vyzerať) a odhadom času z G-kódu."""
        if not self.job or not self.lines:
            self.recompute()
        if not self.job or not self.lines:
            return
        from . import sim
        sim.ResultDialog(self, self.job, self.lines, self.eff(), self.cnc).Show()

    def on_preset(self, _):
        p = self.presets.get(self.preset.GetStringSelection(), {})
        self.read_ctrls()
        self.s.update(p)
        self.load_ctrls()
        self.recompute()

    def on_save_preset(self, _):
        name = wx.GetTextFromUser(T("Názov predvoľby:"), T("Uložiť predvoľbu"), self.preset.GetStringSelection(), self)
        if not name:
            return
        self.read_ctrls()
        keys = ("power", "speed", "line_step", "iso_mode", "iso_lines", "iso_step", "iso_group", "passes", "overscan", "outline_power", "outline_speed",
                "outline_passes", "compensation", "drill_mark", "fill", "outline", "bidirectional",
                "edge_mark", "edge_power", "edge_speed", "edge_passes",
                "corner_marks", "mark_len", "mark_gap")
        self.presets[name] = {k: self.s[k] for k in keys}
        self.preset.Set(list(self.presets))
        self.preset.SetStringSelection(name)
        settings.save(self.s, self.presets)

    def on_save(self):
        self.recompute()
        if not self.lines:
            return
        base = os.path.splitext(self.name)[0] if self.name else "doska"
        dlg = wx.FileDialog(self, T("Uložiť G-kód"), defaultFile="%s_%s.gcode" % (os.path.basename(base), self.layer.GetStringSelection().replace(".", "")),
                            defaultDir=os.path.dirname(self.name) if self.name else "",
                            wildcard=T("G-kód (*.gcode;*.nc)|*.gcode;*.nc"), style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT)
        if dlg.ShowModal() == wx.ID_OK:
            with open(dlg.GetPath(), "w", encoding="ascii", errors="replace", newline="\n") as f:
                f.write("\n".join(self.lines) + "\n")
            self.log(T("Uložené: %s") % dlg.GetPath())
        dlg.Destroy()

    # ---------- stroj ----------
    def refresh_ports(self):
        cur = self.port.GetValue()
        items = ["%s  (%s)" % p for p in grbl_mod.ports()]
        if grbl_mod.is_network(self.s.get("port", "")):
            items.insert(0, self.s["port"])
        self.port.Set(items)
        self.port.SetValue(cur)

    def on_connect(self, _):
        if self.g.connected:
            if self.g.running:
                self.g.stop()
            self.beam_off()
            self.g.disconnect()
            self.btn_conn.icon = "plug"
            self.btn_conn.SetLabel(T("Pripojiť"))
            self.btn_conn.SetColour(ui.BLUE)
            self.status.set(T("Odpojené"), None, None, "", beam=None)
            return
        port = self.port.GetValue().split(" ")[0]
        if not port:
            wx.MessageBox(T("Zadaj adresu (napr. 192.168.0.111:23) alebo vyber COM port."), "DPS Engraver", parent=self)
            return
        try:
            with wx.BusyCursor():
                self.g.connect(port, self.s["baud"])
        except Exception as e:
            wx.MessageBox(T("Nepodarilo sa pripojiť k %s:\n%s") % (port, e), "DPS Engraver", parent=self)
            return
        self.s["port"] = port
        settings.save(self.s, self.presets)
        self.btn_conn.icon = "power"
        self.btn_conn.SetLabel(T("Odpojiť"))
        self.btn_conn.SetColour(ui.SLATE)
        self.log(T("Pripojené k %s") % port)

    def _idle(self):
        if not self.g.connected:
            wx.MessageBox(T("Laser nie je pripojený."), "DPS Engraver", parent=self)
            return False
        if self.g.running:
            return False
        if self.g.state.startswith("Alarm"):
            wx.MessageBox(T("Laser je v alarme (po zapnutí alebo po STOP).\n\n"
                          "Stlač „Domov $H“ (nájde domovskú polohu),\n"
                          "alebo „Odomknúť $X“, ak vieš, že poloha sedí."),
                          "DPS Engraver", wx.ICON_WARNING, self)
            return False
        if self.g.state.startswith("Home"):
            wx.MessageBox(T("Laser práve hľadá domovskú polohu, počkaj."), "DPS Engraver", parent=self)
            return False
        return True

    def jog(self, dx, dy):
        if not self._idle():
            return
        self.beam_off()
        st = float(self.step.GetStringSelection())
        self.g.send_line("$J=G21G91X%.3fY%.3fF3000" % (dx * st, dy * st))

    def jog_z(self, d):
        if not self._idle():
            return
        st = min(1.0, float(self.step.GetStringSelection()))
        self.g.send_line("$J=G21G91Z%.3fF300" % (d * st))

    def mpos_z(self):
        """Strojová poloha Z (FluidNC hlási MPos, inak WPos + WCO)."""
        p = self.g.pos
        if len(p) < 3:
            return None
        if getattr(self.g, "pos_is_mpos", True):
            return p[2]
        return p[2] + self.g.wco[2] if self.g.wco and len(self.g.wco) > 2 else None

    def mpos_xy(self):
        """Strojová poloha X, Y (pre zapamätanie miesta, kde sa merala Z0)."""
        p = self.g.pos
        if len(p) < 2:
            return None
        if getattr(self.g, "pos_is_mpos", True):
            return [float(p[0]), float(p[1])]
        w = self.g.wco or (0.0, 0.0, 0.0)
        return [float(p[0]) + w[0], float(p[1]) + w[1]]

    def _z_ok(self):
        """CNC: bezpečná výška aj najväčšia hĺbka musia byť v zdvihu Z (MPos -zdvih…0)."""
        wz = self.g.wco[2] if self.g.wco and len(self.g.wco) > 2 else None
        if wz is None:
            self.log(T("Pracovná nula zatiaľ neznáma (GRBL ju pošle do 1 s) – skús znova."))
            return False
        es = self.s
        deep = max(es["cnc_depth"], es["cnc_drill_depth"] if es["cnc_drill_mark"] else 0,
                   es["cnc_edge_depth"] if (es["edge_mark"] or es["corner_marks"]) else 0,
                   es["pcb_thick"] / 2.0 if es.get("cnc_cut") else 0)
        top, bot = wz + es["cnc_safe_z"], wz - deep
        tz = float(es["travel_z"])
        if top <= 0.0 and bot >= -tz:
            return True
        wx.MessageBox(T("Z0 nesedí so zdvihom Z (stroj Z %.2f…%.2f, dovolené -%.1f…0).\n\n"
                      "Bezpečná výška nad meďou je mimo hornej polohy alebo hĺbka pod spodkom.\n"
                      "Nastav Z0 sondou na medi alebo zníž bezpečnú výšku.") % (bot, top, tz),
                      "DPS Engraver", wx.ICON_WARNING, self)
        return False

    def zero_axes(self, axes):
        """Ručné vynulovanie osí: aktuálna poloha = pracovná nula (G54)."""
        if not self._idle():
            return
        if not self.cnc:
            axes = axes.replace("Z", "")
        self.g.send_line("G10 L20 P1 " + " ".join("%s0" % a for a in axes))
        self.log(T("Nula nastavená: %s") % ", ".join(axes))
        # ručná nula X/Y = ľavý dolný roh DPS → posun dosky 0 (pri polotovare je nula roh kusu, posun ostáva)
        if not self.s.get("blank_on") and ("X" in axes or "Y" in axes):
            self.read_ctrls()
            if "X" in axes:
                self.s["offset_x"] = 0.0
            if "Y" in axes:
                self.s["offset_y"] = 0.0
            self.load_ctrls()
            self.recompute()
        if self.s.get("origin_current") and ("X" in axes or "Y" in axes):
            self.log(T("Pozor: pri „Roh dosky = poloha hlavy“ sa X/Y nula pred Rámom a Štartom nastaví znova na hlavu."))

    # ---------- autolevel ----------
    def autolevel(self):
        if not self.cnc or not self._idle():
            return
        if not self.job:
            self.recompute()
        if not self.job:
            return
        wco = self.g.wco
        if not wco or len(wco) < 3:
            self.log(T("Pracovná nula zatiaľ neznáma (GRBL ju pošle do 1 s) – skús znova."))
            return
        self.read_ctrls()
        s = self.s
        clear, depth, feed = float(s["al_clear"]), float(s["al_depth"]), float(s["al_feed"])
        tz = float(s["travel_z"])
        if wco[2] + clear > 0:
            clear = max(0.2, -wco[2] - 0.1)
        if wco[2] - depth < -tz:
            depth = max(0.2, tz + wco[2] - 0.1)
        pts, xs, ys = gcode.mesh_points(self.job.bounds, int(s["al_nx"]), int(s["al_ny"]), float(s["al_margin"]))
        if wx.MessageBox(T("Autolevel: %d bodov na ploche DPS %.1f × %.1f mm.\n\n"
                         "X/Y nula = ľavý dolný roh DPS, Z0 nastavené sondou, krokosvorka pripnutá na frézu?")
                         % (len(pts), self.job.bounds[2] - self.job.bounds[0], self.job.bounds[3] - self.job.bounds[1]),
                         "DPS Engraver", wx.YES_NO | wx.ICON_QUESTION, self) != wx.YES:
            return
        g = ["G21 G90", "M5", "G0 Z%.3f" % clear]
        for _i, _j, x, y in pts:
            g += ["G0 X%.3f Y%.3f" % (x, y), "G38.2 Z%.3f F%.0f" % (-depth, feed), "G0 Z%.3f" % clear]
        g += ["G0 X0 Y0"]
        self.g.probes = []
        self._al = (pts, xs, ys, tuple(wco))
        self.log(T("Autolevel: sondujem %d bodov…") % len(pts))
        self.g.stream(self._zero_prefix() + self._rot(g), on_done=lambda ok: wx.CallAfter(self._al_done, ok))

    def _al_done(self, ok):
        pts, xs, ys, wco = self._al
        pr = list(self.g.probes)
        if not ok or len(pr) != len(pts):
            self.log(T("Autolevel zlyhal (%d z %d bodov) – mapa sa neuložila. Pri alarme daj $X.") % (len(pr), len(pts)))
            return
        nx, ny = len(xs), len(ys)
        z = [0.0] * (nx * ny)
        at = {}
        for (i, j, _x, _y), p in zip(pts, pr):
            z[j * nx + i] = p[2]
            at[(i, j)] = p
        # mriežka zo skutočných strojových polôh sondy (platí aj po zarovnaní strany B)
        p00 = at[(0, 0)]
        mesh = {"nx": nx, "ny": ny, "x0": p00[0], "y0": p00[1],
                "dx": (at[(nx - 1, 0)][0] - p00[0]) / max(1, nx - 1) or 1.0,
                "dy": (at[(0, ny - 1)][1] - p00[1]) / max(1, ny - 1) or 1.0,
                "z": z, "time": time.strftime("%d.%m.%Y %H:%M"), "board": self.name}
        self.s["al_mesh"] = mesh
        settings.save(self.s, self.presets)
        self.log(T("Autolevel hotový: %d×%d bodov, rozdiel výšok %.3f mm (min %.3f, max %.3f). Mapa uložená.")
                 % (nx, ny, max(z) - min(z), min(z) - wco[2], max(z) - wco[2]))
        self.preview.Refresh()

    def mesh_preview(self):
        """Body meshu v pracovných súradniciach pre náhľad: [(x, y, dz)]."""
        m = self.s.get("al_mesh")
        wco = self.g.wco if self.g.connected else None
        if not self.cnc or not m or not wco or len(wco) < 3:
            return []
        out = []
        for j in range(m["ny"]):
            for i in range(m["nx"]):
                out.append((m["x0"] + i * m["dx"] - wco[0], m["y0"] + j * m["dy"] - wco[1],
                            m["z"][j * m["nx"] + i] - wco[2]))
        return out

    def _mesh_lines(self, lines):
        """Pri štarte: prepočet Z podľa meshu. Vráti nové riadky alebo None = zrušiť."""
        if not self.cnc or not self.s.get("al_use"):
            return lines
        m = self.s.get("al_mesh")
        if not m:
            if wx.MessageBox(T("Autolevel je zapnutý, ale mapa výšok neexistuje.\nFrézovať bez autolevelu?"),
                             "DPS Engraver", wx.YES_NO | wx.ICON_WARNING, self) != wx.YES:
                return None
            return lines
        wco = list(self.g.wco or (0.0, 0.0, 0.0))
        al = self._align()
        if al:                                # strana B: nula X/Y = posun zo zarovnania
            wco[0], wco[1] = al["t"]
        elif self.s["origin_current"]:        # pred štartom sa X/Y nula nastaví na hlavu
            wco[0], wco[1] = self.g.pos[0], self.g.pos[1]
        x0, y0, x1, y1 = self.job.bounds
        mx0, my0 = m["x0"] - wco[0], m["y0"] - wco[1]
        mx1, my1 = mx0 + m["dx"] * (m["nx"] - 1), my0 + m["dy"] * (m["ny"] - 1)
        tol = float(self.s["al_margin"]) + 1.5
        if x0 < mx0 - tol or y0 < my0 - tol or x1 > mx1 + tol or y1 > my1 + tol:
            if wx.MessageBox(T("Mapa výšok nepokrýva celú DPS (mapa X %.1f…%.1f Y %.1f…%.1f, DPS X %.1f…%.1f Y %.1f…%.1f).\n"
                             "Doska alebo nula sa posunula? Spusti Autolevel znova.\n\nFrézovať aj tak?")
                             % (mx0, mx1, my0, my1, x0, x1, y0, y1), "DPS Engraver",
                             wx.YES_NO | wx.ICON_WARNING, self) != wx.YES:
                return None
        ref = self.s.get("al_ref")
        if ref and len(ref) >= 2:
            # Z0 bola nameraná v bode ref (aj iným nástrojom) → výšky mapy sa berú voči povrchu v tom bode,
            # takže po výmene nástroja stačí Sonda Z, autolevel netreba opakovať
            wco[2] = gcode.mesh_z(m, ref[0], ref[1])
            rx, ry = ref[0] - wco[0], ref[1] - wco[1]
            if rx < mx0 - tol or ry < my0 - tol or rx > mx1 + tol or ry > my1 + tol:
                self.log(T("Autolevel: Z0 bola meraná mimo mapy výšok – presnosť môže byť horšia."))
        out = gcode.apply_mesh(lines, m, wco, float(self.s.get("al_seg", 1.0)))
        self.log(T("Autolevel: Z prepočítané podľa mapy z %s (%d riadkov).") % (m.get("time", "?"), len(out)))
        return out

    def set_z0(self):
        if not self._idle():
            return
        self.g.send_line("G10 L20 P1 Z0")
        self.s["al_ref"] = self.mpos_xy()      # Z0 = povrch v tomto mieste (pre autolevel po výmene nástroja)
        self.log(T("Z0 nastavené na aktuálnu výšku nástroja."))

    def probe_z(self):
        if not self._idle():
            return
        if wx.MessageBox(T("Sonda Z: krokosvorka pripnutá na frézu, nástroj nad meďou (max 15 mm)?\n"
                         "Nástroj bude pomaly klesať, kým sa nedotkne."), "DPS Engraver",
                         wx.YES_NO | wx.ICON_QUESTION, self) != wx.YES:
            return
        h = float(self.s.get("cnc_probe_h", 0.0))
        mz = self.mpos_z()
        if mz is None:
            self.log(T("Poloha Z zatiaľ neznáma – skús znova o sekundu."))
            return
        dist = mz + float(self.s["travel_z"]) - 0.2      # len po spodný softlimit (MPos -zdvih)
        if dist < 0.3:
            wx.MessageBox(T("Nástroj je takmer na spodku zdvihu Z – nie je kam sondovať.\n"
                          "Zdvihni Z alebo podlož dosku vyššie."), "DPS Engraver", wx.ICON_WARNING, self)
            return
        # 1. pomaly dole, kým sa nedotkne
        self.log(T("Sonda: 1. dotyk (F60)…"))
        self.g.stream(["M5", "G21 G91", "G38.2 Z-%.2f F60" % dist, "G90"],
                      on_done=lambda ok: wx.CallAfter(self._probe2, ok, mz, h))

    def _probe_fail(self):
        self.log(T("Sonda zlyhala (žiadny dotyk?) – daj $X."))

    def _probe2(self, ok, start, h):
        """2. kúsok hore (max 1 mm, nie nad pôvodnú výšku) a ešte raz pomalšie dole – presne."""
        if not ok:
            return self._probe_fail()

        def go():
            c = self.mpos_z()
            if c is None:
                return self._probe_fail()
            up = max(0.1, min(1.0, start - c))
            self.log(T("Sonda: 2. dotyk (F15)…"))
            self.g.stream(["G21 G91", "G0 Z%.3f" % up, "G38.2 Z-%.3f F15" % (up + 0.5), "G90",
                           "G10 L20 P1 Z%.3f" % h],
                          on_done=lambda ok2: wx.CallAfter(self._probe3, ok2))
        wx.CallLater(600, go)          # počkaj na čerstvú polohu zo stavu

    def _probe3(self, ok):
        """3. Z0 nastavené – vyjdi 5 mm hore (najviac po hornú polohu stroja)."""
        if not ok:
            return self._probe_fail()

        self.s["al_ref"] = self.mpos_xy()      # tu je Z0 = povrch medi; mapa výšok sa k nemu prepočíta

        def go():
            c = self.mpos_z()
            up = 5.0 if c is None else max(0.0, min(5.0, -c - 0.2))
            if up > 0:
                self.g.stream(["G21 G91", "G0 Z%.3f" % up, "G90"])
            self.log(T("Sonda: Z0 = povrch medi, nástroj %.1f mm nad ňou.") % up)
        wx.CallLater(600, go)

    def on_goto_zero(self):
        """Presun na pracovnú nulu G54 (NIE je to Home). Spínače sa pri tom nepoužívajú,
        preto sa najprv overí, či nula leží v dráhe stroja (MPos -dráha..0 po $H)."""
        if not self._idle():
            return
        wco = self.g.wco
        if wco is None:
            self.log(T("Pracovná nula zatiaľ neznáma (GRBL ju pošle do 1 s) – skús znova."))
            return
        lim = (self.s["travel_x"] + 1, self.s["travel_y"] + 1)   # dráha stroja ($130/$131)
        if not (-lim[0] <= wco[0] <= 0 and -lim[1] <= wco[1] <= 0):
            wx.MessageBox(T("Pracovná nula je mimo dráhy stroja (stroj X %.1f Y %.1f).\n"
                          "Presun zrušený – hlava by narazila.\n\n"
                          "Daj Home $H a nastav nulu znova (Roh dosky = poloha hlavy + Rám).") % wco[:2],
                          "DPS Engraver", wx.ICON_WARNING, self)
            return
        self.g.send_line("G90 G0 X0 Y0")

    def _frame_reset(self):
        self._frame_on = False
        self.btn_frame.icon, self.btn_corner.icon = "frame", "corner"
        self.btn_blank.icon, self.btn_pad.icon = "blank", "pad"
        self.btn_frame.SetLabel(T("Rám"))
        self.btn_corner.SetLabel(T("Rám rohu"))
        self.btn_blank.SetLabel(T("Rám kusu"))
        self.btn_pad.SetLabel(T("Rám plôšky"))
        self.btn_pad.Enable()
        self.btn_frame.Enable()
        self.btn_corner.Enable()
        self.btn_blank.Enable(bool(self.s.get("blank_on")))

    def on_frame(self, _, corner=False):
        self.beam_off()
        if getattr(self, "_frame_on", False):
            # druhé stlačenie: dokonči aktuálne kolo a skonči (bez resetu – poloha ostane)
            self._frame_reset()
            self.log(T("Rám: končím po tomto kole."))
            return
        if not self.job:
            self.recompute()
        if self._idle():
            self.recompute(use_head=True)
        if self.job and self._idle() and self._travel_ok():
            if corner == "pad":
                i = self.preview.sel_pad
                if i is None or i >= len(self.job.pads):
                    wx.MessageBox(T("Najprv vyber plôšku: Nástroj „◎ Vybrať plôšku“ a klikni na ňu v náhľade."),
                                  "DPS Engraver", parent=self)
                    return
                lap = gcode.frame_poly(self.job.pads[i], self.s)
                btn, other = self.btn_pad, self.btn_frame
            elif corner == "blank":
                if not self.job.blank:
                    return
                lap = gcode.frame_rect(self.job.blank, self.s)
                btn, other = self.btn_blank, self.btn_frame
            elif corner:
                lap = gcode.corner(self.job, self.s, self.corner.GetSelection())
                btn, other = self.btn_corner, self.btn_frame
            else:
                lap = gcode.frame(self.job, self.s)
                btn, other = self.btn_frame, self.btn_corner
            if self.cnc:                   # CNC: nástroj hore, vreteno stojí, jedno kolo
                lap = [l for l in lap if not l.startswith("M3")]
                self.g.stream(gcode.cnc_lift(self.s) + self._zero_prefix() + self._rot(lap))
                return
            if self.s.get("frame_loop") or corner:
                self._frame_on = True
                btn.icon = "stop"
                btn.SetLabel(T("■ Zastaviť rám"))
                for b in (self.btn_frame, self.btn_corner, self.btn_blank, self.btn_pad):
                    if b is not btn:
                        b.Disable()

                def done(ok):
                    wx.CallAfter(self._frame_next, lap, ok)
                self.g.stream(self._zero_prefix() + lap, on_done=done)
            else:
                self.g.stream(self._zero_prefix() + lap)

    def _frame_next(self, lap, ok):
        if not self or not getattr(self, "_frame_on", False):
            return
        if not ok or not self.g.connected or self.g.state.startswith("Alarm"):
            self._frame_reset()
            return

        def done(ok2):
            wx.CallAfter(self._frame_next, lap, ok2)
        self.g.stream(lap, on_done=done)

    def on_stop(self, _=None):
        self._beam = None
        self.btn_fire.icon = "bulb"
        self.btn_fire.SetLabel(T("💡 Zapnúť lúč"))
        self.status.set(self.g.state, *self.status_xy(), beam=None)
        self._frame_reset()
        self.g.stop()

    def _travel_ok(self):
        """Overí, že úloha (doska) leží v dráhe stroja – spínače nič nezastavia ($21=0).
        Po $H je strojová poloha -dráha..0; pracovná nula = hlava (G10 L20) alebo WCO."""
        if not self.job or not self.g.connected:
            return True
        if self._align():
            base = tuple(self._align()["t"])   # strana B zarovnaná podľa ref. dier
        elif self.s["origin_current"]:
            base = self.g.pos[:2]          # $10=1 → stav hlási MPos = nula po G10 L20
        else:
            if self.g.wco is None:
                self.log(T("Pracovná nula zatiaľ neznáma (GRBL ju pošle do 1 s) – skús znova."))
                return False
            base = self.g.wco[:2]
        x0, y0, x1, y1 = self.job.bounds
        if self.job.blank:                      # aj rám kusu musí byť v dráhe
            x0, y0 = min(x0, 0.0), min(y0, 0.0)
            x1, y1 = max(x1, self.job.blank[2]), max(y1, self.job.blank[3])
        if self.s.get("corner_marks"):          # značky L sú mimo dosky
            m = self.s["mark_gap"]
            x0, y0, x1, y1 = x0 - m, y0 - m, x1 + m, y1 + m
        lx, ly = self.s["travel_x"] + 1, self.s["travel_y"] + 1   # GRBL $130/$131
        mx0, my0, mx1, my1 = base[0] + x0, base[1] + y0, base[0] + x1, base[1] + y1
        if mx0 >= -lx and my0 >= -ly and mx1 <= 0.5 and my1 <= 0.5:
            return True
        if self.cnc and mx0 >= -0.5 and my0 >= -0.5 and mx1 <= lx and my1 <= ly:
            return True                 # FluidNC: po homingu môže byť MPos 0..dráha
        wx.MessageBox(T("Doska by bola mimo dráhy stroja (stroj X %.1f…%.1f  Y %.1f…%.1f, dráha cca -%d…0).\n"
                      "Zrušené – hlava by narazila.\n\n"
                      "Daj Home $H, najeď na roh dosky a zaškrtni „Roh dosky = poloha hlavy“.")
                      % (mx0, mx1, my0, my1, max(lx, ly)), "DPS Engraver", wx.ICON_WARNING, self)
        return False

    def _zero_prefix(self):
        """Pri režime 'aktuálna poloha hlavy' nastaví pracovnú nulu G54 na hlavu.
        Strana B zarovnaná podľa ref. dier: nula X/Y = vypočítaný posun (G10 L2), nie hlava."""
        al = self._align()
        if al:
            return ["G10 L2 P1 X%.4f Y%.4f" % tuple(al["t"])]
        return ["G10 L20 P1 X0 Y0"] if self.s["origin_current"] else []

    def _align(self):
        """Zarovnanie strany B, ak je aktívne (CNC, ref. diery, B.Cu, oba body zmerané)."""
        al = self.s.get("reg_align")
        if self.cnc and self.s.get("reg_on") and self.s["layer"] == "B.Cu" and al and "ang" in al:
            return al
        return None

    def _rot(self, lines):
        al = self._align()
        return gcode.rotate_xy(lines, al["ang"]) if al else lines

    # ---------- obojstranná DPS ----------
    def reg_drill(self):
        if not self.cnc or not self._idle():
            return
        self.recompute()
        reg = self.s.get("reg_data")
        if self.s["layer"] != "F.Cu" or not reg:
            wx.MessageBox(T("Referenčné diery sa vŕtajú na strane F.Cu (prvá strana)."), "DPS Engraver", parent=self)
            return
        depth = float(self.s["reg_depth"])
        wz = self.g.wco[2] if self.g.wco and len(self.g.wco) > 2 else None
        if wz is not None and wz - depth < -float(self.s["travel_z"]):
            wx.MessageBox(T("Hĺbka %.1f mm sa nezmestí do zdvihu Z – Z0 je príliš nízko.") % depth,
                          "DPS Engraver", wx.ICON_WARNING, self)
            return
        if wx.MessageBox(T("Vŕtať 2 referenčné diery hĺbky %.1f mm?\n\nVrták upnutý, Z0 sondou na medi, "
                         "pod kusom obetná podložka.") % depth, "DPS Engraver",
                         wx.YES_NO | wx.ICON_QUESTION, self) != wx.YES:
            return
        self.s["reg_align"] = None             # nové diery = staré zarovnanie strany B neplatí
        self.g.stream(self._zero_prefix() + gcode.reg_drill(reg, self.eff(), depth),
                      on_done=lambda ok: wx.CallAfter(self.log, T("Referenčné diery hotové.") if ok else T("Prerušené.")))

    def reg_point(self, n):
        if not self.cnc or not self._idle():
            return
        if self.s["layer"] != "B.Cu" or not self.s.get("reg_data"):
            wx.MessageBox(T("Body sa merajú na strane B.Cu po otočení kusu (strana F musí mať ref. diery)."),
                          "DPS Engraver", parent=self)
            return
        p = tuple(self.status.mpos or self.g.pos)[:2]
        al = dict(self.s.get("reg_align") or {})
        al.pop("ang", None)
        al["m%d" % n] = list(p)
        self.log(T("Bod %d: stroj X %.3f Y %.3f") % (n, p[0], p[1]))
        if "m1" in al and "m2" in al:
            if not self.job:
                self.recompute()
            e1, e2 = gcode.reg_expected(self.s["reg_data"], self.job.bounds)
            ang, t_, err = gcode.reg_solve(e1, e2, al["m1"], al["m2"])
            al.update(ang=ang, t=list(t_), err=err)
            self.log(T("Zarovnané: natočenie %.3f°, rozdiel vzdialenosti dier %.3f mm.") % (math.degrees(ang), err))
            if abs(err) > 0.3:
                wx.MessageBox(T("Vzdialenosť bodov sa líši o %.2f mm – nesprávna diera alebo nepresné najetie?\n"
                              "Zmeraj body znova.") % err, "DPS Engraver", wx.ICON_WARNING, self)
        self.s["reg_align"] = al
        settings.save(self.s, self.presets)

    def on_start(self, _):
        self.beam_off()
        if getattr(self, "_frame_on", False):
            wx.MessageBox(T("Najprv zastav rám (tlačidlo „■ Zastaviť rám“)."), "DPS Engraver", parent=self)
            return
        self.recompute(use_head=self.g.connected)
        if not self.lines or not self._idle() or not self._travel_ok():
            return
        if self.cnc and not self._z_ok():
            return
        q = T("Spustiť frézovanie?\n\nFréza upnutá, doska upnutá, nula X/Y nastavená, Z0 na medi (sonda alebo Z0 = tu).") \
            if self.cnc else T("Spustiť pálenie?\n\nOkuliare nasadené, doska upnutá, nula nastavená.")
        if wx.MessageBox(q, "DPS Engraver", wx.YES_NO | wx.ICON_WARNING, self) != wx.YES:
            return
        run = self._mesh_lines(self._rot(self.lines))
        if run is None:
            return
        self.log(T("Štart – %d riadkov") % len(run))
        self.preview.done_path = []
        self.preview.done_w = float(self.s["cnc_tool_w"])
        self._was_cut = False
        self._job_run = True

        def done(ok):
            self._job_run = False
            wx.CallAfter(self.log, "Hotovo." if ok else T("Prerušené."))
        self.g.stream(self._zero_prefix() + run, on_done=done)

    def on_repair(self):
        """Prefrézuje / prepáli len dráhy okolo vybranej plôšky."""
        self.beam_off()
        if getattr(self, "_frame_on", False):
            wx.MessageBox(T("Najprv zastav rám (tlačidlo „■ Zastaviť rám“)."), "DPS Engraver", parent=self)
            return
        self.recompute(use_head=self.g.connected)
        i = self.preview.sel_pad
        if self.job is None or i is None or i >= len(self.job.pads):
            wx.MessageBox(T("Najprv vyber plôšku: Nástroj „◎ Vybrať plôšku“ a klikni na ňu v náhľade."),
                          "DPS Engraver", parent=self)
            return
        if not self._idle() or not self._travel_ok():
            return
        if self.cnc and not self._z_ok():
            return
        es = self.eff()
        if self.cnc:
            dist = float(es["cnc_tool_w"]) * (max(1, int(es["cnc_lines"])) + 0.6)
        else:
            dist = float(es["compensation"]) + (int(es["iso_lines"]) + 1.5) * float(es["iso_step"])
        rj = geometry.repair_job(self.job, i, dist)
        if not rj.outlines:
            wx.MessageBox(T("Okolo tejto plôšky nie sú žiadne dráhy."), "DPS Engraver", parent=self)
            return
        lines = gcode.generate_cnc(rj, es, self.name + " – oprava") if self.cnc else gcode.generate(rj, es, self.name + " – oprava")
        L = sum(float(np.sum(np.hypot(*np.diff(r, axis=0).T))) for r in rj.outlines)
        q = (T("Opraviť plôšku?\n\n%d dráh, spolu %.0f mm, hĺbka %s mm.\nNula, Z0, zarovnanie strany B a autolevel ostávajú ako pri Štarte.")
             % (len(rj.outlines), L, es["cnc_depth"])) if self.cnc else \
            (T("Prepáliť plôšku?\n\n%d dráh, spolu %.0f mm. Okuliare nasadené?") % (len(rj.outlines), L))
        if wx.MessageBox(q, "DPS Engraver", wx.YES_NO | wx.ICON_WARNING, self) != wx.YES:
            return
        run = self._mesh_lines(self._rot(lines))
        if run is None:
            return
        self.log(T("Oprava plôšky – %d dráh, %.0f mm") % (len(rj.outlines), L))
        self._job_run = True

        def done(ok):
            self._job_run = False
            wx.CallAfter(self.log, T("Oprava hotová.") if ok else T("Prerušené."))
        self.g.stream(self._zero_prefix() + run, on_done=done)

    def on_pause(self, _):
        if self.g.paused:
            self.g.resume()
            self.btn_pause.icon = "pause"
            self.btn_pause.SetLabel(T("❚❚ Pauza"))
        else:
            self.g.pause()
            self.btn_pause.icon = "play"
            self.btn_pause.SetLabel(T("Pokračovať"))

    # ---------- ručný lúč (ostrenie) ----------
    def status_xy(self):
        return (self.g.pos[0], self.g.pos[1]) if self.g.connected else (None, None)

    def _fire_s(self):
        try:
            pw = float(self.fire_pw.GetValue())
        except (TypeError, ValueError):
            pw = 1.0
        pw = max(0.1, min(100.0, pw))
        return pw, max(1, int(round(pw / 100.0 * self.s["s_max"])))

    def on_fire(self, _=None):
        if getattr(self, "_beam", None) is not None:
            self.beam_off()
            return
        if not self.g.connected:
            self.log(T("Nie je pripojené."))
            return
        if self.g.running or getattr(self, "_frame_on", False):
            self.log(T("Lúč sa nedá zapnúť počas pálenia alebo rámu."))
            return
        if self.g.state.startswith("Alarm"):
            self.log(T("Laser je v alarme – najprv Home alebo $X."))
            return
        pw, sv = self._fire_s()
        if pw > 10 and wx.MessageBox(T("Zapnúť lúč na %.0f %%? Pri takom výkone laser na mieste páli.\n"
                                     "Ochranné okuliare!") % pw, "DPS Engraver",
                                     wx.YES_NO | wx.ICON_WARNING, self) != wx.YES:
            return
        # GRBL laserový režim ($32=1): lúč svieti len v režime G1 – G1 bez pohybu + M3 (konštantný výkon)
        self.g.send_line("G1 F1000")
        self.g.send_line("M3 S%d" % sv)
        self._beam = pw
        self.s["fire_power"] = pw
        self.btn_fire.icon = "stop"
        self.btn_fire.SetLabel(T("■ Vypnúť lúč"))
        self.btn_fire.SetColour(ui.RED)
        self.status.set(self.g.state, *self.status_xy(), beam=pw)
        self.log(T("Lúč ZAPNUTÝ – %.1f %% (S%d). Vypne sa pri posuve, ráme, štarte, STOP.") % (pw, sv))

    def on_fire_power(self, e=None):
        if e is not None:
            e.Skip()
        if getattr(self, "_beam", None) is None or not self.g.connected:
            return
        pw, sv = self._fire_s()
        if pw > 10:
            return                      # zvýšenie nad 10 % len cez nové zapnutie (s potvrdením)
        self.g.send_line("S%d" % sv)
        self._beam = pw
        self.s["fire_power"] = pw
        self.status.set(self.g.state, *self.status_xy(), beam=pw)

    def beam_off(self):
        if getattr(self, "_beam", None) is None:
            return
        self._beam = None
        if self.g.connected:
            self.g.send_line("M5 S0")
            self.g.send_line("G0")
        self.btn_fire.icon = "bulb"
        self.btn_fire.SetLabel(T("💡 Zapnúť lúč"))
        self.btn_fire.SetColour(ui.PURPLE)
        self.status.set(self.g.state, *self.status_xy(), beam=None)
        self.log(T("Lúč vypnutý."))

    def send_cmd(self, t):
        t = t.strip()
        if not t:
            return
        if not self.g.connected:
            self.log(T("Nie je pripojené."))
            return
        if self.g.running:
            self.log(T("Počas pálenia sa príkazy neposielajú."))
            return
        if t == "?":
            self.log(T("Stav: %s  spínače: %s") % (self.g.state, self.g.pins or T("žiadny")))
            return
        self.g.send_line(t)

    def on_cmd(self, _=None):
        self.send_cmd(self.cmd.GetValue())
        self.cmd.SetValue("")

    def on_status(self):
        x, y = self.g.pos[0], self.g.pos[1]
        pins = getattr(self.g, "pins", "")
        p = tuple(self.g.pos) + (0.0,) * (3 - len(self.g.pos))
        wco = tuple(self.g.wco or (0.0, 0.0, 0.0)) + (0.0,) * 3
        if getattr(self.g, "pos_is_mpos", True):
            self.status.mpos, self.status.wpos = p, tuple(p[i] - wco[i] for i in range(3))
        else:
            self.status.wpos, self.status.mpos = p, tuple(p[i] + wco[i] for i in range(3))
        self.status.cnc = self.cnc
        self.status.set(self.g.state, x, y, pins)
        self.preview.pos = tuple(self.status.wpos[:2])   # náhľad je v pracovných súradniciach (nula = G54)
        al = self._align()
        if al:
            c_, s_ = math.cos(-al["ang"]), math.sin(-al["ang"])
            px, py = self.preview.pos
            self.preview.pos = (c_ * px - s_ * py, s_ * px + c_ * py)
        # CNC: čo už je vyfrézované – poloha nástroja počas úlohy, keď je pod polovicou bezpečnej výšky
        if self.cnc and getattr(self, "_job_run", False) and self.g.state.startswith(("Run", "Hold")):
            wz = self.status.wpos[2]
            cutting = wz < float(self.s["cnc_safe_z"]) * 0.5
            dp = self.preview.done_path
            pt = tuple(self.status.wpos[:2])
            if cutting:
                if not getattr(self, "_was_cut", False) or not dp:
                    dp.append([pt])
                elif dp[-1][-1] != pt:
                    dp[-1].append(pt)
            self._was_cut = cutting
        self.preview.Refresh()

    def on_restart(self, _=None):
        if self.g.running:
            wx.MessageBox(T("Pálenie beží – reštart až po dokončení."), "DPS Engraver", parent=self)
            return
        self.beam_off()
        self.read_ctrls()
        self.s["lang"] = i18n.LANG          # reštart vždy zachová jazyk, v ktorom je okno
        settings.save(self.s, self.presets)
        pos = (self.GetPosition(), self.GetSize(), self.IsMaximized())
        self.timer.Stop()
        self.preview.stop_spacemouse()
        self.pend.close()
        self.g.disconnect()
        ws = self._close_wizard()
        self.Destroy()
        from . import plugin
        import importlib
        importlib.reload(plugin)
        wx.CallAfter(plugin.open_dialog, pos, ws)

    def _close_wizard(self):
        """Zavrie okno sprievodcu (inak by po reštarte ostalo visieť odpojené). Vráti jeho krok alebo -1."""
        w = getattr(self, "_wiz", None)
        ws = -1
        try:
            if w:
                if w.IsShown():
                    ws = int(w.i)
                w.Destroy()
        except RuntimeError:
            pass
        self._wiz = None
        return ws

    def on_timer(self, _):
        self._tick = getattr(self, "_tick", 0) + 1
        if self._tick % 20 == 0 and self.preview.sm is None:
            try:
                self.preview.retry_spacemouse(lambda t: wx.CallAfter(self.log, t))
            except Exception:
                pass
        if self._tick % 7 == 0 and not self.btn_restart.IsShown():
            try:
                if code_mtime() > self.code_ver + 1:
                    self.btn_restart.Show()
                    self.Layout()
                    self.log(T("Zistená nová verzia doplnku – stlač žlté tlačidlo Reštart."))
            except OSError:
                pass
        try:
            self.pend.tick()
        except Exception as e:
            msg = "Ovládač: chyba pri odosielaní stavu – %s" % e
            if msg != getattr(self, "_pend_err", None):     # každú chybu zapíš len raz
                self._pend_err = msg
                self.log(msg)
        done, total = self.g.progress
        self.gauge.SetValue(int(1000 * done / total) if total and self.g.running else 0)
        if not self.g.connected and self.btn_conn.GetLabel() != T("Pripojiť"):
            self.btn_conn.icon = "plug"
            self.btn_conn.SetLabel(T("Pripojiť"))
            self.btn_conn.SetColour(ui.BLUE)
            self.status.set(T("Odpojené"), None, None, "", beam=None)
            self._beam = None

    def on_close(self, evt):
        if self.g.running:
            if wx.MessageBox(T("Pálenie ešte beží. Zastaviť laser a zavrieť?"), "DPS Engraver",
                             wx.YES_NO | wx.ICON_WARNING, self) != wx.YES:
                evt.Veto()
                return
            self.g.stop()
        self.beam_off()
        self.timer.Stop()
        self.preview.stop_spacemouse()
        self.pend.close()
        self.g.disconnect()
        self._close_wizard()
        try:
            self.read_ctrls()
            settings.save(self.s, self.presets)
        except Exception:
            pass
        self.Destroy()

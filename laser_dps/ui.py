# DPS Engraver – doplnok do KiCadu (laser / CNC gravírovanie DPS)
# Copyright (C) 2026 Vladimír Zibura <vladimir.zibura@gmail.com>
# SPDX-License-Identifier: GPL-3.0-or-later
#
# Tento program je slobodný softvér: môžete ho šíriť a/alebo upravovať podľa
# GNU General Public License verzie 3 alebo (podľa vašej voľby) neskoršej,
# ako ju vydala Free Software Foundation. Program je šírený BEZ AKEJKOĽVEK
# ZÁRUKY. Podrobnosti v súbore LICENSE.
"""Moderný vzhľad: ploché farebné tlačidlá a veľký panel stavu lasera (kreslené ručne –
natívne prvky na Windows farby často ignorujú)."""
import wx
from .i18n import T

# farby
BG = wx.Colour(243, 244, 246)        # svetlé pozadie okna
CARD = wx.Colour(255, 255, 255)
DARK = wx.Colour(24, 26, 32)         # náhľad / panel stavu
DARK2 = wx.Colour(36, 39, 48)
TEXT = wx.Colour(30, 32, 38)
MUTED = wx.Colour(120, 126, 138)

GREEN = wx.Colour(34, 160, 90)
ORANGE = wx.Colour(235, 130, 30)
RED = wx.Colour(210, 45, 45)
BLUE = wx.Colour(40, 110, 220)
SLATE = wx.Colour(88, 96, 112)
YELLOW = wx.Colour(245, 190, 20)
PURPLE = wx.Colour(140, 80, 200)
PINK = wx.Colour(220, 60, 110)


def _mix(c, k):
    """Zosvetli (k>0) / stmav (k<0) farbu."""
    if k >= 0:
        return wx.Colour(int(c.Red() + (255 - c.Red()) * k), int(c.Green() + (255 - c.Green()) * k),
                         int(c.Blue() + (255 - c.Blue()) * k))
    k = -k
    return wx.Colour(int(c.Red() * (1 - k)), int(c.Green() * (1 - k)), int(c.Blue() * (1 - k)))


def _font(gc, font, colour):
    """Text sa kreslí cez obyčajný DC (gc.dc) – GDI+ v KiCade na Windows text nekreslil."""
    gc.Flush()
    gc.dc.SetFont(font)
    gc.dc.SetTextForeground(colour)


def _text(gc, t, x, y):
    gc.dc.DrawText(t, int(round(x)), int(round(y)))


def _extent(gc, t):
    return gc.dc.GetTextExtent(t)


import math as _m

# znaky, ktoré sa z popisu odstránia, keď má tlačidlo ikonu
_GLYPHS = "▶◀▲▼❚■⌂💡↶↷⟳↻✋⌫✎▦◎╱▭◯⬭↙↘↗↖ "


def draw_icon(gc, name, x, y, s, col):
    """Jednoduché vektorové ikony (16×16, prepočítané na s) – biele čiary v jednom štýle."""
    k = s / 16.0
    col = wx.Colour(col.Red(), col.Green(), col.Blue())
    P = lambda a, b: (x + a * k, y + b * k)
    try:      # desatinná hrúbka čiary – len cez GraphicsPenInfo (wx.Pen berie iba celé číslo)
        gc.SetPen(gc.CreatePen(wx.GraphicsPenInfo(col).Width(max(1.4, 1.7 * k))
                               .Cap(wx.CAP_ROUND).Join(wx.JOIN_ROUND)))
    except Exception:
        pen = wx.Pen(col, 2)
        pen.SetCap(wx.CAP_ROUND)
        pen.SetJoin(wx.JOIN_ROUND)
        gc.SetPen(pen)
    gc.SetBrush(wx.TRANSPARENT_BRUSH)
    fill = wx.Brush(col)

    def lines(*pts, close=False, filled=False):
        path = gc.CreatePath()
        path.MoveToPoint(*P(*pts[0]))
        for q in pts[1:]:
            path.AddLineToPoint(*P(*q))
        if close:
            path.CloseSubpath()
        if filled:
            gc.SetBrush(fill)
            gc.FillPath(path)
            gc.SetBrush(wx.TRANSPARENT_BRUSH)
        else:
            gc.StrokePath(path)

    def arc(cx, cy, r, a0, a1, cw=False):
        # oblúk ako lomená čiara (AddArc v GDI+ kreslil zle); uhly v smere hodín (y dole)
        if a1 < a0:
            a1 += 360
        n = max(6, int((a1 - a0) / 12))
        lines(*[(cx + r * _m.cos(_m.radians(a0 + (a1 - a0) * i / n)),
                 cy + r * _m.sin(_m.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)])

    def circ(cx, cy, r, filled=False):
        if filled:
            gc.SetBrush(fill)
        gc.DrawEllipse(*P(cx - r, cy - r), 2 * r * k, 2 * r * k)
        gc.SetBrush(wx.TRANSPARENT_BRUSH)

    def rect(a, b, w, h, filled=False, rr=1.5):
        if filled:
            gc.SetBrush(fill)
        gc.DrawRoundedRectangle(*P(a, b), w * k, h * k, rr * k)
        gc.SetBrush(wx.TRANSPARENT_BRUSH)

    if name == "home":
        lines((1.5, 8), (8, 2), (14.5, 8))
        lines((3.5, 6.5), (3.5, 14), (12.5, 14), (12.5, 6.5))
        lines((6.5, 14), (6.5, 10), (9.5, 10), (9.5, 14))
    elif name == "play":
        lines((4, 2), (13.5, 8), (4, 14), close=True, filled=True)
    elif name == "pause":
        rect(3, 2.5, 3.5, 11, True, 1)
        rect(9.5, 2.5, 3.5, 11, True, 1)
    elif name == "stop":
        rect(3, 3, 10, 10, True, 2)
    elif name == "frame":
        for (a, b, da, db) in ((2, 2, 1, 1), (14, 2, -1, 1), (14, 14, -1, -1), (2, 14, 1, -1)):
            lines((a, b + 4 * db), (a, b), (a + 4 * da, b))
        circ(8, 8, 1.2, True)
    elif name == "heart":
        lines((8, 14), (2.2, 8.2), (1.8, 5), (3.5, 2.6), (6, 2.4), (8, 4.6), (10, 2.4), (12.5, 2.6), (14.2, 5),
              (13.8, 8.2), close=True, filled=True)
    elif name == "corner":
        lines((3, 2), (3, 13), (14, 13))
        lines((6, 10), (6, 6), (10, 6))
    elif name == "blank":
        rect(1.5, 3.5, 13, 9, rr=1)
        lines((1.5, 12.5), (1.5, 15), (4, 15))
    elif name == "pad":
        circ(8, 8, 6)
        circ(8, 8, 2.2, True)
        lines((8, 0.5), (8, 3))
        lines((8, 13), (8, 15.5))
    elif name == "bulb":
        arc(8, 6.5, 4.8, 140, 40)
        lines((4.3, 9.6), (6, 11.5), (10, 11.5), (11.7, 9.6))
        lines((6.2, 14), (9.8, 14))
    elif name in ("refresh", "calc"):
        arc(8, 8, 5.5, -60, 230)
        lines((13.2, 2.6), (11, 4.2), (13.6, 6.2))
    elif name == "plug":
        lines((6, 1.5), (6, 5))
        lines((10, 1.5), (10, 5))
        rect(3.5, 5, 9, 5.5, rr=2)
        lines((8, 10.5), (8, 14.5))
    elif name == "unlock":
        rect(3, 7.5, 10, 7, rr=1.5)
        arc(8, 6, 3.5, 180, 360, False)
        lines((4.5, 6), (4.5, 7.5))
        circ(8, 11, 1, True)
    elif name == "save":
        lines((2.5, 2.5), (11.5, 2.5), (13.5, 4.5), (13.5, 13.5), (2.5, 13.5), close=True)
        rect(5, 2.5, 5, 3.5, rr=0.5)
        rect(4.5, 9, 7, 4.5, rr=0.5)
    elif name == "undo":
        arc(9, 9.5, 4.5, 180, 360)
        arc(9, 9.5, 4.5, 0, 90)
        lines((2.2, 7), (4.5, 9.5), (7, 7))
    elif name == "redo":
        arc(7, 9.5, 4.5, 180, 360)
        arc(7, 9.5, 4.5, 90, 180)
        lines((9, 7), (11.5, 9.5), (13.8, 7))
    elif name == "trash":
        lines((2.5, 4), (13.5, 4))
        lines((6, 4), (6.5, 2), (9.5, 2), (10, 4))
        lines((3.8, 4), (4.8, 14), (11.2, 14), (12.2, 4))
        lines((8, 6.5), (8, 11.5))
    elif name == "send":
        lines((1.5, 7.5), (14.5, 2), (10, 14.5), (7.5, 9), close=True)
        lines((7.5, 9), (14.5, 2))
    elif name == "gear":
        circ(8, 8, 2.3)
        circ(8, 8, 5)
        for i in range(8):
            a = _m.radians(i * 45)
            lines((8 + 5 * _m.cos(a), 8 + 5 * _m.sin(a)), (8 + 7 * _m.cos(a), 8 + 7 * _m.sin(a)))
    elif name == "folder":
        lines((1.5, 4), (6, 4), (7.5, 5.5), (14.5, 5.5), (14.5, 13.5), (1.5, 13.5), close=True)
    elif name == "up":
        lines((8, 3), (14, 12), (2, 12), close=True, filled=True)
    elif name == "down":
        lines((8, 13), (14, 4), (2, 4), close=True, filled=True)
    elif name == "left":
        lines((3, 8), (12, 2), (12, 14), close=True, filled=True)
    elif name == "right":
        lines((13, 8), (4, 2), (4, 14), close=True, filled=True)
    elif name == "power":
        arc(8, 8.5, 5.5, -50, 230)
        lines((8, 1.5), (8, 7.5))


class FlatButton(wx.Control):
    """Ploché zaoblené tlačidlo s farbou; posiela štandardný wx.EVT_BUTTON."""

    def __init__(self, parent, label="", colour=SLATE, size=wx.DefaultSize, fg=None, bold=False, pt=0, icon=None):
        super().__init__(parent, size=size, style=wx.BORDER_NONE)
        self.SetBackgroundStyle(wx.BG_STYLE_PAINT)
        self.colour = colour
        self.fg = fg if fg is not None else wx.Colour(255, 255, 255)   # wx.WHITE GDI+ v KiCade nekreslí
        self._fixed = size
        self.icon = icon
        self._hover = False
        self._down = False
        f = self.GetFont()
        if bold:
            f.SetWeight(wx.FONTWEIGHT_BOLD)
        if pt:
            f.SetPointSize(pt)
        self.SetFont(f)
        super().SetLabel(self._clean(label))
        self._fit(size)
        self.Bind(wx.EVT_PAINT, self._paint)
        self.Bind(wx.EVT_ENTER_WINDOW, lambda e: self._set(hover=True))
        self.Bind(wx.EVT_LEAVE_WINDOW, lambda e: self._set(hover=False, down=False))
        self.Bind(wx.EVT_LEFT_DOWN, self._on_down)
        self.Bind(wx.EVT_LEFT_DCLICK, self._on_down)
        self.Bind(wx.EVT_LEFT_UP, self._on_up)
        self.Bind(wx.EVT_ERASE_BACKGROUND, lambda e: None)

    def _clean(self, label):
        """S ikonou sa z popisu odstráni úvodný znak (▶, ⌂, 💡 …)."""
        if self.icon:
            while label and label[0] in _GLYPHS:
                label = label[1:]
        return label

    def _fit(self, size=wx.DefaultSize):
        dc = wx.ClientDC(self)
        dc.SetFont(self.GetFont())
        lab = self.GetLabel()
        tw, th = dc.GetTextExtent(lab or "M")
        if self.icon:
            tw = (tw + 22) if lab else 16
        size = size if (size[0] > 0 or size[1] > 0) else getattr(self, "_fixed", size)
        w = size[0] if size[0] > 0 else tw + 24
        h = size[1] if size[1] > 0 else max(32, th + 16)
        self.SetMinSize((w, h))
        self.SetSize((w, h))

    def SetLabel(self, label):
        label = self._clean(label)
        if label != self.GetLabel():
            super().SetLabel(label)
            self._fit()
            if self.GetContainingSizer():
                self.GetParent().Layout()
        self.Refresh()                  # aj keď sa zmenila len ikona

    def SetColour(self, c):
        self.colour = c
        self.Refresh()

    def Enable(self, enable=True):
        r = super().Enable(enable)
        self.Refresh()
        return r

    def Disable(self):
        return self.Enable(False)

    def _set(self, hover=None, down=None):
        if hover is not None:
            self._hover = hover
        if down is not None:
            self._down = down
        self.Refresh()

    def _on_down(self, e):
        if self.IsEnabled():
            self._set(down=True)
            if not self.HasCapture():
                self.CaptureMouse()

    def _on_up(self, e):
        if self.HasCapture():
            self.ReleaseMouse()
        was = self._down
        self._set(down=False)
        if was and self.IsEnabled() and wx.Rect(self.GetClientSize()).Contains(e.GetPosition()):
            ev = wx.CommandEvent(wx.wxEVT_BUTTON, self.GetId())
            ev.SetEventObject(self)
            wx.PostEvent(self, ev)

    def _paint(self, _):
        dc = wx.AutoBufferedPaintDC(self)
        w, h = self.GetClientSize()
        bg = self.GetParent().GetBackgroundColour()
        dc.SetBackground(wx.Brush(bg))
        dc.Clear()
        gc = wx.GraphicsContext.Create(dc)
        gc.dc = dc
        dc.SetBackgroundMode(wx.TRANSPARENT)
        c = self.colour
        if not self.IsEnabled():
            c = wx.Colour(190, 194, 202)
        elif self._down:
            c = _mix(c, -0.18)
        elif self._hover:
            c = _mix(c, 0.15)
        gc.SetBrush(wx.Brush(c))
        gc.SetPen(wx.TRANSPARENT_PEN)
        gc.DrawRoundedRectangle(0.5, 0.5, w - 1, h - 1, 6)
        _font(gc, self.GetFont(), self.fg if self.IsEnabled() else wx.Colour(245, 245, 245))
        t = self.GetLabel()
        tw, th = _extent(gc, t) if t else (0, 0)
        fg = self.fg if self.IsEnabled() else wx.Colour(245, 245, 245)
        if self.icon:
            isz = 16 if h >= 30 else 14
            total = isz + (6 + tw if t else 0)
            x0 = (w - total) / 2
            try:
                draw_icon(gc, self.icon, x0, (h - isz) / 2, isz, fg)
            except Exception:
                pass
            gc.Flush()
            if t:
                _text(gc, t, x0 + isz + 6, (h - th) / 2)
        else:
            _text(gc, t, (w - tw) / 2, (h - th) / 2)


class StatusPanel(wx.Panel):
    """Veľký ukazovateľ stavu: stav GRBL (farebne), poloha X/Y, koncové spínače, lúč."""

    COLORS = {"Idle": GREEN, "Run": BLUE, "Hold": YELLOW, "Jog": wx.Colour(0, 170, 190),
              "Home": PURPLE, "Alarm": RED, "Door": RED, "Check": SLATE, "Sleep": SLATE}

    def __init__(self, parent):
        super().__init__(parent, size=(-1, 92))
        self.SetBackgroundStyle(wx.BG_STYLE_PAINT)
        self.SetMinSize((-1, 92))
        self.state = T("Odpojené")
        self.x = self.y = None
        self.wpos = None          # (x, y, z) pracovné súradnice (veľké čísla)
        self.mpos = None          # (x, y, z) strojové súradnice (malé pod nimi)
        self.cnc = False          # CNC: zobraz aj Z a sondu, bez lúča
        self.pins = ""
        self.beam = None          # None = vypnutý, inak výkon %
        self.Bind(wx.EVT_PAINT, self._paint)
        self.Bind(wx.EVT_SIZE, lambda e: self.Refresh())

    def set(self, state=None, x=None, y=None, pins=None, beam="keep"):
        if state is not None:
            self.state = state
        self.x, self.y = x, y
        if x is None:
            self.wpos = self.mpos = None
        if pins is not None:
            self.pins = pins
        if beam != "keep":
            self.beam = beam
        self.Refresh()

    def _paint(self, _):
        dc = wx.AutoBufferedPaintDC(self)
        dc.SetBackground(wx.Brush(self.GetParent().GetBackgroundColour()))
        dc.Clear()
        gc = wx.GraphicsContext.Create(dc)
        gc.dc = dc
        dc.SetBackgroundMode(wx.TRANSPARENT)
        w, h = self.GetClientSize()
        gc.SetPen(wx.TRANSPARENT_PEN)
        gc.SetBrush(wx.Brush(DARK2))
        gc.DrawRoundedRectangle(0, 0, w, h, 8)

        st = self.state.split(":")[0]
        col = self.COLORS.get(st, MUTED)
        # farebný štítok stavu
        big = wx.Font(15, wx.FONTFAMILY_SWISS, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_BOLD)
        _font(gc, big, wx.WHITE)
        label = {"Idle": T("PRIPRAVENÝ"), "Run": (T("FRÉZUJE") if self.cnc else T("PÁLI")), "Hold": T("PAUZA"),
                 "Jog": T("POSUV"), "Home": "HOME", "Alarm": T("ALARM"), "Door": T("DVERE"),
                 "Sleep": T("SPÁNOK")}.get(st, self.state.upper())
        tw, th = _extent(gc, label)
        bw = max(140, tw + 24)
        gc.SetBrush(wx.Brush(col))
        gc.DrawRoundedRectangle(10, (h - 44) / 2, bw, 44, 6)
        _text(gc, label, 10 + (bw - tw) / 2, (h - th) / 2)

        # poloha: veľké pracovné súradnice, pod nimi strojové
        x0 = 10 + bw + 16
        xs = w - (215 if not self.cnc else 190)
        colw = max(100, min(185, (xs - x0 - 10) / 3.0))
        fs = 22 if colw >= 170 else 18 if colw >= 145 else 14
        mono = wx.Font(fs, wx.FONTFAMILY_TELETYPE, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_BOLD)
        axl = wx.Font(fs, wx.FONTFAMILY_SWISS, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_BOLD)
        small = wx.Font(8, wx.FONTFAMILY_SWISS, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_NORMAL)
        mono_s = wx.Font(9, wx.FONTFAMILY_TELETYPE, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_NORMAL)
        wp = self.wpos or ((self.x, self.y, None) if self.x is not None else None)
        axes = "XYZ"
        axcol = {"X": wx.Colour(255, 110, 110), "Y": wx.Colour(120, 220, 120), "Z": wx.Colour(110, 170, 255)}
        for i, a in enumerate(axes):
            xx = x0 + i * colw
            _font(gc, axl, axcol[a])
            _text(gc, a, xx, 14)
            v = None if wp is None else wp[i]
            _font(gc, mono, wx.WHITE)
            _text(gc, "–" if v is None else "%.3f" % v, xx + fs + 4, 14)
            _font(gc, mono_s, wx.Colour(150, 156, 170))
            m = None if self.mpos is None else self.mpos[i]
            _text(gc, T("stroj") + (" –" if m is None else " %.3f" % m), xx + fs + 4, 56)

        # spínače + sonda (+ lúč pri laseri) vpravo
        _font(gc, small, wx.Colour(150, 156, 170))
        _text(gc, T("SPÍNAČE / SONDA"), xs, 10)
        for i, a in enumerate("XYZP"):
            on = a in self.pins
            c_on = wx.Colour(255, 200, 0) if a == "P" else RED
            gc.SetBrush(wx.Brush(c_on if on else wx.Colour(70, 74, 86)))
            gc.DrawEllipse(xs + i * 40, 32, 20, 20)
            _font(gc, wx.Font(10, wx.FONTFAMILY_SWISS, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_BOLD),
                  wx.WHITE if on else wx.Colour(170, 175, 190))
            _text(gc, a, xs + i * 40 + 5, 56)
        if not self.cnc:
            xb = w - 52
            _font(gc, small, wx.Colour(150, 156, 170))
            _text(gc, T("LÚČ"), xb, 10)
            on = self.beam is not None
            gc.SetBrush(wx.Brush(wx.Colour(255, 60, 200) if on else wx.Colour(70, 74, 86)))
            gc.DrawEllipse(xb, 32, 20, 20)
            _font(gc, wx.Font(8, wx.FONTFAMILY_SWISS, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_BOLD),
                  wx.WHITE if on else wx.Colour(170, 175, 190))
            _text(gc, ("%.0f%%" % self.beam) if on else T("vyp."), xb, 56)

# DPS Engraver – doplnok do KiCadu (laser / CNC gravírovanie DPS)
# Copyright (C) 2026 Vladimír Zibura <vladimir.zibura@gmail.com>
# SPDX-License-Identifier: GPL-3.0-or-later
#
# Tento program je slobodný softvér: môžete ho šíriť a/alebo upravovať podľa
# GNU General Public License verzie 3 alebo (podľa vašej voľby) neskoršej,
# ako ju vydala Free Software Foundation. Program je šírený BEZ AKEJKOĽVEK
# ZÁRUKY. Podrobnosti v súbore LICENSE.
"""Průvodce oboustrannou DPS na CNC: krok za krokem s návodem a tlačítkem, které krok provede."""
import wx

from . import ui
from .i18n_ext import L


def _steps(d):
    """(název, návod, popis tlačítka, akce) – akce = funkce okna doplňku, None = jen návod."""

    def setup_f():
        d.machine.SetSelection(1)
        if d.s.get("machine") != "cnc":
            d.on_machine()
        d.ctrls["reg_on"][0].SetValue(True)
        d.layer.SetSelection(0)
        d.update_modes()
        d.recompute()
        d.log(L("l_setup"))

    def set_b():
        d.layer.SetSelection(1)
        d.update_modes()
        d.recompute()
        d.log(L("l_b"))

    def lift():
        if d._idle():
            d.g.send_line("G53 G0 Z-1")
            d.log(L("l_up"))

    def home():
        if not d.g.connected:
            d.on_connect(None)
        if d.g.connected and not d.g.running:
            d.g.send_line("$H")             # aj v alarme po zapnutí (Home ho zruší)

    return [
        (L("s1"), L("t1"), L("b_set"), setup_f),
        (L("s2"), L("t2"), L("b_home"), home),
        (L("s3"), L("t3"), L("b_xy"), lambda: d.zero_axes("XY")),
        (L("s4"), L("t4"), L("b_probe"), d.probe_z),
        (L("s5"), L("t5"), L("b_al"), d.autolevel),
        (L("s6"), L("t6"), L("b_start"), lambda: d.on_start(None)),
        (L("s7"), L("t7"), L("b_up"), lift),
        (L("s8"), L("t8"), L("b_probe"), d.probe_z),
        (L("s9"), L("t9"), L("b_reg"), d.reg_drill),
        (L("s10"), L("t10"), L("b_up"), lift),
        (L("s11"), L("t11"), L("b_b"), set_b),
        (L("s12"), L("t12"), L("b_probe"), d.probe_z),
        (L("s13"), L("t13"), L("b_p1"), lambda: d.reg_point(1)),
        (L("s14"), L("t14"), L("b_p2"), lambda: d.reg_point(2)),
        (L("s15"), L("t15"), L("b_al"), d.autolevel),
        (L("s16"), L("t16"), L("b_start"), lambda: d.on_start(None)),
        (L("s17"), L("t17"), None, None),
    ]


class Wizard(wx.Frame):
    def __init__(self, dlg):
        super().__init__(dlg, title=L("w_title"), size=(720, 430),
                         style=wx.DEFAULT_FRAME_STYLE | wx.FRAME_FLOAT_ON_PARENT | wx.FRAME_TOOL_WINDOW)
        self.d = dlg
        self.steps = _steps(dlg)
        self.i = 0
        p = wx.Panel(self)
        p.SetBackgroundColour(ui.CARD)
        h = wx.BoxSizer(wx.HORIZONTAL)
        self.lst = wx.ListBox(p, choices=["%d. %s" % (n + 1, s[0]) for n, s in enumerate(self.steps)], size=(210, -1))
        self.lst.Bind(wx.EVT_LISTBOX, lambda e: self.go(self.lst.GetSelection()))
        h.Add(self.lst, 0, wx.EXPAND | wx.ALL, 8)
        v = wx.BoxSizer(wx.VERTICAL)
        self.title = wx.StaticText(p)
        f = self.title.GetFont()
        f.SetPointSize(f.GetPointSize() + 5)
        f.SetWeight(wx.FONTWEIGHT_BOLD)
        self.title.SetFont(f)
        self.title.SetForegroundColour(ui.TEXT)
        v.Add(self.title, 0, wx.TOP | wx.BOTTOM, 8)
        self.text = wx.StaticText(p)
        f = self.text.GetFont()
        f.SetPointSize(f.GetPointSize() + 1)
        self.text.SetFont(f)
        self.text.SetForegroundColour(ui.TEXT)
        v.Add(self.text, 1, wx.EXPAND)
        self.btn = ui.FlatButton(p, "", ui.BLUE, size=(240, 46), bold=True, pt=11)
        self.btn.Bind(wx.EVT_BUTTON, self.on_do)
        v.Add(self.btn, 0, wx.TOP | wx.BOTTOM, 10)
        nav = wx.BoxSizer(wx.HORIZONTAL)
        self.prev = ui.FlatButton(p, L("w_back"), ui.SLATE, size=(110, 34))
        self.prev.Bind(wx.EVT_BUTTON, lambda e: self.go(self.i - 1))
        self.next = ui.FlatButton(p, L("w_next"), ui.GREEN, size=(110, 34), bold=True)
        self.next.Bind(wx.EVT_BUTTON, lambda e: self.go(self.i + 1))
        nav.Add(self.prev, 0, wx.RIGHT, 8)
        nav.Add(self.next, 0)
        v.Add(nav, 0, wx.BOTTOM, 10)
        h.Add(v, 1, wx.EXPAND | wx.RIGHT, 12)
        p.SetSizer(h)
        self.go(0)

    def go(self, i):
        self.i = max(0, min(len(self.steps) - 1, i))
        name, text, lab, _fn = self.steps[self.i]
        self.lst.SetSelection(self.i)
        self.title.SetLabel("%d / %d   %s" % (self.i + 1, len(self.steps), name))
        self.text.SetLabel(text)
        self.text.Wrap(440)
        self.btn.Show(lab is not None)
        if lab:
            self.btn.SetLabel(lab)
        self.prev.Enable(self.i > 0)
        self.next.Enable(self.i < len(self.steps) - 1)
        self.Layout()

    def on_do(self, _):
        fn = self.steps[self.i][3]
        if fn is None:
            return
        try:
            fn()
            self.d.log(L("l_step") % (self.i + 1, self.steps[self.i][0]))
        except Exception as e:
            self.d.log(L("l_err") % e)

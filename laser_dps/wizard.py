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


# Východzí plán (poradie krokov). Používateľ ho mení v CNC → Plán operácií (cnc_plan).
PLAN_DEFAULT = ["setup", "home", "zero", "tool_drill", "probe", "al_f", "reg", "holes", "tool_mill",
                "probe_mill", "mill_f", "flip", "probe_b", "p1", "p2", "al_b", "mill_b", "done"]

# id kroku → (kľúč názvu, kľúč návodu, kľúč tlačidla alebo None)
STEP_TXT = {
    "setup": ("s1", "t1b", "b_set"),
    "home": ("s2", "t2", "b_home"),
    "zero": ("s3", "t3b", "b_xy"),
    "tool_drill": ("s_tdr", "t_tdr", "b_up"),
    "probe": ("s4", "t4b", "b_probe"),
    "al_f": ("s5", "t5", "b_al"),
    "reg": ("s9", "t9", "b_reg"),
    "holes": ("s_hol", "t_hol", "b_hol"),
    "tool_mill": ("s_tml", "t_tml", "b_up"),
    "probe_mill": ("s_pml", "t_pml", "b_probe"),
    "mill_f": ("s6", "t6b", "b_start"),
    "flip": ("s_flp", "t_flp", "b_flp"),
    "probe_b": ("s12", "t12b", "b_probe"),
    "p1": ("s13", "t13", "b_p1"),
    "p2": ("s14", "t14", "b_p2"),
    "al_b": ("s15", "t15b", "b_al"),
    "mill_b": ("s16", "t16", "b_start"),
    "done": ("s17", "t17b", None),
}


def plan_of(s):
    """Plán zo nastavení: [(id, zapnutý)] – neznáme id vynechá, chýbajúce pridá vypnuté na koniec."""
    raw = s.get("cnc_plan") or [[k, True] for k in PLAN_DEFAULT]
    out, seen = [], set()
    for it in raw:
        try:
            k, on = it[0], bool(it[1])
        except (TypeError, IndexError):
            continue
        if k in STEP_TXT and k not in seen:
            out.append((k, on))
            seen.add(k)
    out += [(k, False) for k in PLAN_DEFAULT if k not in seen]
    return out


def edit_plan(d):
    """Okno plánu operácií: zaškrtnuté kroky v poradí (šípky). Vráti True po uložení."""
    plan = plan_of(d.s)
    items = [L(STEP_TXT[k][0]) for k, _on in plan]
    order = [i if on else ~i for i, (_k, on) in enumerate(plan)]
    dlg = wx.Dialog(d, title=L("pl_title"), size=(460, 560), style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER)
    v = wx.BoxSizer(wx.VERTICAL)
    v.Add(wx.StaticText(dlg, label=L("pl_help")), 0, wx.ALL, 10)
    rc = wx.RearrangeCtrl(dlg, wx.ID_ANY, order=order, items=items)
    v.Add(rc, 1, wx.EXPAND | wx.LEFT | wx.RIGHT, 10)
    h = wx.BoxSizer(wx.HORIZONTAL)
    b_def = wx.Button(dlg, wx.ID_ANY, L("pl_default"))
    h.Add(b_def, 0, wx.RIGHT, 20)
    h.AddStretchSpacer()
    h.Add(wx.Button(dlg, wx.ID_OK), 0, wx.RIGHT, 6)
    h.Add(wx.Button(dlg, wx.ID_CANCEL), 0)
    v.Add(h, 0, wx.EXPAND | wx.ALL, 10)
    dlg.SetSizer(v)
    b_def.Bind(wx.EVT_BUTTON, lambda e: dlg.EndModal(wx.ID_RESET))
    r = dlg.ShowModal()
    cur = rc.GetList().GetCurrentOrder()
    dlg.Destroy()
    if r == wx.ID_RESET:
        d.s["cnc_plan"] = None
        d.log(L("pl_reset"))
        return True
    if r != wx.ID_OK:
        return False
    d.s["cnc_plan"] = [[plan[i if i >= 0 else ~i][0], i >= 0] for i in cur]
    d.log(L("pl_saved"))
    return True


def _diameters(d):
    """Priemery dier (zaokrúhlené na 0,1 mm) zostupne podľa počtu, len keď je zapnuté vŕtanie po priemeroch."""
    if not d.s.get("drill_groups") or not d.job:
        return []
    cnt = {}
    for _x, _y, dia in d.job.holes:
        k = round(dia, 1)
        cnt[k] = cnt.get(k, 0) + 1
    return sorted(cnt)


def _steps(d):
    """(názov, návod, popis tlačidla, akcia) podľa plánu – akcia = funkcia okna doplnku, None = len návod."""

    def setup_f():
        d.machine.SetSelection(1)
        if d.s.get("machine") != "cnc":
            d.on_machine()
        d.ctrls["reg_on"][0].SetValue(True)
        d.layer.SetSelection(0)
        if d.s.get("origin_current"):
            # sprievodca nastavuje nulu tlačidlom X0 Y0 – Štart/vŕtanie ju nesmie presúvať na hlavu
            d.origin_cur.SetValue(False)
            d.s["origin_current"] = False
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
            return True
        return False

    def flip():
        if lift():
            set_b()

    def home():
        if not d.g.connected:
            d.on_connect(None)
        if d.g.connected and not d.g.running:
            d.g.send_line("$H")             # aj v alarme po zapnutí (Home ho zruší)

    act = {
        "setup": setup_f, "home": home, "zero": lambda: d.zero_axes("XY"),
        "tool_drill": lift, "probe": d.probe_z, "al_f": d.autolevel, "reg": d.reg_drill,
        "holes": lambda: d.drill_holes(None), "tool_mill": lift, "probe_mill": d.probe_z,
        "mill_f": lambda: d.on_start(None), "flip": flip, "probe_b": d.probe_z,
        "p1": lambda: d.reg_point(1), "p2": lambda: d.reg_point(2), "al_b": d.autolevel,
        "mill_b": lambda: d.on_start(None), "done": None,
    }
    sim = {"reg": lambda: d.on_sim3d("reg"), "holes": lambda: d.on_sim3d("drill"),
           "mill_f": lambda: d.on_sim3d("job"), "mill_b": lambda: d.on_sim3d("job")}
    dias = _diameters(d)
    out = []
    for k, on in plan_of(d.s):
        if not on:
            continue
        sn, tn, bn = STEP_TXT[k]
        text = L(tn)
        if k == "tool_drill" and len(dias) > 1:
            text += "\n\n" + L("t_tdr_g") % dias[0]
        if k == "holes" and len(dias) > 1:
            for n, dia in enumerate(dias):
                if n:
                    out.append((L("s_dch") % dia, L("t_dch") % dia, L("b_up"), lift, None))
                    out.append((L("s_pdr") % dia, L("t_pdr"), L("b_probe"), d.probe_z, None))
                out.append((L("s_hdia") % dia, L("t_hol"), L("b_hol"), (lambda x=dia: d.drill_holes(x)),
                            (lambda x=dia: d.on_sim3d("drill", x))))
            continue
        out.append((L(sn), text, L(bn) if bn else None, act[k], sim.get(k)))
    if not out:                                  # všetko vypnuté – aspoň záverečný krok
        out.append((L("s17"), L("t17b"), None, None, None))
    return out


class Wizard(wx.Frame):
    def __init__(self, dlg):
        super().__init__(dlg, title=L("w_title"), size=(720, 430),
                         style=wx.DEFAULT_FRAME_STYLE | wx.FRAME_FLOAT_ON_PARENT | wx.FRAME_TOOL_WINDOW)
        self.d = dlg
        if not dlg.job:
            dlg.recompute()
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
        bh = wx.BoxSizer(wx.HORIZONTAL)
        bh.Add(self.btn, 0, wx.RIGHT, 10)
        self.btn_sim = ui.FlatButton(p, L("b_sim"), ui.SLATE, size=(150, 46), bold=True)
        self.btn_sim.Bind(wx.EVT_BUTTON, self.on_sim)
        bh.Add(self.btn_sim, 0)
        v.Add(bh, 0, wx.TOP | wx.BOTTOM, 10)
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

    def rebuild(self):
        """Plán alebo nastavenia sa zmenili – nové kroky, zostane na rovnakom poradí."""
        self.steps = _steps(self.d)
        self.lst.Set(["%d. %s" % (n + 1, s[0]) for n, s in enumerate(self.steps)])
        self.go(min(self.i, len(self.steps) - 1))

    def go(self, i):
        self.i = max(0, min(len(self.steps) - 1, i))
        name, text, lab = self.steps[self.i][:3]
        self.lst.SetSelection(self.i)
        self.title.SetLabel("%d / %d   %s" % (self.i + 1, len(self.steps), name))
        self.text.SetLabel(text)
        self.text.Wrap(440)
        self.btn.Show(lab is not None)
        if lab:
            self.btn.SetLabel(lab)
        self.btn_sim.Show(len(self.steps[self.i]) > 4 and self.steps[self.i][4] is not None)
        self.prev.Enable(self.i > 0)
        self.next.Enable(self.i < len(self.steps) - 1)
        self.Layout()

    def on_sim(self, _):
        st = self.steps[self.i]
        fn = st[4] if len(st) > 4 else None
        if fn is None:
            return
        try:
            fn()
        except Exception as e:
            self.d.log(L("l_err") % e)

    def on_do(self, _):
        fn = self.steps[self.i][3]
        if fn is None:
            return
        try:
            fn()
            self.d.log(L("l_step") % (self.i + 1, self.steps[self.i][0]))
        except Exception as e:
            self.d.log(L("l_err") % e)

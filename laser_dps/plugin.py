# DPS Engraver – doplnok do KiCadu (laser / CNC gravírovanie DPS)
# Copyright (C) 2026 Vladimír Zibura <vladimir.zibura@gmail.com>
# SPDX-License-Identifier: GPL-3.0-or-later
#
# Tento program je slobodný softvér: môžete ho šíriť a/alebo upravovať podľa
# GNU General Public License verzie 3 alebo (podľa vašej voľby) neskoršej,
# ako ju vydala Free Software Foundation. Program je šírený BEZ AKEJKOĽVEK
# ZÁRUKY. Podrobnosti v súbore LICENSE.
import importlib
import os
import pcbnew
import wx


class LaserDpsPlugin(pcbnew.ActionPlugin):
    def defaults(self):
        self.name = "DPS Engraver"
        self.category = "Výroba"
        self.description = "Gravírovanie DPS laserom alebo CNC (GRBL) – izolácia medi, G-kód a ovládanie stroja"
        self.show_toolbar_button = True
        self.icon_file_name = os.path.join(os.path.dirname(__file__), "icon.png")

    def Run(self):
        open_dialog()


def open_dialog(pos=None, wiz=-1):
    """Načíta čerstvý kód a otvorí okno (volá aj tlačidlo Reštart v okne)."""
    from . import version, settings, geometry, gcode, grbl, extract, spacemouse, i18n, i18n_ext, ui, tips_tr, tips, sim, wizard, pendant, dialog
    for m in (version, settings, geometry, gcode, grbl, extract, spacemouse, i18n, i18n_ext, ui, tips_tr, tips, sim, wizard, pendant, dialog):
        importlib.reload(m)

    board = pcbnew.GetBoard()
    parent = wx.FindWindowByName("PcbFrame")

    cache = {}

    def source(layer, comp, offsets=(), mask=False):
        key = (layer, round(comp, 4), tuple(round(o, 4) for o in offsets), bool(mask))
        if key not in cache:
            cache.clear()
            cache[key] = extract.extract(board, layer, comp, offsets, mask)
        return cache[key]

    dlg = dialog.LaserDialog(parent, source, board.GetFileName())
    if isinstance(pos, tuple) and len(pos) == 3:        # (poloha, veľkosť, maximalizované)
        dlg.SetPosition(pos[0])
        dlg.SetSize(pos[1])
        if pos[2]:
            dlg.Maximize()
    elif pos is not None:
        dlg.SetPosition(pos)
    dlg.Show()
    if isinstance(wiz, int) and wiz >= 0:            # po reštarte znovu otvor sprievodcu na tom istom kroku
        def _reopen():
            dlg.on_wizard()
            dlg._wiz.go(wiz)
        wx.CallAfter(_reopen)

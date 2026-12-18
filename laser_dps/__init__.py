# DPS Engraver – doplnok do KiCadu (laser / CNC gravírovanie DPS)
# Copyright (C) 2026 Vladimír Zibura <vladimir.zibura@gmail.com>
# SPDX-License-Identifier: GPL-3.0-or-later
#
# Tento program je slobodný softvér: môžete ho šíriť a/alebo upravovať podľa
# GNU General Public License verzie 3 alebo (podľa vašej voľby) neskoršej,
# ako ju vydala Free Software Foundation. Program je šírený BEZ AKEJKOĽVEK
# ZÁRUKY. Podrobnosti v súbore LICENSE.
import wx

# Tlačidlo zaregistruj len vnútri KiCadu (tam už beží wx aplikácia).
# Pri samostatnom skripte / testoch sa nič neregistruje.
if wx.GetApp() is not None:
    try:
        from .plugin import LaserDpsPlugin
        LaserDpsPlugin().register()
    except ImportError:
        pass

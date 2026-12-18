# DPS Engraver – doplnok do KiCadu (laser / CNC gravírovanie DPS)
# Copyright (C) 2026 Vladimír Zibura <vladimir.zibura@gmail.com>
# SPDX-License-Identifier: GPL-3.0-or-later
#
# Tento program je slobodný softvér: môžete ho šíriť a/alebo upravovať podľa
# GNU General Public License verzie 3 alebo (podľa vašej voľby) neskoršej,
# ako ju vydala Free Software Foundation. Program je šírený BEZ AKEJKOĽVEK
# ZÁRUKY. Podrobnosti v súbore LICENSE.
"""Načítanie medi, obrysu dosky a otvorov z otvorenej DPS (KiCad pcbnew)."""
import numpy as np
import pcbnew

NM = 1e-6        # nm -> mm
MAX_ERR = 2000   # nm – presnosť oblúkov pri prevode na polygóny


def _layer_id(board, name):
    lid = board.GetLayerID(name)
    return lid if lid >= 0 else (pcbnew.F_Cu if name == "F.Cu" else pcbnew.B_Cu)


def _rings(polyset):
    rings = []
    for i in range(polyset.OutlineCount()):
        chains = [polyset.COutline(i)] + [polyset.CHole(i, j) for j in range(polyset.HoleCount(i))]
        for ch in chains:
            n = ch.PointCount()
            if n < 3:
                continue
            pts = np.empty((n, 2))
            for k in range(n):
                p = ch.CPoint(k)
                pts[k] = (p.x * NM, p.y * NM)
            rings.append(pts)
    return rings


def _add(item, polyset, layer):
    try:
        item.TransformShapeToPolygon(polyset, layer, 0, MAX_ERR, pcbnew.ERROR_INSIDE)
    except TypeError:
        item.TransformShapeToPolygon(polyset, layer, 0, MAX_ERR, pcbnew.ERROR_INSIDE, False)


def _add_c(item, polyset, layer, clear_nm):
    try:
        item.TransformShapeToPolygon(polyset, layer, int(clear_nm), MAX_ERR, pcbnew.ERROR_INSIDE)
    except TypeError:
        item.TransformShapeToPolygon(polyset, layer, int(clear_nm), MAX_ERR, pcbnew.ERROR_INSIDE, False)


def _mask_exp(pad, layer):
    for args in ((layer,), ()):
        try:
            return int(pad.GetSolderMaskExpansion(*args))
        except (TypeError, AttributeError):
            continue
    return 0


def _simplify(ps):
    try:
        ps.Simplify()
    except TypeError:
        ps.Simplify(pcbnew.SHAPE_POLY_SET.PM_FAST)


def _inflate(ps, amount_nm):
    if amount_nm == 0:
        return
    for args in ((amount_nm, pcbnew.CORNER_STRATEGY_ROUND_ALL_CORNERS, MAX_ERR),
                 (amount_nm, pcbnew.CORNER_STRATEGY_ROUND_ALL_CORNERS, MAX_ERR, False)):
        try:
            ps.Inflate(*args)
            return
        except (TypeError, AttributeError):
            continue
    ps.Inflate(int(amount_nm), 16)


def extract(board, layer_name, compensation_mm, offsets_mm=(), mask=False):
    """Vráti (board_rings, copper_rings, drills, (cx, cy), contours) v mm, súradnice KiCadu (Y dole).
    contours: pre každú vzdialenosť z offsets_mm zoznam krúžkov – obrys medi zväčšenej o ňu
    (úsporný režim: laser páli len tieto linky okolo spojov)."""
    layer = _layer_id(board, layer_name)
    mlayer = pcbnew.F_Mask if layer == pcbnew.F_Cu else pcbnew.B_Mask

    outline = pcbnew.SHAPE_POLY_SET()
    try:
        ok = board.GetBoardPolygonOutlines(outline, False)   # KiCad 10
    except TypeError:
        ok = board.GetBoardPolygonOutlines(outline)          # starší KiCad
    board_rings = _rings(outline)
    if not ok or not board_rings:
        raise ValueError("Doska nemá uzavretý obrys vo vrstve Edge.Cuts.")

    cu = pcbnew.SHAPE_POLY_SET()
    mk = pcbnew.SHAPE_POLY_SET()       # otvory masky (plôšky) – úloha „Maska“
    pads = []                          # každá plôška zvlášť (na výber a „Rám plôšky“)
    drills = []
    for fp in board.GetFootprints():
        for pad in fp.Pads():
            if pad.IsOnLayer(layer):
                _add(pad, cu, layer)
                one = pcbnew.SHAPE_POLY_SET()
                _add(pad, one, layer)
                pads.append(_rings(one))
            if mask and pad.IsOnLayer(mlayer):
                _add_c(pad, mk, mlayer, _mask_exp(pad, mlayer))
            ds = pad.GetDrillSize()
            if ds.x > 0:
                p = pad.GetPosition()
                drills.append((p.x * NM, p.y * NM, min(ds.x, ds.y) * NM))
        for g in fp.GraphicalItems():
            if g.IsOnLayer(layer) and g.GetClass() in ("PCB_SHAPE", "FP_SHAPE"):
                _add(g, cu, layer)
            if mask and g.IsOnLayer(mlayer) and g.GetClass() in ("PCB_SHAPE", "FP_SHAPE"):
                _add(g, mk, mlayer)
    for t in board.GetTracks():
        if t.IsOnLayer(layer):
            _add(t, cu, layer)
        if t.GetClass() == "PCB_VIA":
            p = t.GetPosition()
            drills.append((p.x * NM, p.y * NM, t.GetDrillValue() * NM))
    for z in board.Zones():
        if z.GetIsRuleArea() or not z.IsOnLayer(layer):
            continue
        if z.HasFilledPolysForLayer(layer):
            fill = z.GetFilledPolysList(layer)
            cu.Append(fill)
    for d in board.GetDrawings():
        if d.IsOnLayer(layer) and d.GetClass() == "PCB_SHAPE":
            _add(d, cu, layer)
        if mask and d.IsOnLayer(mlayer) and d.GetClass() == "PCB_SHAPE":
            _add(d, mk, mlayer)

    _simplify(cu)
    _inflate(cu, int(round(compensation_mm * 1e6)))
    _simplify(cu)

    contours = []
    for off in offsets_mm:
        ps = pcbnew.SHAPE_POLY_SET()
        ps.Append(cu)
        _inflate(ps, int(round(off * 1e6)))
        _simplify(ps)
        contours.append(_rings(ps))

    bb = board.GetBoardEdgesBoundingBox()
    center = (bb.GetCenter().x * NM, bb.GetCenter().y * NM)
    if mask:
        # maska: „meď“ = otvory masky, páli sa výplň VNÚTRI nich
        _simplify(mk)
        return board_rings, _rings(mk), drills, center, [], pads
    return board_rings, _rings(cu), drills, center, contours, pads

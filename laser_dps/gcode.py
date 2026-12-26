# DPS Engraver – doplnok do KiCadu (laser / CNC gravírovanie DPS)
# Copyright (C) 2026 Vladimír Zibura <vladimir.zibura@gmail.com>
# SPDX-License-Identifier: GPL-3.0-or-later
#
# Tento program je slobodný softvér: môžete ho šíriť a/alebo upravovať podľa
# GNU General Public License verzie 3 alebo (podľa vašej voľby) neskoršej,
# ako ju vydala Free Software Foundation. Program je šírený BEZ AKEJKOĽVEK
# ZÁRUKY. Podrobnosti v súbore LICENSE.
"""G-kód pre GRBL 1.1 v laserovom režime ($32=1), dynamický výkon M4."""
import numpy as np


def _f(v):
    return ("%.3f" % v).rstrip("0").rstrip(".")


def _s(pct, s_max):
    return int(round(max(0.0, min(100.0, pct)) / 100.0 * s_max))


def generate(job, s, name=""):
    smax = s["s_max"]
    out = [
        "; DPS Engraver – %s" % name,
        "; vrstva %s, doska %s x %s mm" % (s["layer"].replace("Cu", "Mask") if s.get("_mask") else s["layer"], _f(job.bounds[2] - job.bounds[0]), _f(job.bounds[3] - job.bounds[1])),
        "G21 G90 G94",
        "M5",
        "M4 S0",
    ]
    p_fill = _s(s["power"], smax)
    p_ol = _s(s["outline_power"], smax)
    ov = s["overscan"]

    def clamp(x):
        # prebeh nesmie ísť mimo stola (vľavo je doraz, soft limity sú vypnuté)
        return max(0.0, min(s["area_x"], x))

    if job.raster:                      # výplň (aj ručne nakreslená v úspornom režime)
        F = _f(s["speed"])
        for n in range(int(s["passes"])):
            out.append("; výplň – prechod %d" % (n + 1))
            rev = False
            for y, segs in job.raster:
                if s["bidirectional"] and rev:
                    segs = [(e, b) for b, e in reversed(segs)]
                    d = -1
                else:
                    d = 1
                x_start = clamp(segs[0][0] - d * ov)
                out.append("G0 X%s Y%s S0" % (_f(x_start), _f(y)))
                for a, b in segs:
                    out.append("G1 X%s S0 F%s" % (_f(a), F))
                    out.append("G1 X%s S%d" % (_f(b), p_fill))
                out.append("G1 X%s S0" % _f(clamp(segs[-1][1] + d * ov)))
                rev = not rev

    if job.groups:
        # po spojoch: každý spoj celý (obtiahnutie + linky zvnútra von, všetky prechody), potom ďalší
        F = _f(s["outline_speed"])
        out.append("; linky po spojoch – %d spojov" % len(job.groups))
        for gi, grp in enumerate(job.groups):
            out.append("; spoj %d" % (gi + 1))
            for n in range(int(s["outline_passes"])):
                for r in grp:
                    out.append("G0 X%s Y%s S0" % (_f(r[0][0]), _f(r[0][1])))
                    out.append("G1 X%s Y%s S%d F%s" % (_f(r[1][0]), _f(r[1][1]), p_ol, F))
                    for x, y in r[2:]:
                        out.append("X%sY%s" % (_f(x), _f(y)))   # G1 je modálne – kratší riadok = viac v bufferi GRBL
                    out.append("S0")
    rings = [] if job.groups else list(job.outlines if s["outline"] else []) + list(job.contours)
    if rings:
        F = _f(s["outline_speed"])
        for n in range(int(s["outline_passes"])):
            out.append("; obtiahnutie – prechod %d" % (n + 1))
            for r in rings:
                out.append("G0 X%s Y%s S0" % (_f(r[0][0]), _f(r[0][1])))
                first = True
                for x, y in r[1:]:
                    if first:
                        out.append("G1 X%s Y%s S%d F%s" % (_f(x), _f(y), p_ol, F))
                        first = False
                    else:
                        out.append("X%sY%s" % (_f(x), _f(y)))   # G1 je modálne – kratší riadok = viac v bufferi GRBL
                out.append("S0")

    if job.edges:
        F = _f(s["edge_speed"])
        p_e = _s(s["edge_power"], smax)
        for n in range(int(s["edge_passes"])):
            out.append("; okraj dosky – prechod %d" % (n + 1))
            for r in job.edges:
                out.append("G0 X%s Y%s S0" % (_f(r[0][0]), _f(r[0][1])))
                out.append("G1 X%s Y%s S%d F%s" % (_f(r[1][0]), _f(r[1][1]), p_e, F))
                for x, y in r[2:]:
                    out.append("X%sY%s" % (_f(x), _f(y)))   # G1 je modálne – kratší riadok = viac v bufferi GRBL
                out.append("S0")

    if job.drawn:
        F = _f(s["outline_speed"])
        out.append("; ručne nakreslené linky")
        for n in range(int(s["outline_passes"])):
            for r in job.drawn:
                if len(r) < 2:
                    continue
                out.append("G0 X%s Y%s S0" % (_f(r[0][0]), _f(r[0][1])))
                out.append("G1 X%s Y%s S%d F%s" % (_f(r[1][0]), _f(r[1][1]), p_ol, F))
                for x, y in r[2:]:
                    out.append("X%sY%s" % (_f(x), _f(y)))
                out.append("S0")

    out += ["M5", "G0 X0 Y0", "; koniec"]
    return out


def corner(job, s, which):
    """Jedno kolo „rámu rohu“: L presne v rohu dosky tam a späť (na priloženie DPS)."""
    from .geometry import corner_l
    a, c, b = corner_l(job.bounds, which, 0.0, max(3.0, s.get("mark_len", 5.0) * 2))
    p = _s(s["frame_power"], s["s_max"])
    F = _f(s["frame_speed"])
    g = ["G21 G90", "M5", "G0 X%s Y%s" % (_f(a[0]), _f(a[1]))]
    g.append("M3 S%d" % p if p > 0 else "M5")
    g += ["G1 X%s Y%s F%s" % (_f(x), _f(y), F) for x, y in (c, b, c, a)]
    g += ["M5", "S0"]
    return g


def frame_rect(rect, s):
    """Obehne ľubovoľný obdĺžnik (napr. celý kus DPS) výkonom rámu."""
    x0, y0, x1, y1 = rect
    p = _s(s["frame_power"], s["s_max"])
    F = _f(s["frame_speed"])
    g = ["G21 G90", "M5", "G0 X%s Y%s" % (_f(x0), _f(y0))]
    g.append("M3 S%d" % p if p > 0 else "M5")
    g += ["G1 X%s Y%s F%s" % (_f(x), _f(y), F) for x, y in ((x1, y0), (x1, y1), (x0, y1), (x0, y0))]
    g += ["M5", "S0"]
    return g


def frame_poly(rings, s):
    """Jedno kolo obrysu plôšky výkonom rámu (na presné priloženie hotovej DPS)."""
    from .geometry import _simplify_ring
    p = _s(s["frame_power"], s["s_max"])
    F = _f(s["frame_speed"])
    g = ["G21 G90", "M5"]
    for r in rings:
        r = _simplify_ring(np.vstack([r, r[:1]]))
        g.append("G0 X%s Y%s" % (_f(r[0][0]), _f(r[0][1])))
        g.append("M3 S%d" % p if p > 0 else "M5")
        g += ["G1 X%s Y%s F%s" % (_f(x), _f(y), F) for x, y in r[1:]]
        g.append("M5")
    g.append("S0")
    return g


def frame(job, s):
    """Obehne obdĺžnik dosky. Pri frame_power 0 laser nesvieti."""
    x0, y0, x1, y1 = job.bounds
    p = _s(s["frame_power"], s["s_max"])
    F = _f(s["frame_speed"])
    pts = [(x1, y0), (x1, y1), (x0, y1), (x0, y0)]
    g = ["G21 G90", "M5", "G0 X%s Y%s" % (_f(x0), _f(y0))]
    g.append("M3 S%d" % p if p > 0 else "M5")
    g += ["G1 X%s Y%s F%s" % (_f(x), _f(y), F) for x, y in pts]
    g += ["M5", "S0"]
    return g


# ================= CNC gravírka (FluidNC / GRBL, vreteno M3) =================

def _nearest_order(items, start, key):
    """Poradie „najbližší ďalší“ (kratšie presuny vo výške)."""
    left = list(items)
    out = []
    cur = np.asarray(start, float)
    while left:
        i = min(range(len(left)), key=lambda j: float(np.hypot(*(np.asarray(key(left[j]), float) - cur))))
        it = left.pop(i)
        out.append(it)
        cur = np.asarray(key(it), float)
    return out


def generate_cnc(job, s, name=""):
    """Izolačné frézovanie: obrysy a drážky okolo medi v hĺbke cnc_depth, potom značky dier,
    nakoniec okraj dosky / značky L. Z0 = povrch medi (sonda alebo ručne)."""
    zs = _f(s["cnc_safe_z"])
    zd = _f(-abs(s["cnc_depth"]))
    F, P = _f(s["cnc_feed"]), _f(s["cnc_plunge"])
    out = [
        "; DPS Engraver – CNC izolacia – %s" % name,
        "; vrstva %s, doska %s x %s mm, nastroj %s mm, hlbka %s mm" % (
            s["layer"], _f(job.bounds[2] - job.bounds[0]), _f(job.bounds[3] - job.bounds[1]),
            _f(s["cnc_tool_w"]), _f(s["cnc_depth"])),
        "G21 G90 G94",
        "G0 Z%s" % zs,
        "M3 S%d" % int(s["cnc_rpm"]),
        "G4 P%s" % _f(s["cnc_dwell"]),
    ]

    def cut(rings, depth, label):
        if not rings:
            return
        out.append("; %s – %d drah" % (label, len(rings)))
        for r in rings:
            if len(r) < 2:
                continue
            out.append("G0 X%s Y%s" % (_f(r[0][0]), _f(r[0][1])))
            out.append("G1 Z%s F%s" % (depth, P))
            out.append("G1 X%s Y%s F%s" % (_f(r[1][0]), _f(r[1][1]), F))
            for x, y in r[2:]:
                out.append("X%sY%s" % (_f(x), _f(y)))
            out.append("G0 Z%s" % zs)

    if job.groups:
        rings = [r for g in job.groups for r in g]
    else:
        rings = _nearest_order(list(job.outlines) + list(job.contours), (0, 0), lambda r: r[0])
    cut(rings, zd, "izolacia")
    cut([r for r in job.drawn if len(r) >= 2], zd, "rucne nakreslene linky")

    if job.raster:
        # ručná výplň: plocha sa vyfrézuje riadkami (cik-cak), medzi úsekmi v riadku hore
        out.append("; rucna vypln – %d riadkov" % len(job.raster))
        rev = False
        last = None                       # (x, y) konca posledného úseku, keď nástroj ostal dole
        step = job.step
        for y, segs in job.raster:
            segs = [(e, b) for b, e in reversed(segs)] if rev else list(segs)
            for n, (a, b) in enumerate(segs):
                if last is not None and n == 0 and len(segs) == 1 and abs(last[0] - a) <= 2 * step \
                        and abs(y - last[1]) <= 1.5 * step:
                    out.append("G1 X%s Y%s F%s" % (_f(a), _f(y), F))   # susedný riadok – bez zdvihu
                else:
                    if last is not None:
                        out.append("G0 Z%s" % zs)
                    out.append("G0 X%s Y%s" % (_f(a), _f(y)))
                    out.append("G1 Z%s F%s" % (zd, P))
                out.append("G1 X%s F%s" % (_f(b), F))
                last = (b, y) if len(segs) == 1 else None
                if last is None:
                    out.append("G0 Z%s" % zs)
            rev = not rev
        if last is not None:
            out.append("G0 Z%s" % zs)

    if s.get("cnc_drill_mark") and job.holes:
        zh = _f(-abs(s["cnc_drill_depth"]))
        out.append("; znacky dier – %d" % len(job.holes))
        for x, y, _d in _nearest_order(job.holes, (0, 0), lambda h: h[:2]):
            out.append("G0 X%s Y%s" % (_f(x), _f(y)))
            out.append("G1 Z%s F%s" % (zh, P))
            out.append("G0 Z%s" % zs)

    cut(list(job.edges), _f(-abs(s["cnc_edge_depth"])), "okraj dosky / znacky L")

    if s.get("cnc_cut") and job.cut:
        out.extend(board_cut(job, s))

    out += ["G0 Z%s" % zs, "M5", "G0 X0 Y0", "; koniec"]
    return out


def cnc_lift(s):
    """Pred rámom v režime CNC: nástroj úplne hore v strojových súradniciach (vreteno stojí).
    FluidNC: Z homing do plusu, mpos_mm 0 → horná poloha je MPos Z 0, softlimit dovolí max 0.
    (G0 Z-bezpečná v pracovných súradniciach by bez nastaveného Z0 skončila nad limitom = ALARM:2.)"""
    return ["G21 G90", "M5", "G53 G0 Z-1"]


# ================= Autolevel – prepočet Z podľa meshu =================
import math as _m
import re as _re

_WORD = _re.compile(r"([GXYZF])\s*(-?\d*\.?\d+)", _re.I)


def mesh_z(mesh, mx, my):
    """Bilineárna výška povrchu (strojové Z) v strojovom bode mx, my; mimo meshu = okraj."""
    nx, ny = mesh["nx"], mesh["ny"]
    z = mesh["z"]
    fx = 0.0 if nx < 2 else min(max((mx - mesh["x0"]) / mesh["dx"], 0.0), nx - 1.0)
    fy = 0.0 if ny < 2 else min(max((my - mesh["y0"]) / mesh["dy"], 0.0), ny - 1.0)
    i, j = min(int(fx), max(0, nx - 2)), min(int(fy), max(0, ny - 2))
    tx, ty = fx - i, fy - j
    if nx < 2:
        i, tx = 0, 0.0
    if ny < 2:
        j, ty = 0, 0.0

    def g(a, b):
        return z[min(b, ny - 1) * nx + min(a, nx - 1)]
    return (g(i, j) * (1 - tx) * (1 - ty) + g(i + 1, j) * tx * (1 - ty) +
            g(i, j + 1) * (1 - tx) * ty + g(i + 1, j + 1) * tx * ty)


def apply_mesh(lines, mesh, wco, seg=1.0):
    """Pripočíta k Z výšku povrchu: Z_nové = Z + (mesh(x, y) − WCO_Z). Dlhé G1 rozdelí na úsečky ≤ seg mm.
    wco = (x, y, z) posun pracovnej nuly G54 počas behu programu."""
    wx, wy, wz = wco[:3]

    def off(x, y):
        return mesh_z(mesh, x + wx, y + wy) - wz

    out = ["; autolevel: mesh %dx%d" % (mesh["nx"], mesh["ny"])]
    x = y = z = 0.0
    mode = 0
    for raw in lines:
        ln = raw.split(";")[0].strip()
        up = ln.upper()
        if not ln or any(c in up for c in ("G53", "G4 ", "G38", "G10", "G91", "G28")) or up.startswith(("G4", "$", "M")):
            out.append(raw)
            continue
        words = dict()
        gs = []
        for k, v in _WORD.findall(ln):
            k = k.upper()
            if k == "G":
                gs.append(float(v))
            else:
                words[k] = float(v)
        for gv in gs:
            if gv in (0.0, 1.0):
                mode = int(gv)
        if not any(k in words for k in "XYZ"):
            out.append(raw)
            continue
        nx_, ny_, nz_ = words.get("X", x), words.get("Y", y), words.get("Z", z)
        fw = (" F%s" % _f(words["F"])) if "F" in words else ""
        dist = _m.hypot(nx_ - x, ny_ - y)
        if mode == 1 and dist > seg:
            n = int(_m.ceil(dist / seg))
            for k in range(1, n + 1):
                t = k / float(n)
                px, py, pz = x + (nx_ - x) * t, y + (ny_ - y) * t, z + (nz_ - z) * t
                out.append("G1 X%s Y%s Z%s%s" % (_f(px), _f(py), _f(pz + off(px, py)), fw if k == 1 else ""))
        elif "X" not in words and "Y" not in words:
            out.append("G%d Z%s%s" % (mode, _f(nz_ + off(nx_, ny_)), fw))   # len Z – bez skoku v X/Y
        else:
            out.append("G%d X%s Y%s Z%s%s" % (mode, _f(nx_), _f(ny_), _f(nz_ + off(nx_, ny_)), fw))
        x, y, z = nx_, ny_, nz_
    return out


def mesh_points(bounds, nx, ny, margin):
    """Body sondovania v pracovných súradniciach, hadovito (riadok tam, ďalší späť)."""
    x0, y0, x1, y1 = bounds
    x0, y0, x1, y1 = x0 + margin, y0 + margin, x1 - margin, y1 - margin
    xs = [x0 + (x1 - x0) * i / max(1, nx - 1) for i in range(nx)] if nx > 1 else [(x0 + x1) / 2]
    ys = [y0 + (y1 - y0) * j / max(1, ny - 1) for j in range(ny)] if ny > 1 else [(y0 + y1) / 2]
    pts = []
    for j, yy in enumerate(ys):
        row = [(i, j, xx, yy) for i, xx in enumerate(xs)]
        pts += row if j % 2 == 0 else row[::-1]
    return pts, xs, ys


# ================= Oboustranná DPS – zarovnanie podľa 2 referenčných dier =================
_WORD2 = _re.compile(r"([A-Z])\s*(-?\d*\.?\d+)", _re.I)


def reg_points(bounds, gap):
    """Referenčné diery (súradnice strany F): A vľavo dole a B vpravo hore, gap mm mimo rohov dosky."""
    x0, y0, x1, y1 = bounds
    return (x0 - gap, y0 - gap), (x1 + gap, y1 + gap)


def reg_expected(reg, bounds_b):
    """Kde budú diery A, B po otočení kusu zľava doprava – v súradniciach strany B (B.Cu je zrkadlená)."""
    fx0, fy0, fx1, fy1 = reg["bounds"]
    bx0, by0, bx1, by1 = bounds_b
    out = []
    for x, y in (reg["a"], reg["b"]):
        out.append((bx1 - (x - fx0), y - fy0 + by0))
    return out


def reg_solve(p1, p2, m1, m2):
    """Otočenie a posun: m = R·p + t. Vráti (uhol_rad, (tx, ty), rozdiel_vzdialeností_mm)."""
    ap = _m.atan2(p2[1] - p1[1], p2[0] - p1[0])
    am = _m.atan2(m2[1] - m1[1], m2[0] - m1[0])
    a = am - ap
    c, s = _m.cos(a), _m.sin(a)
    tx = m1[0] - (c * p1[0] - s * p1[1])
    ty = m1[1] - (s * p1[0] + c * p1[1])
    err = _m.hypot(m2[0] - m1[0], m2[1] - m1[1]) - _m.hypot(p2[0] - p1[0], p2[1] - p1[1])
    return a, (tx, ty), err


def rotate_xy(lines, ang):
    """Otočí X/Y všetkých pohybov o uhol (rad) okolo pracovnej nuly. Riadky bez X/Y ostanú."""
    if abs(ang) < 1e-9:
        return list(lines)
    c, s = _m.cos(ang), _m.sin(ang)
    out = []
    x = y = 0.0
    for raw in lines:
        ln = raw.split(";")[0].strip()
        up = ln.upper()
        if not ln or up.startswith(("$", ";")) or any(k in up for k in ("G53", "G10", "G28", "G92", "G91")):
            out.append(raw)
            continue
        words = _WORD2.findall(ln)
        if not any(k.upper() in "XY" for k, _ in words):
            out.append(raw)
            continue
        d = {}
        rest = []
        for k, v in words:
            k = k.upper()
            if k in "XY":
                d[k] = float(v)
            else:
                rest.append((k, v))
        x, y = d.get("X", x), d.get("Y", y)
        rx, ry = c * x - s * y, s * x + c * y
        gs = " ".join("G%s" % v for k, v in rest if k == "G")
        other = " ".join("%s%s" % (k, v) for k, v in rest if k != "G")
        out.append(" ".join(p for p in (gs, "X%s Y%s" % (_f(rx), _f(ry)), other) if p))
    return out


def _peck(points, s, depth):
    """Vŕtanie bodov po 0,5 mm s vyťahovaním (vreteno už beží). Po vytiahnutí sa rýchlo vráti
    0,1 mm nad dno a ďalej ide posuvom."""
    zs = _f(s["cnc_safe_z"])
    P = _f(s["cnc_plunge"])
    g = []
    for x, y in points:
        g.append("G0 X%s Y%s" % (_f(x), _f(y)))
        z = 0.0
        while z > -depth + 1e-6:
            nz = max(-depth, z - 0.5)
            if z < 0:
                g.append("G0 Z%s" % _f(z + 0.1))
            g += ["G1 Z%s F%s" % (_f(nz), P), "G0 Z0.3"]
            z = nz
        g.append("G0 Z%s" % zs)
    return g


def nn_order(points, start=(0.0, 0.0)):
    """Poradie bodov najbližším susedom (kratšie presuny pri vŕtaní)."""
    rest = [tuple(p) for p in points]
    out = []
    cx, cy = start
    while rest:
        k = min(range(len(rest)), key=lambda i: (rest[i][0] - cx) ** 2 + (rest[i][1] - cy) ** 2)
        cx, cy = rest.pop(k)
        out.append((cx, cy))
    return out


def drill_job(points, s, depth):
    """Vŕtanie bodov skrz (hĺbka depth pod Z0) po 0,5 mm s vyťahovaním, vreteno zap/vyp."""
    zs = _f(s["cnc_safe_z"])
    g = ["G21 G90", "G0 Z%s" % zs, "M3 S%d" % int(s["cnc_rpm"]), "G4 P%s" % _f(s["cnc_dwell"])]
    g += _peck(nn_order(points), s, depth)
    g += ["M5", "G0 X0 Y0"]
    return g


def reg_drill(reg, s, depth):
    """Vŕtanie referenčných dier na strane F (po 0,5 mm s vyťahovaním)."""
    return drill_job((reg["a"], reg["b"]), s, depth)


def free_point(x, y, holes, margin=0.5, bounds=None, maxr=3.0, step=0.25):
    """Bod sondy mimo dier: (x, y), alebo najbližší voľný bod do maxr mm, alebo None.
    holes = [(x, y, polomer)], bounds = (x0, y0, x1, y1) – bod nesmie ísť mimo dosky."""
    def clear(px, py):
        for hx, hy, hr in holes:
            if (px - hx) ** 2 + (py - hy) ** 2 <= (hr + margin) ** 2:
                return False
        return True

    def ok(px, py):                       # posunutý bod musí ostať na doske
        if bounds and not (bounds[0] <= px <= bounds[2] and bounds[1] <= py <= bounds[3]):
            return False
        return clear(px, py)
    if clear(x, y):
        return x, y
    r = step
    while r <= maxr + 1e-9:
        n = max(8, int(2 * _m.pi * r / step))
        for k in range(n):
            a = 2 * _m.pi * k / n
            px, py = x + r * _m.cos(a), y + r * _m.sin(a)
            if ok(px, py):
                return px, py
        r += step
    return None


def board_cut(job, s):
    """Výrez obrysu dosky do polovice hrúbky (z každej strany polovica), po vrstvách cut_step,
    pomaly (cut_feed / cut_plunge). Na môstikoch ostane spolu tab_h materiálu (z každej strany polovica)."""
    from .geometry import cut_segments
    half = float(s["pcb_thick"]) / 2.0
    tab_top = max(0.0, half - float(s.get("tab_h", 0.0)) / 2.0)
    step = max(0.02, float(s["cut_step"]))
    zs = _f(s["cnc_safe_z"])
    F, P = _f(s["cut_feed"]), _f(s["cut_plunge"])
    depths = []
    d = 0.0
    while d < half - 1e-6:
        d = min(half, d + step)
        depths.append(d)
    out = ["; vyrez obrysu – do %s mm (polovica hrubky %s), %d vrstiev, mostiky %d" % (
        _f(half), _f(s["pcb_thick"]), len(depths), sum(len(t) for _, t in job.cut))]
    for ring, tabs in job.cut:
        pts = cut_segments(ring, tabs)
        out.append("G0 X%s Y%s" % (_f(pts[0][0][0]), _f(pts[0][0][1])))
        out.append("G0 Z0.5")
        z_now = None
        for d in depths:
            zt = -min(d, tab_top)
            zf = -d
            # štart vrstvy: začiatok krúžku nie je v môstiku (môstiky sú posunuté o pol rozostupu)
            out.append("G1 Z%s F%s" % (_f(zf), P))
            z_now = zf
            for p, intab in pts[1:]:
                z = zt if intab else zf
                if z != z_now:                 # zmena výšky (môstik) v aktuálnom bode, potom ďalej
                    out.append("G1 Z%s F%s" % (_f(z), P))
                    z_now = z
                out.append("G1 X%s Y%s F%s" % (_f(p[0]), _f(p[1]), F))
        out.append("G0 Z%s" % zs)
    return out


# ================= Zarovnanie pracovného stola (frézovanie roviny) =================
FACE_ALU = {"face_tool": 3.175, "face_step": 40.0, "face_feed": 150.0, "face_plunge": 20.0,
            "face_doc": 0.05, "face_total": 0.0, "face_rpm": 12000}
FACE_MDF = {"face_tool": 3.175, "face_step": 50.0, "face_feed": 600.0, "face_plunge": 100.0,
            "face_doc": 0.3, "face_total": 0.5, "face_rpm": 12000}


def mesh_z_vec(mesh, mx, my):
    """mesh_z pre pole X (numpy) a jedno Y – rovnaká bilineárna interpolácia, okraj = posledná hodnota."""
    nx, ny = mesh["nx"], mesh["ny"]
    z = np.asarray(mesh["z"], dtype=float).reshape(ny, nx)
    mx = np.asarray(mx, dtype=float)
    fx = np.zeros_like(mx) if nx < 2 else np.clip((mx - mesh["x0"]) / mesh["dx"], 0.0, nx - 1.0)
    fy = 0.0 if ny < 2 else min(max((my - mesh["y0"]) / mesh["dy"], 0.0), ny - 1.0)
    i = np.minimum(fx.astype(int), max(0, nx - 2))
    j = min(int(fy), max(0, ny - 2))
    tx = fx - i if nx >= 2 else np.zeros_like(mx)
    ty = fy - j if ny >= 2 else 0.0
    i1 = np.minimum(i + 1, nx - 1)
    j1 = min(j + 1, ny - 1)
    return (z[j, i] * (1 - tx) * (1 - ty) + z[j, i1] * tx * (1 - ty) +
            z[j1, i] * (1 - tx) * ty + z[j1, i1] * tx * ty)


def face_levels(top, bottom, doc):
    """Hĺbky vrstiev od top nadol po krokoch doc, posledná presne bottom."""
    doc = max(0.005, float(doc))
    out, z = [], top
    while z - doc > bottom + 1e-6:
        z -= doc
        out.append(round(z, 4))
    out.append(round(bottom, 4))
    return out


def face_job(area, s, top, bottom, surf=None, sample=1.0):
    """Frézovanie roviny stola: riadky v X (cikcak), vrstvy po face_doc od top po bottom.
    area = (x0, y0, šírka, výška) – dráha stredu frézy v pracovných súradniciach.
    surf(xs, y) → výšky povrchu voči Z0 (numpy); s ním sa reže len tam, kde je ešte materiál."""
    x0, y0, w, h = [float(v) for v in area]
    x1, y1 = x0 + w, y0 + h
    d = float(s["face_tool"])
    r = d / 2.0
    step = max(0.05, d * float(s["face_step"]) / 100.0)
    F, P = _f(s["face_feed"]), _f(s["face_plunge"])
    zs = top + max(1.0, float(s["cnc_safe_z"]))
    lift = top + 0.5
    ys = []
    y = y0
    while y < y1 - 1e-6:
        ys.append(y)
        y += step
    ys.append(y1)
    xs = np.arange(x0, x1 + sample * 0.5, sample)
    if xs[-1] < x1:
        xs = np.append(xs, x1)
    g = ["G21 G90 G94", "G0 Z%s" % _f(zs), "M3 S%d" % int(s["face_rpm"]), "G4 P%s" % _f(s["cnc_dwell"])]
    levels = face_levels(top, bottom, s["face_doc"])
    for li, zl in enumerate(levels):
        g.append("; vrstva %d/%d Z%s" % (li + 1, len(levels), _f(zl)))
        for ri, yy in enumerate(ys):
            if surf is None:
                ivs = [(x0, x1)]
            else:
                hz = np.maximum.reduce([surf(xs, yy + dy) for dy in (-r, 0.0, r)])
                mask = hz > zl + 0.002
                ivs = []
                k = 0
                n = len(xs)
                while k < n:
                    if mask[k]:
                        a = k
                        while k < n and mask[k]:
                            k += 1
                        ivs.append((max(x0, xs[a] - r - sample), min(x1, xs[k - 1] + r + sample)))
                    k += 1
                merged = []
                for a, b in ivs:
                    if merged and a <= merged[-1][1] + d:
                        merged[-1] = (merged[-1][0], max(merged[-1][1], b))
                    else:
                        merged.append((a, b))
                ivs = merged
            if ri % 2:
                ivs = [(b, a) for a, b in reversed(ivs)]
            for a, b in ivs:
                g += ["G0 Z%s" % _f(lift), "G0 X%s Y%s" % (_f(a), _f(yy)),
                      "G1 Z%s F%s" % (_f(zl), P), "G1 X%s F%s" % (_f(b), F)]
        g.append("G0 Z%s" % _f(lift))
    g += ["G0 Z%s" % _f(zs), "M5", "G0 X0 Y0"]
    return g


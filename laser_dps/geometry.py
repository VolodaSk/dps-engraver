# DPS Engraver – doplnok do KiCadu (laser / CNC gravírovanie DPS)
# Copyright (C) 2026 Vladimír Zibura <vladimir.zibura@gmail.com>
# SPDX-License-Identifier: GPL-3.0-or-later
#
# Tento program je slobodný softvér: môžete ho šíriť a/alebo upravovať podľa
# GNU General Public License verzie 3 alebo (podľa vašej voľby) neskoršej,
# ako ju vydala Free Software Foundation. Program je šírený BEZ AKEJKOĽVEK
# ZÁRUKY. Podrobnosti v súbore LICENSE.
"""Čistá geometria (bez KiCadu): z polygónov dosky a medi spraví dráhy pre laser.

Súradnice sú v mm, os Y smeruje hore (ako v GRBL, nula vľavo dole).
Polygón = zoznam krúžkov, krúžok = numpy pole (N, 2). Diery v polygóne sú
ďalšie krúžky – vyhodnocuje sa pravidlom even-odd, takže na poradí nezáleží.
"""
import math
import numpy as np


class Job:
    """Všetko, čo treba vypáliť, už v súradniciach stroja."""

    def __init__(self):
        self.raster = []      # zoznam (y, [(x0, x1), ...]) – riadky výplne
        self.outlines = []    # zoznam numpy polí (N, 2) – obtiahnutie medi
        self.contours = []    # úsporný režim: linky okolo spojov (N, 2)
        self.edges = []       # obrys dosky (označenie okraja)
        self.pads = []        # plôšky: [[krúžky jednej plôšky], ...] (výber, „Rám plôšky“)
        self.drawn = []       # ručne nakreslené linky (výkon/rýchlosť obtiahnutia)
        self.step = 0.1       # rozostup riadkov výplne (aj pre ručne kreslenú výplň)
        self.blank = None     # (0, 0, šírka, výška) kusu DPS, ak je zapnutý polotovar
        self.groups = []      # úsporný režim „po spojoch“: [[čiary jedného spoja zvnútra von], ...]
        self.bounds = (0.0, 0.0, 0.0, 0.0)  # xmin, ymin, xmax, ymax dosky
        self.cut = []         # CNC výrez obrysu: [(krúžok (N, 2) uzavretý, [(s0, s1) úseky môstikov po dĺžke]), ...]
        self.holes = []       # všetky otvory (x, y, priemer) v súradniciach úlohy (CNC: naznačenie dier)
        self.reg = []         # CNC strana F: referenčné diery [(x, y), (x, y)] – vŕtajú sa ako prvé


def _edges(rings):
    segs = []
    for r in rings:
        r = np.asarray(r, dtype=float)
        if len(r) < 3:
            continue
        a = r
        b = np.roll(r, -1, axis=0)
        segs.append(np.hstack([a, b]))
    if not segs:
        return np.zeros((0, 4))
    return np.vstack(segs)


def _crossings(edges, y):
    """X súradnice priesečníkov vodorovnej priamky y s hranami (zoradené)."""
    if len(edges) == 0:
        return np.zeros(0)
    y0, y1 = edges[:, 1], edges[:, 3]
    m = (y0 <= y) != (y1 <= y)          # polootvorený interval – žiadne dvojité body
    e = edges[m]
    t = (y - e[:, 1]) / (e[:, 3] - e[:, 1])
    return np.sort(e[:, 0] + t * (e[:, 2] - e[:, 0]))


def _pairs(xs):
    return [(xs[i], xs[i + 1]) for i in range(0, len(xs) - 1, 2)]


def _subtract(a, b):
    """Intervaly a mínus intervaly b (oba zoradené, neprekrývajúce sa)."""
    out = []
    for s, e in a:
        cur = s
        for bs, be in b:
            if be <= cur or bs >= e:
                continue
            if bs > cur:
                out.append((cur, bs))
            cur = max(cur, be)
            if cur >= e:
                break
        if cur < e:
            out.append((cur, e))
    return out


def _union(iv):
    iv = sorted(iv)
    out = []
    for s, e in iv:
        if out and s <= out[-1][1]:
            out[-1] = (out[-1][0], max(out[-1][1], e))
        else:
            out.append((s, e))
    return out


def _inside(pts, edges):
    """Even-odd test bodov (N, 2) voči hranám."""
    if len(edges) == 0:
        return np.zeros(len(pts), bool)
    x, y = pts[:, 0:1], pts[:, 1:2]
    x0, y0, x1, y1 = (edges[:, i][None, :] for i in range(4))
    m = (y0 <= y) != (y1 <= y)
    with np.errstate(divide="ignore", invalid="ignore"):
        xc = x0 + (y - y0) / (y1 - y0) * (x1 - x0)
    return (np.sum(m & (xc > x), axis=1) % 2) == 1


def _clip_ring(r, board_edges):
    """Rozdelí uzavretú lomenú čiaru na časti vnútri dosky (presah max. ~0,25 mm)."""
    ins = _inside(r, board_edges)
    if ins.all():
        return [r]
    # dlhé úsečky zahusti, aby sa dali orezať na okraji dosky
    d = np.hypot(*np.diff(r, axis=0).T)
    n = np.maximum(1, np.ceil(d / 0.25).astype(int))
    if n.max() > 1:
        t = [np.arange(k) / k for k in n]
        r = np.vstack([r[i] + np.outer(t[i], r[i + 1] - r[i]) for i in range(len(n))] + [r[-1:]])
    ins = _inside(r, board_edges)
    if ins.all():
        return [r]
    keep = ins[:-1] | ins[1:]           # úsečka sa ponechá, ak aspoň jeden koniec je vnútri
    out, start = [], None
    for i, k in enumerate(keep):
        if k and start is None:
            start = i
        if not k and start is not None:
            out.append(r[start:i + 1])
            start = None
    if start is not None:
        out.append(r[start:])
    return [p for p in out if len(p) >= 2]


def _intersect(a, b):
    """Prienik dvoch zoznamov zoradených neprekrývajúcich sa intervalov."""
    out, i, j = [], 0, 0
    while i < len(a) and j < len(b):
        s, e = max(a[i][0], b[j][0]), min(a[i][1], b[j][1])
        if s < e:
            out.append((s, e))
        if a[i][1] < b[j][1]:
            i += 1
        else:
            j += 1
    return out


def transform(rings, mirror, cx):
    """KiCad (Y dole) -> stroj (Y hore); pri spodnej vrstve zrkadlí okolo stredu cx."""
    out = []
    for r in rings:
        r = np.asarray(r, dtype=float).copy()
        r[:, 1] = -r[:, 1]
        if mirror:
            r[:, 0] = 2 * cx - r[:, 0]
        out.append(r)
    return out


def build_job(board_rings, copper_rings, drills, s, contours=(), pads=()):
    """board_rings / copper_rings: krúžky v mm (už v osiach stroja, pred posunom).
    drills: zoznam (x, y, priemer) otvorov. s: slovník nastavení (viď settings.py).
    """
    allpts = np.vstack(board_rings)
    xmin, ymin = allpts.min(axis=0)
    xmax, ymax = allpts.max(axis=0)
    dx = s["offset_x"] - xmin
    dy = s["offset_y"] - ymin
    if s.get("blank_on") and s.get("_mirrored"):
        # kus otočený zľava doprava a priložený k tomu istému dorazu:
        # doska je teraz posun X od PRAVÉHO okraja kusu
        dx = s["blank_w"] - s["offset_x"] - (xmax - xmin) - xmin
    sh = np.array([dx, dy])
    board_rings = [np.asarray(r) + sh for r in board_rings]
    copper_rings = [np.asarray(r) + sh for r in copper_rings]
    drills0 = list(drills)
    # otvor: (x, y, priemer) – značka nie je nikdy väčšia ako samotný otvor
    drills = [(x + dx, y + dy, min(s["drill_mark"], dia) / 2.0) for x, y, dia in drills]

    job = Job()
    job.step = s["line_step"]
    job.bounds = (xmin + dx, ymin + dy, xmax + dx, ymax + dy)
    job.holes = [(x + dx, y + dy, dia) for x, y, dia in drills0]
    if s.get("blank_on"):
        job.blank = (0.0, 0.0, float(s["blank_w"]), float(s["blank_h"]))
    be = _edges(board_rings)
    ce = _edges(copper_rings)
    drill_r = s["drill_mark"] / 2.0
    drills = [h for h in drills if h[2] > 0] if drill_r > 0 else []

    job.pads = [[np.asarray(r, float) + sh for r in p if len(r) >= 3] for p in pads]
    mask = bool(s.get("_mask"))
    if not mask:
        # aj spoje a plochy medi (ostrovy) – výber pre „Opraviť plôšku“ a „Rám plôšky“;
        # plôšky súčiastok sú menšie, takže pri kliknutí na plôšku vyhrá plôška
        job.pads += [[np.asarray(r, float)] for r in copper_rings if len(r) >= 3]
    if mask:
        drills = []                     # maska: otvory sa neoznačujú
        drill_r = 0
    if (s["fill"] and not s.get("iso_mode")) or mask:
        step = s["line_step"]
        y = job.bounds[1] + step / 2
        min_len = 0.02
        while y < job.bounds[3]:
            inside = _pairs(_crossings(be, y))
            copper = _pairs(_crossings(ce, y))
            if drill_r > 0 and copper:
                holes = []
                for hx, hy, hr in drills:
                    d = abs(hy - y)
                    if d < hr:
                        w = math.sqrt(hr * hr - d * d)
                        holes.append((hx - w, hx + w))
                if holes:
                    copper = _subtract(copper, _union(holes))
            burn = _intersect(inside, copper) if mask else _subtract(inside, copper)
            burn = [iv for iv in burn if iv[1] - iv[0] > min_len]
            if burn:
                job.raster.append((y, burn))
            y += step

    if s.get("iso_mode") and contours:
        # úsporný režim: linky okolo spojov, len časti vnútri dosky
        for rings in contours:
            for r in rings:
                r = np.asarray(r, dtype=float) + sh
                if len(r) >= 3:
                    job.contours.extend(_clip_ring(np.vstack([r, r[:1]]), be))

    if s.get("edge_mark"):
        for r in board_rings:
            if len(r) >= 3:
                job.edges.append(np.vstack([r, r[:1]]))
    if s.get("corner_marks"):
        # L v každom rohu obdĺžnika dosky, tesne von. B.Cu sa zrkadlí okolo stredu dosky,
        # takže rohy (a značky) sú na F.Cu aj B.Cu na rovnakom mieste.
        job.edges.extend(corner_marks(job.bounds, s["mark_gap"], s["mark_len"]))

    if s.get("cnc_cut"):
        job.cut = cut_paths(board_rings, float(s.get("_cut_r", 0.0)), int(s.get("tab_n", 0)),
                            float(s.get("tab_w", 0.0)), bool(s.get("_mirrored")))

    if s["outline"]:
        for r in copper_rings:
            if len(r) >= 3:
                job.outlines.append(np.vstack([r, r[:1]]))
        if drill_r > 0:
            for hx, hy, hr in drills:
                a = np.linspace(0, 2 * math.pi, 24)
                job.outlines.append(np.column_stack([hx + hr * np.cos(a), hy + hr * np.sin(a)]))
    # menej, dlhších úsečiek = plynulý pohyb bez zasekávania (presnosť 0,025 mm = štvrtina stopy lúča)
    job.outlines = [_simplify_ring(r) for r in job.outlines]
    job.contours = [_simplify_ring(r) for r in job.contours]
    if s.get("iso_mode") and s.get("iso_group", True) and contours:
        job.groups = [[_simplify_ring(r) for r in g] for g in _group_by_trace(job, contours, sh, be)]
    return job


def simplify(p, eps=0.025):
    """Ramer–Douglas–Peucker: zjednoduší lomenú čiaru s odchýlkou max. eps mm.
    KiCad delí oblúky na úsečky ~0,1 mm – cez WiFi GRBL nestíha, laser sa zasekáva/bliká."""
    p = np.asarray(p, float)
    n = len(p)
    if n < 4:
        return p
    keep = np.zeros(n, bool)
    keep[0] = keep[-1] = True
    stack = [(0, n - 1)]
    while stack:
        a, b = stack.pop()
        if b - a < 2:
            continue
        seg = p[b] - p[a]
        L = np.hypot(*seg)
        q = p[a + 1:b] - p[a]
        if L < 1e-9:
            d = np.hypot(q[:, 0], q[:, 1])
        else:
            d = np.abs(seg[0] * q[:, 1] - seg[1] * q[:, 0]) / L
        i = int(np.argmax(d))
        if d[i] > eps:
            m = a + 1 + i
            keep[m] = True
            stack.append((a, m))
            stack.append((m, b))
    return p[keep]


def _simplify_ring(r, eps=0.025):
    """Uzavretý krúžok: rozdeľ na dve polovice, aby RDP nemal začiatok = koniec."""
    r = np.asarray(r, float)
    if len(r) < 8:
        return r
    h = len(r) // 2
    a = simplify(r[:h + 1], eps)
    b = simplify(r[h:], eps)
    return np.vstack([a, b[1:]])


def _erase_poly(p, C):
    """Z lomenej čiary odstráni časti vnútri kruhov C (M×3: x, y, r). Vráti zoznam kúskov."""
    p = np.asarray(p, float)
    if len(p) < 2 or not len(C):
        return [p]
    x0, y0 = p.min(axis=0)
    x1, y1 = p.max(axis=0)
    m = (C[:, 0] + C[:, 2] >= x0) & (C[:, 0] - C[:, 2] <= x1) & \
        (C[:, 1] + C[:, 2] >= y0) & (C[:, 1] - C[:, 2] <= y1)
    if not m.any():
        return [p]
    C = C[m]
    # zahustiť, aby sa dalo rezať na okraji gumy
    st = max(0.01, C[:, 2].min() / 3)
    d = np.hypot(*np.diff(p, axis=0).T)
    n = np.maximum(1, np.ceil(d / st).astype(int))
    if n.max() > 1:
        t = [np.arange(k) / k for k in n]
        p = np.vstack([p[i] + np.outer(t[i], p[i + 1] - p[i]) for i in range(len(n))] + [p[-1:]])
    dx = p[:, 0:1] - C[None, :, 0]
    dy = p[:, 1:2] - C[None, :, 1]
    gone = np.any(dx * dx + dy * dy < (C[None, :, 2] ** 2), axis=1)
    out, start = [], None
    for i, g in enumerate(gone):
        if not g and start is None:
            start = i
        if g and start is not None:
            out.append(p[start:i])
            start = None
    if start is not None:
        out.append(p[start:])
    return [simplify(q) for q in out if len(q) >= 2]


def fill_job(job, circles):
    """Ručná výplň: pridá do riadkovej výplne kruhy [(x, y, r), ...] (rovnaká mriežka riadkov)."""
    if not circles:
        return job
    C = np.asarray(circles, float).reshape(-1, 3)
    step = job.step
    y0 = job.bounds[1] + step / 2
    rows = {int(round((y - y0) / step)): list(segs) for y, segs in job.raster}
    for x, y, r in C:
        for k in range(int(math.ceil((y - r - y0) / step)), int(math.floor((y + r - y0) / step)) + 1):
            yy = y0 + k * step
            d = abs(yy - y)
            if d < r:
                w = math.sqrt(r * r - d * d)
                rows.setdefault(k, []).append((x - w, x + w))
    job.raster = [(y0 + k * step, _union(rows[k])) for k in sorted(rows) if rows[k]]
    return job


def shape_points(kind, p0, p1, n=96):
    """Body tvaru z dvoch bodov ťahu: seg = úsečka, rect = obdĺžnik (protiľahlé rohy),
    circle = kruh (stred, bod na obvode), ellipse = elipsa vpísaná do obdĺžnika p0–p1.
    Uzavreté tvary končia v prvom bode."""
    (x0, y0), (x1, y1) = p0, p1
    if kind == "seg":
        return np.array([[x0, y0], [x1, y1]], float)
    if kind == "rect":
        return np.array([[x0, y0], [x1, y0], [x1, y1], [x0, y1], [x0, y0]], float)
    a = np.linspace(0, 2 * np.pi, n + 1)
    if kind == "circle":
        r = math.hypot(x1 - x0, y1 - y0)
        return np.column_stack([x0 + r * np.cos(a), y0 + r * np.sin(a)])
    cx, cy, rx, ry = (x0 + x1) / 2, (y0 + y1) / 2, abs(x1 - x0) / 2, abs(y1 - y0) / 2
    return np.column_stack([cx + rx * np.cos(a), cy + ry * np.sin(a)])


def fill_poly(job, pts):
    """Ručná výplň uzavretého tvaru (mnohouholník) – riadky na mriežke výplne."""
    p = np.asarray(pts, float)
    if len(p) < 3:
        return job
    e = _edges([p])
    step = job.step
    y0 = job.bounds[1] + step / 2
    rows = {int(round((y - y0) / step)): list(segs) for y, segs in job.raster}
    for k in range(int(math.ceil((p[:, 1].min() - y0) / step)), int(math.floor((p[:, 1].max() - y0) / step)) + 1):
        iv = _pairs(_crossings(e, y0 + k * step))
        if iv:
            rows.setdefault(k, []).extend(iv)
    job.raster = [(y0 + k * step, _union(rows[k])) for k in sorted(rows) if rows[k]]
    return job


def erase_job(job, circles):
    """Gumovanie: odstráni z úlohy všetko pálenie vnútri kruhov [(x, y, r), ...] (súradnice úlohy)."""
    if not circles:
        return job
    C = np.asarray(circles, float).reshape(-1, 3)

    def polys(lst):
        out = []
        for r in lst:
            out.extend(_erase_poly(r, C))
        return out
    job.outlines = polys(job.outlines)
    job.contours = polys(job.contours)
    job.edges = polys(job.edges)
    job.drawn = polys(job.drawn)
    job.groups = [g for g in (polys(g) for g in job.groups) if g]
    if job.raster:
        rows = []
        for y, segs in job.raster:
            dy = np.abs(C[:, 1] - y)
            near = C[dy < C[:, 2]]
            if len(near):
                w = np.sqrt(near[:, 2] ** 2 - (near[:, 1] - y) ** 2)
                segs = [iv for iv in _subtract(segs, _union(list(zip(near[:, 0] - w, near[:, 0] + w))))
                        if iv[1] - iv[0] > 0.02]
            if segs:
                rows.append((y, segs))
        job.raster = rows
    return job


def pick_pad(job, x, y):
    """Index plôšky pod bodom (najmenšia, ktorá ho obsahuje), inak najbližšia do 1 mm, inak None."""
    best, best_a = None, None
    pt = np.array([[x, y]])
    for i, p in enumerate(job.pads):
        if not p:
            continue
        a = np.vstack(p)
        x0, y0 = a.min(axis=0)
        x1, y1 = a.max(axis=0)
        if not (x0 <= x <= x1 and y0 <= y <= y1):
            continue
        if _inside(pt, _edges(p))[0]:
            ar = (x1 - x0) * (y1 - y0)
            if best_a is None or ar < best_a:
                best, best_a = i, ar
    if best is not None:
        return best
    d = [np.min(np.hypot(*(np.vstack(p) - (x, y)).T)) if p else 1e9 for p in job.pads]
    if d and min(d) < 1.0:
        return int(np.argmin(d))
    return None


def corner_l(bounds, corner, gap, length):
    """L v rohu (0 = ľavý dolný, 1 = pravý dolný, 2 = pravý horný, 3 = ľavý horný):
    3 body – koniec ramena, vrchol, koniec druhého ramena."""
    x0, y0, x1, y1 = bounds
    cx, sx = (x0 - gap, 1) if corner in (0, 3) else (x1 + gap, -1)
    cy, sy = (y0 - gap, 1) if corner in (0, 1) else (y1 + gap, -1)
    return np.array([[cx, cy + sy * length], [cx, cy], [cx + sx * length, cy]], float)


def corner_marks(bounds, gap, length):
    return [corner_l(bounds, c, gap, length) for c in range(4)]


def _group_by_trace(job, contours, sh, be):
    """Zoskupí obtiahnutie + linky podľa spoja: skupinu tvorí najvonkajšia linka (krúžok)
    a všetko, čo leží vo vnútri. Poradie v skupine: zvnútra von; skupiny podľa najbližšej."""
    outer = [np.asarray(r, float) + sh for r in contours[-1] if len(r) >= 3]
    if not outer:
        return []
    bb = np.array([[r[:, 0].min(), r[:, 1].min(), r[:, 0].max(), r[:, 1].max()] for r in outer])
    area = (bb[:, 2] - bb[:, 0]) * (bb[:, 3] - bb[:, 1])
    oe = [_edges([r]) for r in outer]

    def owner(p):
        """Najmenší vonkajší krúžok, ktorý obsahuje bod p."""
        cand = np.where((bb[:, 0] <= p[0]) & (p[0] <= bb[:, 2]) & (bb[:, 1] <= p[1]) & (p[1] <= bb[:, 3]))[0]
        best = None
        for i in cand[np.argsort(area[cand])]:
            if _inside(p[None, :], oe[i])[0]:
                best = i
                break
        if best is None and len(cand):
            best = cand[np.argmin(area[cand])]
        return best

    groups = [[] for _ in outer]
    rest = []
    # úroveň 0 = obtiahnutie medi (+ značky otvorov), potom linky 1..n
    levels = [list(job.outlines)]
    for rings in contours:
        lv = []
        for r in rings:
            r = np.asarray(r, float) + sh
            if len(r) >= 3:
                lv.extend(_clip_ring(np.vstack([r, r[:1]]), be))
        levels.append(lv)
    for lv in levels:
        for r in lv:
            i = owner(r[len(r) // 2])
            (groups[i] if i is not None else rest).append(r)
    groups = [g for g in groups if g]
    if rest:
        groups.append(rest)
    # poradie skupín: vždy najbližšia k poslednej polohe (od rohu dosky)
    out, pos = [], np.array(job.bounds[:2])
    while groups:
        d = [np.min(np.hypot(*(g[0] - pos).T)) for g in groups]
        g = groups.pop(int(np.argmin(d)))
        out.append(g)
        pos = g[-1][-1]
    return out


def job_stats(job, s):
    """(dĺžka pálenia mm, odhad času v s)."""
    vmax = s.get("max_rate", 1e9)
    a = max(1.0, s.get("accel", 1e6))

    def move_time(length, feed):
        """Čas pohybu z pokoja do pokoja (lichobežníkový profil GRBL)."""
        v = min(feed, vmax) / 60.0
        if length <= 0:
            return 0.0
        if length >= v * v / a:
            return length / v + v / a
        return 2.0 * math.sqrt(length / a)

    burn = sum(e - b for _, segs in job.raster for b, e in segs)
    t = sum(move_time((segs[-1][1] - segs[0][0]) + 2 * s["overscan"], s["speed"])
            for _, segs in job.raster) * s["passes"]
    ol = 0.0
    for o in list(job.outlines) + list(job.contours) + list(job.drawn):
        d = np.hypot(*np.diff(o, axis=0).T)
        ol += float(np.sum(d))
        t += move_time(float(np.sum(d)), s["outline_speed"]) * s["outline_passes"]
    for o in job.edges:
        d = float(np.sum(np.hypot(*np.diff(o, axis=0).T)))
        ol += d
        t += move_time(d, s["edge_speed"]) * s["edge_passes"]
    return burn + ol, t


def _area(r):
    x, y = r[:, 0], r[:, 1]
    return 0.5 * float(np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y))


def offset_ring(r, d):
    """Posun krúžku o d mm von (d < 0 dnu), ostré rohy s obmedzením mitre."""
    r = np.asarray(r, float)
    if len(r) > 1 and np.allclose(r[0], r[-1]):
        r = r[:-1]
    if abs(d) < 1e-9 or len(r) < 3:
        return r
    sgn = 1.0 if _area(r) > 0 else -1.0          # CCW: normála von = (dy, -dx)
    e = np.roll(r, -1, axis=0) - r
    L = np.hypot(e[:, 0], e[:, 1])
    L[L == 0] = 1e-12
    n = np.column_stack([e[:, 1], -e[:, 0]]) / L[:, None] * sgn   # normála hrany i (r[i] → r[i+1])
    n_prev = np.roll(n, 1, axis=0)
    b = n + n_prev
    bl = np.hypot(b[:, 0], b[:, 1])
    bl[bl < 1e-9] = 1e-9
    b = b / bl[:, None]
    cos_h = np.clip(np.sum(b * n, axis=1), 0.25, 1.0)              # mitre max 4×
    return r + b * (d / cos_h)[:, None]


def _arc_at(q, pt):
    """Dĺžka po obryse q (uzavretý) k bodu najbližšiemu pt."""
    a, b = q[:-1], q[1:]
    ab = b - a
    L = np.hypot(ab[:, 0], ab[:, 1])
    u = np.clip(np.sum((pt - a) * ab, axis=1) / np.maximum(L * L, 1e-12), 0, 1)
    d = np.hypot(*(a + ab * u[:, None] - pt).T)
    i = int(np.argmin(d))
    return float(np.sum(L[:i]) + u[i] * L[i])


def cut_paths(board_rings, tool_r, tab_n, tab_w, mirrored=False):
    """Výrez dosky: vonkajší obrys posunutý von o polomer nástroja (s môstikmi),
    vnútorné výrezy posunuté do otvoru (bez môstikov).
    Môstiky sa rozmiestnia v nezrkadlenom pohľade (od ľavého dolného bodu proti smeru hodín),
    takže na F.Cu aj zrkadlenej B.Cu sú na tom istom mieste dosky."""
    rings = [np.asarray(r, float) for r in board_rings if len(r) >= 3]
    if not rings:
        return []
    outer = max(range(len(rings)), key=lambda i: abs(_area(rings[i])))
    out = []
    for i, r in enumerate(rings):
        q = offset_ring(r, tool_r if i == outer else -tool_r)
        q = np.vstack([q, q[:1]])
        tabs = []
        if i == outer and tab_n > 0 and tab_w > 0:
            total = float(np.sum(np.hypot(*np.diff(q, axis=0).T)))
            w = min(tab_w, total / tab_n * 0.5)
            cx = (q[:, 0].min() + q[:, 0].max()) / 2.0
            c = q[:-1].copy()                           # kanonický pohľad (ako F.Cu)
            if mirrored:
                c[:, 0] = 2 * cx - c[:, 0]
            if _area(c) < 0:
                c = c[::-1]
            k0 = int(np.argmin(c[:, 0] + c[:, 1]))      # ľavý dolný bod
            c = np.vstack([np.roll(c, -k0, axis=0), np.roll(c, -k0, axis=0)[:1]])
            cl = np.concatenate([[0.0], np.cumsum(np.hypot(*np.diff(c, axis=0).T))])
            for k in range(tab_n):
                sc = (k + 0.5) * cl[-1] / tab_n
                j = int(np.clip(np.searchsorted(cl, sc) - 1, 0, len(c) - 2))
                u = (sc - cl[j]) / max(cl[j + 1] - cl[j], 1e-12)
                pt = c[j] + (c[j + 1] - c[j]) * u
                if mirrored:
                    pt = np.array([2 * cx - pt[0], pt[1]])
                m = _arc_at(q, pt)
                tabs.append((m - w / 2.0, m + w / 2.0))
            # môstik cez začiatok krúžku → začni krúžok inde (posuň štart do stredu medzi môstiky)
            if any(t0 < 0 or t1 > total for t0, t1 in tabs):
                q, tabs = _restart(q, tabs, total)
        out.append((q, tabs))
    return out


def _restart(q, tabs, total):
    """Posunie začiatok uzavretého krúžku tak, aby neležal v môstiku."""
    ts = sorted(((t0 % total), (t0 % total) + (t1 - t0)) for t0, t1 in tabs)
    gaps = [(ts[k][1], ts[(k + 1) % len(ts)][0] + (total if k == len(ts) - 1 else 0)) for k in range(len(ts))]
    a, b = max(gaps, key=lambda g: g[1] - g[0])
    s0 = ((a + b) / 2.0) % total
    seg = np.hypot(*np.diff(q, axis=0).T)
    cum = np.concatenate([[0.0], np.cumsum(seg)])
    j = int(np.clip(np.searchsorted(cum, s0) - 1, 0, len(seg) - 1))
    u = (s0 - cum[j]) / max(seg[j], 1e-12)
    p = q[j] + (q[j + 1] - q[j]) * u
    body = q[:-1]
    nq = np.vstack([[p], body[j + 1:], body[:j + 1], [p]])
    nt = [(((t0 - s0) % total), ((t0 - s0) % total) + (t1 - t0)) for t0, t1 in ts]
    return nq, nt


def cut_segments(ring, tabs):
    """Rozdelí krúžok na body tak, aby hranice môstikov boli vrcholy.
    Vráti zoznam (bod, v_mostiku) – v_mostiku platí pre úsečku, ktorá do bodu vedie."""
    pts = [(ring[0], False)]
    s = 0.0
    for a, b in zip(ring[:-1], ring[1:]):
        d = float(np.hypot(*(b - a)))
        if d <= 0:
            continue
        cuts = sorted({t for t0, t1 in tabs for t in (t0, t1) if s < t < s + d})
        prev = 0.0
        for t in cuts + [s + d]:
            u = (t - s) / d
            mid = s + (prev + u) / 2.0 * d
            intab = any(t0 <= mid <= t1 for t0, t1 in tabs)
            pts.append((a + (b - a) * u, intab))
            prev = u
        s += d
    return pts


def _dist_to_segs(P, segs):
    """Najmenšia vzdialenosť bodov P (N, 2) od úsečiek segs (M, 4)."""
    out = np.full(len(P), np.inf)
    if not len(segs) or not len(P):
        return out
    a, b = segs[:, :2], segs[:, 2:]
    ab = b - a
    L2 = np.maximum(np.sum(ab * ab, axis=1), 1e-12)
    for i in range(0, len(P), 2000):
        p = P[i:i + 2000][:, None, :]
        u = np.clip(np.sum((p - a) * ab, axis=2) / L2, 0, 1)
        d = np.hypot(*(a + ab * u[..., None] - p).transpose(2, 0, 1))
        out[i:i + 2000] = d.min(axis=1)
    return out


def _densify(r, step):
    """Doplní body na dlhé úsečky (aby sa dal orezať aj dlhý rovný úsek pri plôške)."""
    out = [r[:1]]
    for p0, p1 in zip(r[:-1], r[1:]):
        n = int(np.ceil(np.hypot(*(p1 - p0)) / step))
        if n > 1:
            out.append(p0 + (p1 - p0) * (np.arange(1, n + 1) / n)[:, None])
        else:
            out.append(p1[None])
    return np.vstack(out)


def repair_job(job, pad_i, dist):
    """Úloha len s dráhami (obtiahnutie, linky, ručné čiary) do vzdialenosti dist od vybranej plôšky –
    na prefrézovanie / prepálenie jedného miesta. Dráhy sa orežú na úseky blízko plôšky."""
    j = Job()
    j.bounds, j.step = job.bounds, job.step
    if pad_i is None or pad_i >= len(job.pads) or not job.pads[pad_i]:
        return j
    segs = _edges(job.pads[pad_i])
    a = np.vstack(job.pads[pad_i])
    x0, y0 = a.min(axis=0) - dist
    x1, y1 = a.max(axis=0) + dist
    paths = [r for g in job.groups for r in g] if job.groups else list(job.outlines) + list(job.contours)
    paths += list(job.drawn)
    for r in paths:
        r = np.asarray(r, float)
        if len(r) < 2:
            continue
        if r[:, 0].max() < x0 or r[:, 0].min() > x1 or r[:, 1].max() < y0 or r[:, 1].min() > y1:
            continue
        r = _densify(r, max(0.05, dist / 2.0))
        near = _dist_to_segs(r, segs) <= dist
        if not near.any():
            continue
        # súvislé úseky blízkych bodov (s jedným bodom navyše na každú stranu, nech sa nič nevynechá)
        idx = np.flatnonzero(near)
        runs, s0, prev = [], idx[0], idx[0]
        for k in idx[1:]:
            if k != prev + 1:
                runs.append((s0, prev))
                s0 = k
            prev = k
        runs.append((s0, prev))
        for s0, s1 in runs:
            seg = r[max(0, s0 - 1):min(len(r), s1 + 2)]
            if len(seg) >= 2:
                j.outlines.append(seg)
    return j

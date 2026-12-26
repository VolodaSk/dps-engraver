# DPS Engraver – doplnok do KiCadu (laser / CNC gravírovanie DPS)
# Copyright (C) 2026 Vladimír Zibura <vladimir.zibura@gmail.com>
# SPDX-License-Identifier: GPL-3.0-or-later
#
# Tento program je slobodný softvér: môžete ho šíriť a/alebo upravovať podľa
# GNU General Public License verzie 3 alebo (podľa vašej voľby) neskoršej,
# ako ju vydala Free Software Foundation. Program je šírený BEZ AKEJKOĽVEK
# ZÁRUKY. Podrobnosti v súbore LICENSE.
"""Nápovědy (tooltipy) k nastavením – zobrazí se po najetí myší na popis nebo pole."""

TIPS = {
    # výplň (laser)
    "fill": "Laser vypálí barvu všude kolem mědi (řádek po řádku). Vylučuje se s úsporným režimem.",
    "power": "Výkon laseru při výplni (% z S max).",
    "speed": "Rychlost pohybu při výplni. GRBL ji omezí na max. rychlost stroje ($110).",
    "line_step": "Vzdálenost mezi řádky výplně. Menší = hustší a pomalejší pálení.",
    "iso_mode": "Místo plné výplně jen několik linek kolem spojů – mnohem rychlejší.",
    "iso_lines": "Kolik linek se vypálí kolem každého spoje v úsporném režimu.",
    "iso_step": "Rozteč linek v úsporném režimu.",
    "iso_group": "Každý spoj se vypálí celý (obrys + všechny linky) a pak se jde na další.",
    "passes": "Kolikrát se výplň zopakuje.",
    "overscan": "O kolik laser přejede za konec řádku, aby se rozjel/zabrzdil mimo desku.",
    "bidirectional": "Pálí řádky tam i zpět (rychlejší). Vypnuto = vždy jedním směrem.",
    # obtažení (laser)
    "outline": "Obtáhne okraj mědi linkou – čisté hrany spojů.",
    "outline_power": "Výkon laseru při obtažení a linkách.",
    "outline_speed": "Rychlost při obtažení a linkách.",
    "outline_passes": "Kolikrát se obtažení zopakuje.",
    # okraj
    "edge_mark": "Vyznačí obrys desky (Edge.Cuts) – podle toho se pak desce řeže. CNC: mělká rýha.",
    "corner_marks": "Značky L v rozích desky, stejné na F.Cu i B.Cu – pro přiložení oboustranné desky.",
    "mark_len": "Délka ramene značky L.",
    "mark_gap": "Odstup značky L od okraje desky (ven).",
    "edge_power": "Výkon laseru pro okraj a značky L.",
    "edge_speed": "Rychlost pro okraj a značky L.",
    "edge_passes": "Kolikrát se okraj a značky L zopakují.",
    # polotovar
    "blank_on": "Velký kus DPS přiložený levým dolním rohem k dorazu = pracovní nula. Posun X/Y = poloha desky na kusu.",
    "blank_w": "Šířka kusu DPS (X).",
    "blank_h": "Výška kusu DPS (Y).",
    # měď
    "compensation": "Laser: o kolik se měď zvětší (polovina stopy paprsku), aby spoje nebyly užší.",
    "drill_mark": "Laser: průměr vypálené značky uprostřed díry (0 = bez značek).",
    "offset_x": "Posun levého dolního rohu desky od pracovní nuly v X. Ruční X0 ho nastaví na 0.",
    "offset_y": "Posun levého dolního rohu desky od pracovní nuly v Y. Ruční Y0 ho nastaví na 0.",
    "mirror_bottom": "B.Cu (spodní strana) se zrcadlí – deska se otáčí.",
    # stroj
    "s_max": "Hodnota S pro 100 % výkonu laseru (GRBL $30).",
    "max_rate": "Max. rychlost stroje – jen pro odhad času (GRBL $110).",
    "accel": "Zrychlení stroje – jen pro odhad času (GRBL $120).",
    "area_x": "Pracovní plocha stroje v X – kontrola, že se deska vejde, a velikost náhledu.",
    "area_y": "Pracovní plocha stroje v Y.",
    "frame_power": "Výkon laseru při rámu (jen slabé světlo na zaměření).",
    "frame_speed": "Rychlost objíždění rámu.",
    "frame_loop": "Rám se opakuje dokola, dokud ho nezastavíš.",
    # CNC
    "cnc_tool_w": "Jak širokou drážku vyřízne V-fréza v nastavené hloubce. 20° / hrot 0,1: hloubka 0,04 ≈ 0,11 mm + házivost.",
    "cnc_lines": "Kolikrát fréza obejde měď kolem každého spoje a nožičky. 1 = jen obrys, víc = širší izolace.",
    "cnc_overlap": "O kolik se sousední drážky překrývají. Rozteč drážek = šířka × (1 − překrytí).",
    "cnc_depth": "Hloubka frézování pod povrch mědi (Z0). Měď má 0,035 mm – stačí 0,04–0,05.",
    "cnc_feed": "Rychlost pohybu frézy v materiálu. Začni pomalu (60), pak zvyšuj.",
    "cnc_plunge": "Rychlost zanoření frézy dolů do mědi.",
    "cnc_safe_z": "Výška nad mědí (Z0) pro přejezdy mezi drahami. Musí se vejít do zdvihu Z.",
    "cnc_rpm": "Otáčky vřetena (S pro M3).",
    "cnc_dwell": "Čekání po zapnutí vřetena, než se roztočí.",
    "cnc_drill_mark": "Fréza naznačí střed každé díry (důlek pro vrták). Díry se nevrtají.",
    "cnc_drill_depth": "Hloubka důlku uprostřed díry.",
    "cnc_cut": "Na konci Startu vyfrézuje obrys z Edge.Cuts do poloviny tloušťky DPS. Udělej to na F i na B – drážky se uprostřed potkají a deska drží jen za můstky.",
    "pcb_thick": "Tloušťka DPS. Z každé strany se frézuje do poloviny.",
    "cut_step": "O kolik se nástroj zanoří na jeden průjezd obrysu. Malé = šetrné k vrtáku.",
    "cut_feed": "Posuv při výřezu obrysu – pomalu, aby se nástroj nezlomil.",
    "cut_plunge": "Rychlost zanoření při výřezu a na můstcích.",
    "tab_n": "Počet můstků rovnoměrně po obvodu (0 = bez můstků). Na F i B jsou na stejném místě.",
    "tab_w": "Délka můstku podél obrysu.",
    "tab_h": "Kolik materiálu v můstku zůstane celkem (z každé strany se nechá polovina).",
    "cnc_edge_depth": "Hloubka rýhy obrysu desky a značek L (když jsou zapnuté).",
    "cnc_probe_h": "Tloušťka sondy (destičky) pod frézou. 0 = krokosvorka přímo na fréze, dotyk na měď.",
    "travel_z": "Zdvih osy Z stroje (FluidNC max_travel_mm). Nahoře je 0, dole −zdvih. Sonda a kontrola Z podle něj.",
    "al_use": "Při Startu přepočítá hloubku podle změřené mapy výšek (autolevel).",
    "al_nx": "Kolik bodů změří autolevel ve směru X.",
    "al_ny": "Kolik bodů změří autolevel ve směru Y.",
    "al_margin": "Odstup měřicích bodů od okraje desky.",
    "al_clear": "Výška nad Z0 při přejezdu mezi měřicími body.",
    "al_feed": "Rychlost sondy dolů při měření bodu.",
    "al_depth": "Jak nejníž pod Z0 smí sonda sjet. Když se nedotkne, měření skončí chybou.",
    "reg_on": "Oboustranná deska: 2 referenční díry mimo desku (vlevo dole a vpravo nahoře). Strana B se podle nich zarovná.",
    "reg_gap": "Jak daleko od rohů desky budou referenční díry (musí být na polotovaru).",
    "reg_depth": "Hloubka vrtání referenčních děr i děr pro součástky – skrz desku (1,5 mm) a kousek do podložky.",
    'face_alu': 'Zapnuto = hliníkový stůl: Mapa stolu sondou a frézuje se jen tam, kde je ještě materiál. Vypnuto = obětní podložka (MDF, PVC): bez mapy, celá plocha do zadané hloubky. Přepnutí nastaví doporučené hodnoty.',
    'face_step': 'Vzdálenost sousedních drah v % průměru frézy (40 % = krok 1,27 mm u Ø3,175). Menší = hladší povrch, delší čas.',
    'face_doc': 'Hloubka jedné vrstvy. Hliník 0,03–0,05 mm (slabý stroj), MDF/PVC 0,2–0,3 mm.',
    'face_total': 'Kolik se celkem odebere. Hliník: 0 = z mapy stolu (rozdíl výšek + 0,02 mm). Podložka: např. 0,5 mm (víc, když je křivá).',
    "drill_groups": "Díry se vrtají po skupinách podle průměru – průvodce před každým dalším průměrem vyzve k výměně vrtáku a nové sondě Z. Vypnuto = všechny díry jedním vrtákem.",
    "file_run": "Start nahraje úlohu do stroje (FluidNC přes WiFi: SD karta, jinak vnitřní paměť) a spustí ji tam – výpadek spojení s PC frézování nezastaví. Když to stroj neumí nebo se soubor nevejde, posílá se po řádcích jako dřív.",
}


def tip(key):
    """Nápoveda v aktuálnom jazyku doplnku (čeština z TIPS, ostatné z tips_tr)."""
    from . import i18n, tips_tr
    lang = i18n.LANG
    if lang == "cs":
        return TIPS.get(key, "")
    order = ("sk", "en", "de", "pl", "ru", "hu")
    tr = tips_tr.TR.get(key)
    if tr and lang in order:
        return tr[order.index(lang)]
    return (tr[1] if tr and lang != "sk" else (tr[0] if tr else TIPS.get(key, "")))

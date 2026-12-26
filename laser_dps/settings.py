# DPS Engraver – doplnok do KiCadu (laser / CNC gravírovanie DPS)
# Copyright (C) 2026 Vladimír Zibura <vladimir.zibura@gmail.com>
# SPDX-License-Identifier: GPL-3.0-or-later
#
# Tento program je slobodný softvér: môžete ho šíriť a/alebo upravovať podľa
# GNU General Public License verzie 3 alebo (podľa vašej voľby) neskoršej,
# ako ju vydala Free Software Foundation. Program je šírený BEZ AKEJKOĽVEK
# ZÁRUKY. Podrobnosti v súbore LICENSE.
"""Nastavenia a predvoľby – ukladajú sa do laser_dps_settings.json vedľa doplnku."""
import json
import os

PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "laser_dps_settings.json")

DEFAULTS = {
    # stroj
    "area_x": 170.0,
    "area_y": 140.0,
    "s_max": 1000,          # GRBL $30
    "max_rate": 4000.0,     # mm/min – GRBL $110/$111 (vyčítané z lasera 22. 11. 2026)
    "accel": 150.0,         # mm/s² – GRBL $120/$121
    "travel_x": 200.0,      # mm – dráha stroja GRBL $130 (po $H je MPos -dráha..0)
    "travel_y": 200.0,      # mm – GRBL $131
    "travel_z": 10.0,       # mm – zdvih Z (FluidNC /axes/z/max_travel_mm; Z hore = MPos 0, dole -zdvih)
    "port": "",                 # adresa stroja (IP:port alebo COM) – prázdne = pri štarte ponúkne hľadanie v sieti
    "baud": 115200,
    "pendant": "",   # ručný ovládač CNC Pendant (IP:port), prázdne = vypnuté
    # umiestnenie
    "offset_x": 5.0,
    "offset_y": 5.0,
    "layer": "F.Cu",       # F.Cu / B.Cu
    "mask_job": False,     # úloha: False = meď (izolácia), True = maska (výplň na plôškach – kde sa spájkuje)
    "mirror_bottom": True,
    # výplň (pálenie farby okolo medi)
    "fill": True,
    "power": 85.0,         # % – LightBurn červená vrstva „výpn“
    "speed": 4000.0,       # mm/min – LightBurn má 8000, ale GRBL ($110) to aj tak obmedzí na 4000
    "line_step": 0.02,     # mm – interval
    "iso_mode": False,     # False = plná výplň okolo medi, True = úsporný režim (len linky okolo spojov)
    "iso_lines": 3,        # počet liniek okolo spojov (úsporný režim)
    "iso_step": 0.1,       # mm – rozostup liniek
    "iso_group": True,     # páliť po spojoch: obtiahnutie + všetky linky jedného spoja, potom ďalší
    "passes": 1,
    "overscan": 3.0,       # mm – M4 aj tak znižuje výkon pri rozbehu
    "bidirectional": True,
    # obtiahnutie okrajov medi
    "outline": True,
    "outline_power": 90.0,     # LightBurn čierna vrstva „linka“
    "outline_speed": 500.0,    # mm/min (LightBurn 8,33 mm/s)
    "outline_passes": 1,
    # označenie okraja dosky (obrys Edge.Cuts – kade rezať)
    "edge_mark": False,
    "edge_power": 30.0,        # % – stačí slabá značka
    "edge_speed": 1000.0,      # mm/min
    "edge_passes": 1,
    # rohové značky L (vypália sa vždy rovnako na F.Cu aj B.Cu – podľa nich sa ukladá doska)
    "corner_marks": False,
    "mark_len": 5.0,           # mm – dĺžka ramena L
    "mark_gap": 1.0,           # mm – odstup od okraja dosky (von)
    # polotovar (veľký neorezaný kus DPS priložený ľavým dolným rohom k dorazu = pracovná nula)
    "blank_on": False,
    "blank_w": 100.0,          # mm – šírka kusu (X)
    "blank_h": 80.0,           # mm – výška kusu (Y)
    # meď
    "compensation": 0.05,  # mm – o koľko sa meď zväčší (polovica stopy lúča)
    "drill_mark": 0.6,     # mm – priemer vypálenej značky otvoru, 0 = vypnuté
    # rám
    "frame_power": 1.0,    # % – slabý lúč na zameranie (0 = len posun bez lasera)
    "frame_loop": True,    # rám sa opakuje dookola, kým ho nevypneš
    "file_run": True,      # úlohu nahrať do stroja (FluidNC SD / pamäť) a spustiť tam, ak sa dá
    "fire_power": 1.0,     # % – ručne zapnutý lúč (ostrenie)
    "lang": "sk",          # jazyk rozhrania: sk en de cs pl ru hu
    "frame_speed": 3000.0,
    # pôvod úlohy: False = absolútne súradnice stroja (ako LightBurn „Absolutní souřadnice“),
    # True = ľavý dolný roh dosky na aktuálnu polohu hlavy
    "origin_current": False,
    # prepínač stroja: "laser" alebo "cnc" (CNC gravírka/frézka – FluidNC na MKS DLC32)
    "machine": "laser",
    "profiles": {},            # uložené nastavenia stroja pre každý stroj (MACHINE_KEYS)
    # CNC – izolačné frézovanie V-frézou a naznačenie dier
    "cnc_tool_w": 0.13,         # mm – šírka drážky (stopa V-frézy v danej hĺbke)
    "cnc_lines": 2,            # počet drážok okolo medi (1 = len obrys)
    "cnc_overlap": 20.0,       # % – prekrytie susedných drážok
    "cnc_depth": 0.04,         # mm – hĺbka izolácie (meď 35 µm + rezerva)
    "cnc_feed": 60.0,         # mm/min – posuv pri frézovaní
    "cnc_plunge": 20.0,        # mm/min – zanorenie
    "cnc_safe_z": 1.5,         # mm – bezpečná výška pre presuny
    "cnc_rpm": 12000,          # ot./min – S pre vreteno (M3)
    "cnc_dwell": 5.0,          # s – rozbeh vretena
    "cnc_drill_mark": True,    # naznačiť stredy dier
    "cnc_drill_depth": 0.2,    # mm – hĺbka značky diery
    "cnc_edge_depth": 0.1,    # mm – hĺbka ryhy okraja dosky / značiek L
    "cnc_probe_h": 0.0,
    # CNC – výrez obrysu Edge.Cuts: z každej strany do polovice hrúbky, pomaly (nástroj je vrták)
    "cnc_cut": False,
    "pcb_thick": 1.6,          # mm
    "cut_step": 0.1,           # mm – hĺbka na prechod
    "cut_feed": 20.0,          # mm/min
    "cut_plunge": 5.0,         # mm/min
    "tab_n": 4,                # počet môstikov
    "tab_w": 2.0,              # mm – šírka môstika
    "tab_h": 0.5,              # mm – celková hrúbka materiálu v môstiku (z každej strany polovica)
    # autolevel – mapa výšok medi (mesh) zo sondy, ukladá sa v strojových súradniciach
    "al_use": True,            # pri štarte prepočítať Z podľa meshu
    "al_nx": 5,                # bodov v X
    "al_ny": 4,                # bodov v Y
    "al_margin": 1.0,          # mm – odstup bodov od okraja DPS
    "al_clear": 1.0,           # mm – výška nad Z0 pri presune medzi bodmi
    "al_feed": 30.0,           # mm/min – rýchlosť sondy
    "al_depth": 1.5,           # mm – najďalej pod Z0 (inak chyba sondy)
    "al_seg": 1.0,             # mm – dĺžka úsečiek pri prepočte Z
    "al_mesh": None,
    "last_zero": {},          # {stroj: {x, y, z, ang, time, name, layer}} – nula vo strojových súradniciach pri poslednom Štarte
    "cnc_init": 0,
    # oboustranná DPS – 2 referenčné diery mimo dosky, zarovnanie strany B podľa nich
    "reg_on": False,
    "reg_gap": 3.0,            # mm – diery tak ďaleko od rohov dosky (vľavo dole, vpravo hore)
    "reg_depth": 1.8,          # mm – hĺbka vŕtania ref. dier aj dier súčiastok (doska 1,5 mm + rezerva)
    "drill_groups": False,     # vŕtať diery po priemeroch s výmenou vrtáku (inak jeden vrták na všetky)
    "cnc_plan": None,
    # zarovnanie pracovného stola (frézovanie roviny); plocha = dráha stredu frézy od pracovnej nuly
    "face_alu": True,          # True = hliníkový stôl (mapa sondou, reže len kde je materiál), False = obetná podložka
    "face_x": 0.0, "face_y": 0.0, "face_w": 120.0, "face_h": 100.0,
    "face_tool": 3.175, "face_step": 40.0, "face_feed": 150.0, "face_plunge": 20.0,
    "face_doc": 0.05, "face_total": 0.0, "face_rpm": 12000, "face_grid": 20.0,
    "face_map": None,          # mapa stola (strojové súradnice, formát ako al_mesh)          # plán sprievodcu: [[id kroku, zapnutý], ...]; None = východzí plán
    "reg_data": None,          # {"a": [x, y], "b": [x, y], "bounds": [...]} – strana F
    "reg_align": None,         # {"m1", "m2", "ang", "t", "err"} – strana B (strojové súradnice)             # verzia jednorazového nastavenia štartovacích hodnôt CNC           # {"nx","ny","x0","y0","dx","dy","z":[...] } strojové súradnice        # mm – hrúbka sondy (0 = krokosvorka na fréze, kontakt priamo na meď)
}

# nastavenia, ktoré patria stroju (pri prepnutí Laser ↔ CNC sa vymenia)
MACHINE_KEYS = ("port", "area_x", "area_y", "travel_x", "travel_y", "max_rate", "accel", "s_max",
                "frame_speed", "travel_z")
MACHINE_DEFAULTS = {
    "laser": {k: DEFAULTS[k] for k in MACHINE_KEYS},
    # CNC: FluidNC v4.1.1, IP 192.168.0.91 (Telnet 23), zdvih X 240 / Y 170, T8/8 400 krokov/mm
    "cnc": {"port": "", "area_x": 240.0, "area_y": 170.0, "travel_x": 240.0, "travel_y": 170.0, "travel_z": 10.0,
            "max_rate": 1000.0, "accel": 100.0, "s_max": 12000, "frame_speed": 1000.0},
}


def switch_machine(s, new):
    """Uloží nastavenia aktuálneho stroja a načíta nastavenia nového."""
    old = s.get("machine", "laser")
    prof = dict(s.get("profiles") or {})
    prof[old] = {k: s[k] for k in MACHINE_KEYS}
    s.update(MACHINE_DEFAULTS.get(new, {}))
    s.update(prof.get(new, {}))
    s["profiles"] = prof
    s["machine"] = new

PRESETS = {
    # prevzaté z tvojich LightBurn projektov (zasuvka.lbrn2, hlidani oleje.lbrn2)
    "LightBurn – zásuvka (výplň 85 %, 0,02)": {
        "power": 85.0, "speed": 4000.0, "line_step": 0.02, "passes": 1,
        "outline_power": 90.0, "outline_speed": 500.0, "outline_passes": 1},
    "LightBurn – hlídání oleje (výplň 75 %, 0,04)": {
        "power": 75.0, "speed": 4000.0, "line_step": 0.04, "passes": 1,
        "outline_power": 90.0, "outline_speed": 500.0, "outline_passes": 1},
}

CNC_START = {k: DEFAULTS[k] for k in (
    "cnc_rpm", "cnc_feed", "cnc_plunge", "cnc_depth", "cnc_tool_w", "cnc_lines", "cnc_overlap", "cnc_safe_z",
    "cnc_dwell", "cnc_drill_depth", "cnc_edge_depth", "al_nx", "al_ny", "al_feed", "al_clear", "al_depth")}


def load():
    s = dict(DEFAULTS)
    presets = dict(PRESETS)
    try:
        with open(PATH, encoding="utf-8") as f:
            data = json.load(f)
        saved = data.get("settings", {})
        s.update({k: v for k, v in saved.items() if k in DEFAULTS})
        if "frame_loop" not in saved:
            s["frame_power"] = DEFAULTS["frame_power"]   # v1.18: rám už nie je bez lúča (1 %)
        if int(saved.get("cnc_init", 0) or 0) < 1:
            # v1.50: jednorazovo opatrné štartovacie hodnoty CNC (V-fréza 30° / 0,1 mm, 12 000 ot./min, FR4)
            s.update(CNC_START)
            s["cnc_init"] = 1
        if int(s.get("cnc_init", 0) or 0) < 2:
            # v1.51: V-fréza 20° / hrot 0,1 mm – plytšie a užšia drážka
            s["cnc_depth"], s["cnc_tool_w"] = 0.04, 0.13
            s["cnc_init"] = 2
        presets.update(data.get("presets", {}))
    except (OSError, ValueError):
        pass
    return s, presets


def save(s, presets):
    user = {k: v for k, v in presets.items() if k not in PRESETS or PRESETS[k] != v}
    try:
        with open(PATH, "w", encoding="utf-8") as f:
            json.dump({"settings": s, "presets": user}, f, ensure_ascii=False, indent=2)
    except OSError:
        pass

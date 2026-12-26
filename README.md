# DPS Engraver

KiCad plugin (PCB Editor, KiCad 9 / 10) for making PCBs at home with a **diode laser (GRBL)** or a **small CNC engraver (FluidNC/GRBL)** – straight from KiCad, no CAM software needed.

![icon](pcm/icon.png)

## Features
- **Laser:** burns the paint/mask around the copper (full fill or fast "economy" isolation lines), traces outlines, marks hole centres, board edge and L corner marks, F.Mask/B.Mask for solder-mask opening.
- **CNC:** isolation milling with a V-bit (number of passes, overlap, depth), hole centre marks, **board outline cut** to half thickness from each side **with tabs**.
- **Double-sided boards** without a fixture: 2 reference holes, alignment of side B (rotation + offset) and a step-by-step wizard driven by an editable **operation plan** (default: drill reference and component holes first, then mill side F, flip, mill side B).
- **Drilling** of component holes (one drill or by diameter with tool-change prompts).
- **3D simulation** of the toolpath (spindle, tool, board) with play/pause, speed steps and timeline.
- **Table / spoilboard levelling:** probe map of an aluminium table and layer-by-layer facing only where material is left, or fixed-depth facing of an MDF/PVC spoilboard.
- **Probe Z** and **autolevel** (height map, bilinear Z correction).
- Direct machine control over Wi-Fi/Telnet or COM port: jog, Home, zero, frame, start/pause/stop, live progress with time left.
- **FluidNC:** the job is uploaded to the machine (SD card or internal memory, split into parts if needed) and runs there – a lost PC connection does not stop it. **Network search** finds GRBL/FluidNC machines and the pendant.
- Saved work zero (machine coordinates) with one-click restore after a failure.
- **Result preview** with time estimate, manual edits (eraser, lines, shapes, fill), SpaceMouse support, optional CNC pendant.
- 7 languages: Slovak, Czech, English, German, Polish, Russian, Hungarian.

## Installation
KiCad → **Plugin and Content Manager** → **Install from File…** → choose `DPS_Engraver_<version>.zip` from the [releases](releases) folder (do not unzip).
The icon appears in the PCB Editor's top toolbar. Use **Search** next to the port field to find your machine on the network (or pick a COM port), then set the work area.

## Safety
Laser and CNC machines can cause injury and fire. Always wear laser safety glasses, never leave the machine running unattended. The plugin is provided **without any warranty**.

## Support & feedback
The plugin is free. If it saves you time, a voluntary donation helps a lot: **https://paypal.me/VZibura83**
Bugs and ideas: **vladimir.zibura@gmail.com** or GitHub Issues – please include the plugin version and, if possible, a screenshot or log.

## License
Copyright (C) 2026 Vladimír Zibura – **GNU GPL v3 or later** (see `LICENSE`).
Bundled pyserial 3.5 is BSD-licensed (see `THIRD_PARTY.txt`).

---

**Česky:** Doplněk do KiCadu pro výrobu DPS laserem nebo CNC frézkou. Instalace: Správce pluginů a obsahu → Instalovat ze souboru. Doplněk je zdarma – budu rád za každý dar (https://paypal.me/VZibura83) i za nahlášení chyby nebo námět (vladimir.zibura@gmail.com).

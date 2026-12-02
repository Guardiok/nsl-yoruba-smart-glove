# Hardware resources

## Included original design files

- `kicad/finalYearProject.kicad_sch`: the supplied full schematic, preserved byte-for-byte.
- `kicad/finalYearProject.kicad_pro`: the corresponding project settings, preserved byte-for-byte.

The schematic declares KiCad10.0 and contains embedded symbol definitions, including custom module symbols. Open it with a compatible KiCad version. Custom footprint libraries referenced by those symbols were not supplied here; this is not a fabrication-ready PCB package.

The source archive's78-byte `.kicad_pcb` contained no routed board and is not presented as a completed PCB. Editor locks, local settings, backup ZIPs and `.history/.git` were excluded.

## Design versus current firmware

The original schematic documents the **principal flex–IMU design**. It predates the current externalGPIO14 manual-control configuration and the reported separate-audio-supply setup. It is a design reference, **not an instruction to replace the established isolation with a single-supply arrangement**. No redraw or new electrical validation is implied.

Current runtime interfaces from the uploaded source:

| Function | ESP32 pin / configuration |
|---|---|
| IMU/OLED SDA | GPIO21 |
| IMU/OLED SCL | GPIO22; I²C100 kHz |
| Capture / low-level wake | External normally-open GPIO14-to-logic-GND button; pull-up |
| Reset | EN |
| DFPlayer UART RX | ESP32 GPIO16 ← DFPlayer TX |
| DFPlayer UART TX | ESP32 GPIO17 → DFPlayer RX |
| Speaker | DFPlayer SPK1 and SPK2; existing16 Ω/0.5 W unit |

The intended five flex divider allocations were GPIO32/33/34/35/36. They are not acquired by this IMU-only model. GPIO0/BOOT remains the board's programming strap; it is not the configured runtime capture pin.

## Supply and acoustic cautions

Preserve the established **separate logic/audio supplies and USB/LDO isolation**, including confirmed signal-reference arrangements and any existing series protection. Do not bridge power rails based on this README. Turn power off before changing connections.

For USB upload, isolate/disconnect the DFPlayer. Remove USB before restoring normal button-only operation. **No simultaneous USB commands with the DFPlayer connected.**

The user confirmed startup volume30/30 for this repository. Digital volume is not measured speaker power or a guaranteed safe electrical limit. Stop for distortion/heating. Software deep sleep does not disconnect external supplies; no current, thermal or endurance measurement is added by this package.

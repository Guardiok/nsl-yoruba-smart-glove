# Third-party notices and attribution

## DU-ASL-DATA-GLOVE-DB v2

**Faisal, Md. Ahasan Atick (2022). DU-ASL-DATA-GLOVE-DB, version2.**

- Dataset: https://doi.org/10.6084/m9.figshare.20031017.v2
- Licence: **Creative Commons Attribution4.0 International**, https://creativecommons.org/licenses/by/4.0/
- Related study: Faisal et al. (2022), https://doi.org/10.1038/s41598-022-25108-2

Included derived material: the sample CSV, source/trial/split metadata and the saved YOU numeric fixture in `src/KnownYou.h`. Data preparation selects26 letters and10 words, removes flex inputs/user-ID from learned features, reconstructs150-row trials from timestamp gaps, retimestamps them nominally and defines a new participant-separated outer Test split. Retained inertial value strings are not scaled/interpolated/denoised. The YOU fixture retains its21-column historical array and the application selects its16 inertial fields for source replay. None of these actions implies endorsement by the dataset author.

The source recordings are **ASL**, not a newly collected NSL dataset. The selected signs are used because they are quite similar to the intended NSL counterparts. The dataset study cites Lapiak/HandSpeak for learning references; attribution does not establish a community validation or performance identity for every sign variant.

## DejaVu font-derived bitmaps

`src/YorubaFontData.h` contains a subset rendered from DejaVu Sans for the OLED. The original notices are retained at [docs/LICENSE-DejaVu.txt](docs/LICENSE-DejaVu.txt). Keep that file with redistributed glyph data. It includes original copyright/licensing contact details; those are third-party notices, not the project owner's private contact information.

## Edge Impulse

The supplied deployment uses the Edge Optimized Neural (EON) compiler and an Edge Impulse model/SDK export. The export is **not vendored** in this public tree. Thirty-eight files in the supplied library carry subscription-specific notices, in addition to general SDK/third-party licences. `tools/import_model_sdk.py` preserves every expected byte for authorised local use; it does not grant rights. See [model/README.md](model/README.md).

## PlatformIO, Espressif and Adafruit

The uploaded `platformio.ini` fetches these rather than copying them into this repository:

- PlatformIO Core: https://github.com/platformio/platformio-core
- Espressif32 platform: https://github.com/platformio/platform-espressif32
- Arduino-ESP32 framework: https://github.com/espressif/arduino-esp32
- Adafruit BusIO: https://github.com/adafruit/Adafruit_BusIO
- Adafruit Unified Sensor: https://github.com/adafruit/Adafruit_Sensor
- Adafruit GFX: https://github.com/adafruit/Adafruit-GFX-Library
- Adafruit SSD1306: https://github.com/adafruit/Adafruit_SSD1306

Their individual licences and dependencies apply when downloaded. The DFPlayer UART packet driver in `src/AudioPlayer.h` is application code; no DFRobot Arduino library is bundled. Product/protocol reference: https://wiki.dfrobot.com/DFPlayer_Mini_SKU_DFR0299

The schematic embeds symbol definitions with references to KiCad/device/module and custom libraries. No claim is made to ownership of upstream symbols or availability of the referenced custom PCB footprints. Original project resources remain subject to the [licensing status](LICENSING.md).

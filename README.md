# NSL–Yoruba Smart Glove

**An ESP32-based, manual-capture gesture-recognition prototype with Yorùbá text and prerecorded audio.**

A documented academic prototype for isolated-gesture-to-Yorùbá output.

![Manual capture, local inference and mapped Yorùbá output](docs/assets/system-overview.svg)

The glove captures hand motion with an MPU6050 module, runs a 36-class LSTM locally on a classic ESP32, and maps the selected label to an SSD1306 display and DFPlayer Mini recording. It recognises a restricted set of isolated gestures—not continuous sign-language grammar.

The selected ASL gestures are quite similar to their intended NSL counterparts; the training recordings remain **ASL-derived**. This repository preserves that provenance and the distinction between a recognised source label and its custom Yorùbá output.

## Current firmware

| Setting | Value |
|---|---|
| Target | Classic ESP32 / ESP32-WROOM DevKit; PlatformIO board `esp32dev` |
| Capture / wake button | **External active-low button on GPIO14** |
| Reset | **EN**; not the capture button |
| Capture action | Double-click for one fresh window; no free-running classification |
| Window | 150 samples × 16 measured/derived inertial fields, nominal 100 Hz |
| Decision | Highest valid score from all 36 classes; no confidence/repeat gate |
| Audio at startup | **Enabled, volume 30/30**, as confirmed for the uploaded code |
| Repeated signs | A new deliberate capture may announce the same label again |
| Sleep | Hold the GPIO14 button for four seconds, release, then press to wake |

**Configuration authority:** [`src/Config.h`](src/Config.h). The uploaded application is preserved byte-for-byte. Some inherited comments, display prompts and serial messages still say `BOOT`, `GPIO0` or `volume=25`; these do **not** describe the current GPIO14/30 configuration. See [known issues](docs/KNOWN_ISSUES.md).

## Hardware and connections

| Component | Interface / role |
|---|---|
| ESP32 DevKit | Acquisition, local inference and output control |
| MPU6050 module | I²C SDA **21**, SCL **22**, 100 kHz; six physical sensor axes |
| 128 × 64 SSD1306 OLED | Shares I²C; renders Yorùbá bitmap text |
| External push-button | Normally open, **GPIO14 to logic GND**; input uses a pull-up |
| DFPlayer Mini | ESP32 **TX17 → player RX**, **RX16 ← player TX**, 9,600 baud |
| microSD card | `mp3/0001.mp3` through `mp3/0035.mp3` |
| Speaker | Existing **16 Ω / 0.5 W** unit, between DFPlayer SPK1 and SPK2 |

The principal hardware design also includes five flex-sensor channels. Practical response/calibration limitations led to the **IMU-only** model supplied by this project. The sixteen model fields are not sixteen independent sensors.

> **Power safety:** preserve the existing separate logic/audio supplies and USB/LDO isolation. Isolate/disconnect the DFPlayer for USB flashing. Remove USB and restore the proven connections with power off before button-only use. **Do not send simultaneous USB commands with the DFPlayer connected or bridge the existing supply isolation.** Volume 30 is a digital setting, not a measured speaker-power limit; stop if the speaker distorts or heats.

[Hardware sources and scope](hardware/README.md) · [Setup guide](docs/SETUP.md)

## Build and use

### 1. Install the tools

Use PlatformIO IDE, or install the pinned CLI:

```sh
python -m pip install -r requirements-build.txt
```

### 2. Import your authorised model export

The uploaded Edge Impulse export contains subscription-specific notices. It is **not republished in this public repository**, and no model licence has been removed or replaced. Obtain the original project archive from the project owner, or use the copy you already have, subject to the applicable terms.

```sh
python tools/import_model_sdk.py --archive "/path/to/NSL_Glove_Manual_Demo_Vol25_v1.zip" --accept-model-terms
```

The importer verifies the exact 1,336-file model library and installs it into an ignored local directory. The archive name is historical; the current uploaded source uses GPIO14 and volume30. [Model contract and licensing](model/README.md)

### 3. Compile, then upload in the isolated USB setup

```sh
python -m platformio run -e esp32doit-devkit-v1 -j 2
python -m platformio run -e esp32doit-devkit-v1 -t upload
```

Choose the correct serial port in PlatformIO if autodetection is unsuitable. No old precompiled image is provided as though it matched this updated source.

### 4. Prepare the card

Copy the included **[`audio/mp3`](audio/mp3)** folder to the root of a compatible FAT16/FAT32 card. Keep existing files backed up; do not format a card containing needed data. Insert or remove the card only with power off.

```text
CARD_ROOT/
└── mp3/
    ├── 0001.mp3
    ├── ...
    └── 0035.mp3
```

The files are real, processed human recordings. Their identities follow the user-confirmed order; they have not been replaced with synthetic speech. [Audio mapping and checks](audio/README.md)

### 5. Capture a gesture

1. Power the glove through its established isolated arrangement and keep the IMU still during startup zeroing.
2. Wait for **Manual ready**.
3. Double-click the **external GPIO14 button**. After 15 settling frames, perform the intended gesture during the capture window.
4. Read the selected output and listen for its mapped recording. Repeat the double-click for another capture, including an intentional repeat.

A winning `v` is an intentionally silent space. A low-confidence winner can still be wrong; no unknown/idle class was trained. A playback-command message is not proof that audio was heard.

## Vocabulary and output mapping

The model retains **26 source letter labels and 10 words**:

```text
good  goodbye  hello  hungry  me  no  please  sorry  yes  you
```

There are **36 codebook entries, 35 recordings and one silent control**. File numbers are explicit mappings, **not** model index + 1.

| Source label | Output | MP3 |
|---|---|---|
| `c` | Ẹ | `0005.mp3` |
| `q` | Gb | `0008.mp3` |
| `x` | Ọ | `0017.mp3` |
| `z` | Ṣ | `0021.mp3` |
| `please` | Ẹ jọ̀wọ́ | `0032.mp3` |
| `sorry` | Ẹ má bínú | `0033.mp3` |
| `v` | Space | None |

[Complete codebook](docs/codebook.csv) · [Recording source/track map](audio/TRACK_MAP.csv)

## Data, training and recorded results

The IMU-only experiment reconstructs **9,000 trials** from 25 participants in DU-ASL-DATA-GLOVE-DB v2. The prepared development category contains 7,200 trials; a participant-separated Test category contains 1,800 trials, 50 per class. Development was divided into 5,760 fitting and 1,440 internal-validation examples. Internal validation is not itself claimed to be participant-separated.

The model uses **LSTM(32) → Dropout(0.2) → LSTM(16) → Dropout(0.2) → Dense(16, ReLU) → Dense(36, softmax)**, with 10,292 parameters. The retained job completed 50 epochs with batch size 32. Learning rate: **code fallback 0.0005**. Preprocessing is exported with the model; do not apply a second scaler in the application.

| Retained offline evaluation | Float32 | INT8 |
|---|---:|---:|
| Validation, 1,440 examples | 48.61% | 48.19% |
| Test, 1,800 examples | 39.06% | **38.67%** |

Within the same 36-output INT8 Test evaluation, the ten-word true-class group achieved **375/500 = 75.00%**, J/Z **85/100 = 85.00%**, and the remaining letters **236/1,200 = 19.67%**. These are not separate reduced-class models.

Earlier live records contain **33 unique complete captures**, with a mean classifier time of **194.975 ms** and mean capture-request-to-OLED completion of **2.140 s**. Those records used the earlier GPIO0 evaluation with **audio OFF**. They are not speech-latency measurements or new tests of this GPIO14/volume30 revision. Recognition remains limited, particularly for similar static letters.

[Dataset and reconstruction](data/README.md) · [Training](training/README.md) · [Evaluation evidence](evaluation/README.md)

## Repository map

```text
src/             Uploaded ESP32 application; unchanged
lib/             Model-install destination; licensed SDK is git-ignored
model/           Model contract and local-import instructions
hardware/        Original KiCad schematic/project and scope notes
audio/           35 card-ready recordings, track map and processing notes
data/            Sample CSV, split/provenance metadata and trial manifest
training/        Expert-editor training code and retained job log
evaluation/      Offline matrices and historical live-capture records
tests/           Host logic and mocked-application tests
tools/           Model importer, checks and dataset-reconstruction scripts
docs/            Setup, safety, codebook, architecture and validation notes
provenance/      Input identities, exact-source and resource hashes
```

The full report, raw 87 MB source dataset, obsolete binaries, build caches, credentials and unrelated Drive files are intentionally excluded.

## Developer checks

Python 3.9+ and a host C++17 compiler are sufficient for the host checks; the licensed SDK and physical board are not required.

```sh
python tools/check_repository.py
python tools/run_native_tests.py --sanitizers
python tools/summarize_results.py
python tools/check_audio_card.py audio
```

The current source compiled successfully (449,728 bytes flash; 50,260 bytes static RAM), and all 12 logic plus 10 mocked-application groups passed with AddressSanitizer/UBSan. These are software checks only.

`--probe` adds optional `ffprobe` checks for audio. Host tests mock the classifier, board, UART and sleep calls; they do not measure recognition accuracy, physical playback, latency, sleep current or battery life. See [validation scope](docs/VALIDATION.md).

## Credits and licence status

- **Dataset:** Faisal, M. A. A. (2022), *DU-ASL-DATA-GLOVE-DB*, v2, [doi:10.6084/m9.figshare.20031017.v2](https://doi.org/10.6084/m9.figshare.20031017.v2), **CC BY 4.0**. Preparation changes and attribution are documented in `data/`.
- **Dataset study:** Faisal et al. (2022), [doi:10.1038/s41598-022-25108-2](https://doi.org/10.1038/s41598-022-25108-2).
- **Inference:** Edge Impulse export, with its original file-specific licences and applicable terms; imported locally, not relicensed here.
- **Display:** Adafruit libraries; DejaVu-derived glyph subset with its [retained licence](docs/LICENSE-DejaVu.txt).

No blanket open-source licence has been selected for the project's original code, recordings or hardware. Making the repository public does not replace third-party terms or grant an unspecified reuse licence. See [licensing status](LICENSING.md) and [third-party notices](THIRD_PARTY_NOTICES.md).

This is an academic prototype, not a validated everyday interpreter, medical device or substitute for a qualified sign-language interpreter.

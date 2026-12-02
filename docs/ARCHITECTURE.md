# Firmware architecture

The uploaded application is kept unchanged. Its constants are authoritative where inherited UI text is stale.

## Request → fresh data → one result

1. An active-low GPIO14 double-click arms a manual inference request. Single clicks/idle time do not classify. Busy requests are ignored rather than queued.
2. Acquisition continues independently at nominal100 Hz. The first15 frames after arming are settling frames, followed by one150-frame ×16-field window.
3. The first complete valid window freezes. Later samples cannot silently replace it while display or classifier work proceeds.
4. The exported model/scaler runs on that single window. A finite valid36-score vector is ranked; its highest score selects the output without a confidence threshold, margin, multiwindow stability gate or same-label suppression.
5. `Codebook.h` maps the source label to display text and an explicit track. `v` is a silent space. A subsequent deliberate same-label capture may request the same audio again.

## Acquisition and model interface

`GloveImu.h` handles bounded raw register access, identity/configuration and read errors. `GloveMotion.h` produces quaternion/linear-acceleration features from accelerometer/gyro measurements. Six physical axes contribute16 measured/derived fields.

`WindowBuffer.h` enforces the armed fresh-window lifecycle, timing/sample validity and frozen-first-completion rule. Invalid samples, nonmonotonic timestamps, missing ticks or transport faults abort the current request. A new deliberate request is needed after an abort. This is not validation of real hardware timing.

`ModelContract.h` maps the export's feature names and validates score vectors. The saved `KnownYou.h` array is source data for deterministic replay, not live capture or a held-out Test. The exported preprocessing runs once; no second application scaler is added.

## Display and audio

`ChunkedOled.h` bounds runtime I²C display work to small transfers. `YorubaText.h` / `YorubaFontData.h` provide the retained bitmap subset for text with diacritics.

`AudioPlayer.h` implements the10-byte DFPlayer UART protocol non-blockingly. Startup performs its own initialisation; manual inference is not accepted before the required startup readiness. A missing SD-count response is diagnostic, not a prerequisite for issuing an MP3 command.

There is one latest pending speech request, not a FIFO of old labels. New deliberate requests can pre-empt earlier audio. Stop/standby and timeouts are explicit. A UART write, filename check or mocked packet assertion is not proof of a sound heard through the speaker.

## Sleep

A four-second hold, followed by release, requests sleep. The application parks acquisition before shared-I²C shutdown, requests DFPlayer stop/standby, requests IMU sleep and OLED off, and enables low-level EXT0 wake using `cfg::Button`—GPIO14.

Deep sleep does not disconnect the board or external audio supply. Wake restarts setup. EN is reset; GPIO0/BOOT is not the configured runtime input despite inherited strings.

## File responsibilities

| File | Responsibility |
|---|---|
| `Config.h` | Pin assignments, dimensions, timing and startup audio settings |
| `main.cpp` | Tasks, UI, inference request/output flow, diagnostics and sleep coordination |
| `ButtonControl.h` | Debounce, double-click and long-hold state machine |
| `GloveImu.h`, `GloveMotion.h` | IMU transport and derived features |
| `WindowBuffer.h` | One fresh capture window and invalid-data handling |
| `ModelContract.h` | Feature-order and score/ranking checks |
| `Codebook.h` |36-label-to-text/track mapping |
| `AudioPlayer.h` | Bounded DFPlayer protocol/parser/state machine |
| `ChunkedOled.h`, `YorubaText.h`, `YorubaFontData.h` | Display updates and glyph data |
| `KnownYou.h` | Retained source replay fixture |

## What is not changed or established

Manual operation changes capture/output gating, not the trained model's ability to separate similar gestures. Host mocks do not establish board timing, physical wake, speech onset, recognition accuracy or power consumption. The earlier offline/live evidence is kept separate in `evaluation/`.

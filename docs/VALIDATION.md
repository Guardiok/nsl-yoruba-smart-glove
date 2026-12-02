# Validation performed for this package

These checks apply to the **uploadedGPIO14 manual-capture source with startup audio30/30**. They replace neither the retained historical experiment nor physical validation.

## Current software/resource checks

| Check | Outcome | Scope |
|---|---|---|
| Uploaded application identity | PASS | All13 `src/` files plus `platformio.ini` match the refreshed input archive |
| Model SDK identity | PASS | All1,336 locally imported files match the exact exported-library manifest; notices untouched |
| ESP32 compile/link | **PASS** | ClassicESP32, `esp32dev`, environment `esp32doit-devkit-v1`, `espressif32@8.0.0` |
| Host logic | **12 groups PASS** | C++17, AddressSanitizer + UndefinedBehaviorSanitizer |
| Mocked actual application | **10 groups PASS** | Includes real `main.cpp`; board/classifier/UART/sleep calls mocked |
| Card/resource consistency | PASS |35 supplied tracks, codebook mapping and recorded file hashes |
| Offline metrics | PASS | Recalculated from all four retained complete count matrices |
| Historical live analysis reproduction | PASS | Regenerated in a disposable copy; outputs byte-identical to retained evidence |

Compiler-reported use for this exact current build:

- **Flash449,728 bytes /1,310,720-byte application partition**.
- **Static RAM50,260 bytes /327,680 bytes**.

Static RAM is not peak runtime memory, heap headroom or a whole-device measurement. Binary file size is not identical to PlatformIO's reported occupied flash. Compiled artifacts are not publicly distributed because the model dependency's redistribution terms are unresolved.

The first attempt spent most of its runner time installing toolchains and exceeded the deadline. Leftover compiler processes were stopped. A subsequent bounded **two-job** build succeeded after dependencies were installed. The incomplete first attempt is not counted as validation.

The build emitted SDK/dependency warnings, including `EI_PORTING_ARDUINO` redefinition, printf-format/type warnings, deprecated type traits/API use and unused helpers. They were not hidden or “fixed” by modifying the supplied SDK/application. Compilation success alone does not establish correctness of every runtime path. Details: [`validation/esp32_build.json`](validation/esp32_build.json).

## What the host tests cover

- Strict feature-name order, valid score-vector ranking and unchanged source-fixture hash.
- Idle does not classify; deliberate capture freezes the first fresh completed window.
- Invalid/timing/transport input aborts until a new request.
- Button debounce, double-click, long-hold priority and ignored wake press.
-36-label/35-track/silent-V mapping and glyph coverage.
- DFPlayer packet encoding/parser, volume30 startup, missing count-response handling, deliberate same-track repeats, latest-request replacement, timeouts and standby sequencing.
- Application-level low-score argmax acceptance, repeated-label speech requests, busy/cancel/fault handling and capture startup readiness.
- GPIO14 low-level wake configuration, sampler parking and chunked OLED behaviour under mocks.

`tests/native_tests.cpp` and `tests/application_tests.cpp` inherited stale25/BOOT assertions. Only those expectations/messages were reconciled with confirmed30/GPIO14. No firmware source or inference/model parameter was changed to satisfy a test.

## Run locally

From the repository root:

```sh
python tools/verify_project.py
python tools/check_repository.py
python tools/run_native_tests.py --sanitizers
python tools/summarize_results.py
python tools/check_audio_card.py audio --probe
```

The optional probe requires `ffprobe`; it was not installed in the packaging runtime, so the current audio check was structural/hash-based, not a new decode/probe. The retained historical processing QA separately records full decoding of the delivered35 files. Sanitizer checks require a supporting C++17 host compiler. The local ESP32 build additionally requires the exact authorised SDK import and PlatformIO dependencies:

```sh
python tools/verify_project.py --require-sdk
python -m platformio run -e esp32doit-devkit-v1 -j 2
```

The included GitHub workflow repeats public-tree/host checks **after the user publishes the repository**. No remote repository, hosted Actions result or remote deployment is claimed now.

## Not performed or implied

- No hardware flashed; no new recognition/sign/participant trials or model retraining.
- No physical GPIO14 capture/wake test, acoustic playback/pronunciation certification, speech-onset measurement, current/thermal test or endurance run.
- No claim that a UART playback request means sound was heard.
- No fresh source-dataset download/full reconstruction during packaging; metadata, code and retained trial identities were checked.
- No use of the old volume25 precompiled binary or old hash/build manifest as if they validated this source.
- No conversion of the historical audio-OFF33-capture timing into speech latency or general accuracy.

[Host output](validation/host_tests.txt) · [Build record](validation/esp32_build.json) · [Historical reproduction](validation/historical_live_reproduction.json) · [Evidence scope](../evaluation/README.md)

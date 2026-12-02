# Build, upload and operate

## Before connecting hardware

- Target: classic ESP32 / ESP32-WROOM DevKit, PlatformIO board `esp32dev`. Do not use these settings unchanged for ESP32-C3/S2/S3.
- Preserve the existing USB/LDO and separate audio/logic supply isolation. Disconnect/isolate the DFPlayer during USB flashing. Do not bridge supplies or send simultaneous USB commands with the DFPlayer connected.
- Work with power off when changing the card, speaker, button or other connections. EN is reset.
- The current application uses the **external GPIO14 button**. The board's GPIO0/BOOT button is not the runtime capture input in this source, despite old UI strings.

## Tools

Install PlatformIO IDE for VS Code, or Python and the pinned PlatformIO CLI:

```sh
python -m pip install -r requirements-build.txt
```

The environment is named `esp32doit-devkit-v1`, but its board identifier is `esp32dev`. `platformio.ini` is preserved from the uploaded archive. Its pinned dependencies are:

- `espressif32@8.0.0`
- Adafruit BusIO1.17.4
- Adafruit Unified Sensor1.1.15
- Adafruit GFX1.12.1
- Adafruit SSD1306 2.5.15

`-j 2` limits parallel compiler jobs on modest computers. The first build downloads the platform, framework and libraries. A working internet connection is required for those downloads; the completed device performs inference locally.

## Supply the exact authorised model

The public tree intentionally excludes the exported SDK because some bundled files carry subscription-specific terms. Keep the notices intact and ensure that your use is permitted.

```sh
python tools/import_model_sdk.py --archive "/path/to/NSL_Glove_Manual_Demo_Vol25_v1.zip" --accept-model-terms
python tools/verify_project.py --require-sdk
```

The importer reads the existing archive without running its contents. It installs only the hash-matched `NSL_GLOVE_IMU_inferencing` library; it does not import its `.pio` folder, stale binaries, old documentation or Git metadata. The destination is ignored by Git. Do not force-add it to a public commit without resolving redistribution rights.

## Compile and flash

```sh
python -m platformio run -e esp32doit-devkit-v1 -j 2
python -m platformio run -e esp32doit-devkit-v1 -t upload
```

PlatformIO IDE offers equivalent Build and Upload actions. If needed, choose your actual device port through the IDE or `--upload-port`. A port name is machine-specific; do not copy another computer's COM or `/dev/tty...` value.

Disconnect/isolate the audio module for this USB stage. Remove USB, turn power off, restore the confirmed audio connections and then power the normal setup. No hardware is flashed by the repository checks.

The older `Manual_Demo_Vol25_merged.bin` from the source archive is deliberately not included: its older configuration is not represented as this upload's GPIO14/volume30 build.

## Card and audio

Copy `audio/mp3` to the card root as `mp3`; do not nest it below another project folder. There should be exactly 35 intended numbered recordings, `0001.mp3`–`0035.mp3`. `v` has no file.

Check the repository copy, or a mounted card root, read-only:

```sh
python tools/check_audio_card.py audio
python tools/check_audio_card.py "/path/to/card/root" --probe
```

`--probe` requires `ffprobe`. Name/format/hash checks do not certify pronunciation or physical speaker output. Startup volume is30/30; stop for heating or distortion. It is not a measured0.5 W limiter.

## Normal button-only operation

1. Keep the hand/IMU still during startup gyro zeroing.
2. Wait for **Manual ready** and audio initialisation.
3. Double-click the external GPIO14 button. Debounce is35 ms; short taps are at most650 ms; the second press starts within450 ms of the first release.
4. After15 settling frames (~150 ms), the first complete150-frame window at nominal100 Hz is frozen and classified once. Later idle samples cannot replace it.
5. The maximum valid score selects the label. A non-silent codebook entry requests its explicit MP3 track and displays the mapped text.
6. Double-click again for a new capture. The same label is allowed again. Capture inputs received while already busy are ignored rather than queued.

No free-running mode, score/margin threshold, stability vote or held-label latch is applied in this manual fork. Missing/invalid samples and inference faults abort the request instead of inventing a prediction. Model separation of similar classes is unchanged.

## Sleep and wake

Hold GPIO14 for four seconds, then release. The application parks acquisition, requests DFPlayer stop/standby, requests IMU sleep/OLED off, and enters ESP32 deep sleep with low-level EXT0 wake onGPIO14. Press that button to wake; setup runs again. A long second press takes priority over capture.

This is not a battery disconnect. External supply rails, board LEDs, regulator, USB bridge and audio circuitry can still draw current. No whole-device shutdown or sleep-current result is claimed. Exact hardware wake behaviour is not established by mocked tests.

## Optional isolated-bench diagnostics

Normal use needs no serial commands. Only use serial diagnostics in an appropriately isolated bench arrangement, **never simultaneous USB commands with DFPlayer connected**.

The uploaded application supports `p`/`h` status/help; `r` one manual capture; `x` cancel; `t` saved-source replay; `k` repeatability replay; `d` CSV capture; audio enable/mute/init and explicit output commands. Read `executeCommand` in `src/main.cpp` before using them. Saved-source/CSV diagnostics are not live recognition trials and do not automatically speak.

The source's status text still contains historical BOOT/GPIO0/volume25 wording; use the actual constants and this guide for the uploaded configuration.

# Known issues and evidence limits

## Inherited text does not match the updated constants

The project archive kept its older `Vol25` filename and several old labels. This repository preserves the uploaded `src/` and `platformio.ini` exactly rather than silently altering runtime behaviour.

| Inherited wording | Actual uploaded configuration |
|---|---|
| `BOOT`, `GPIO0`, `BOOT-low wake` in help/display/status strings | External active-low capture/wake button on **GPIO14** |
| `startup volume:25` comment / boot `volume=25` string | **`InitialVolume=30`**, user-confirmed; `MaxVolume=30` |
| `volume25/30` in the PlatformIO comment | Application constant is **30/30** |
| `Manual_Demo_Vol25_merged.bin` in the input archive | Older binary omitted; build the current source locally |
| Old archive hash/compile reports | Not used as validation of the updated `Config.h` and `main.cpp` |

GPIO setup and EXT0 wake both use `cfg::Button`. The repository tests have been reconciled withGPIO14 and volume30; only their expectations/messages changed. The UI wording is a known inherited presentation issue, not evidence that the constants still selectGPIO0/25. A future code cleanup should update the text and source hashes as an explicit reviewed change.

## Recognition and output

- All36 classes remain active. An argmax always has a winner when scores are valid, even with low confidence. No trained idle/unknown class exists.
- Similar static letter postures are poorly separated by a single IMU. Word/J/Z results from the recorded experiment are stronger, but selected demonstrations are not overall accuracy.
- Manual capture avoids automatic output gates; it does not retrain the model or establish reliable automatic sign-to-speech.
- `v` is an intentional silent space. The other35 entries have independent explicit track assignments.
- UART command transmission does not measure acoustic onset or prove playback/pronunciation. The user reports working audio; no new physical test is added here.

## Hardware and measurement

- The included schematic is the earlier principal flex–IMU design, not a newly verified GPIO14/separate-supply redraw or finished PCB layout.
- Preserve established USB/LDO and separate audio/logic supply isolation. No simultaneous USB commands with the DFPlayer connected.
- Deep sleep is not whole-device disconnection. No current, thermal or battery-endurance test was performed during this packaging work.
- The existing16 Ω speaker remains quieter than desired. Volume30 is not measured acoustic output or a power limiter.

## Reproduction boundaries

- Host tests mock board/classifier/UART/sleep behaviour. They do not execute the trained neural model.
- The SDK is imported locally under its actual terms and omitted from public history. Compilation requires that authorised dependency.
- The87 MB public source dataset is linked, not bundled. The retained manifest is metadata, not sensor CSVs for bulk import.
- The50-epoch expert-editor code uses Studio globals; it is not a standalone Python training program. Its runtime learning-rate argument and numerical seed were not logged.
- Historical offline matrices and33-capture live records remain separate from current build/mock checks. No new participants, gestures, community validation or physical trials are invented.

# Optional audio-processing reproduction

**You do not need these tools to use the35 supplied MP3s.** Copy `audio/mp3` to the card instead.

These are portable adaptations of the original processing scripts. Only workspace paths and guards against overwriting existing project outputs were changed; the retained split/effect/encoding method is preserved. Packaging did not rerun Audacity effects or replace the supplied final recordings.

## Requirements and input

- Python with the optional dependencies in `requirements.txt`.
- FFmpeg/ffprobe with `libmp3lame`.
- Linux Audacity **3.7.3**, `mod-script-pipe` enabled, opened as a **new, empty project**.
- Your authorised copy of the original `yoruba_audio_output.zip`, MD5 `3d288ffa50ab7701cf3cd089e472b3fd`;22 original recordings. It is not downloaded or publicly duplicated by these tools.

The source filenames carry their original recording labels; those strings are not new collection dates assigned by this repository. The user-confirmed sequence, not automated transcription, determines identity.

## Safe isolated workspace

From the repository root:

```sh
python -m pip install -r tools/audio/requirements.txt
python tools/audio/prepare_workspace.py "/path/to/yoruba_audio_output.zip"
python tools/audio/prepare_audio.py
```

The default workspace is `audio/generated/rebuild` and is Git-ignored. The preparation script refuses an existing workspace and verifies every copied original. `prepare_audio.py` constructs the noise sample, split plan and waveform review plots from the copied files.

Review the generated plan against `audio/processing/processing_plan.json` before applying effects. The retained manual crop adjustments and PLEASE32/SORRY33 mapping must remain intact; do not reorder the files from ASR guesses.

For a different new workspace, pass `--work` to `prepare_workspace.py` and set the environment variable `NSL_AUDIO_WORK` to that same absolute path for the other scripts. Never direct it at `audio/mp3` or your only original recordings.

## Audacity effects

**This script removes tracks in the active Audacity project. Close other projects and use a new empty one; do not run it against unsaved work.** Enable the scripting module and restart Audacity. Before running, set the Noise Reduction preferences to reduction6 dB, sensitivity6 and frequency smoothing3 bands as in the recorded method.

```sh
python tools/audio/run_audacity_processing.py
python tools/audio/encode_and_validate.py
```

The effects script uses the local Linux scripting FIFOs, logs each command and refuses a prior processing log. The defaults profile the prepared composite room noise; do not use `--profile-loaded` unless the documented preliminary pass already populated the same Audacity process.

The method is mono,80 Hz high-pass/12 dB per octave,6 dB noise reduction, moderate compression,−2 dBFS normalisation, confirmed cropping and10 ms fades. The encoder writes a **separate** `card_ready/mp3` directory inside the workspace, uses `ffmpeg -n` to refuse replacement, then fully decodes/probes each file and checks copied-source identities. It does not overwrite `audio/mp3`.

Different application/encoder/numerical-library versions can change output bytes; byte-identical reproduction across arbitrary versions is not claimed. The supplied35MP3 hashes in `audio/TRACK_MAP.csv` identify the delivered files.

## Retained evidence and limits

`audio/processing/` contains the confirmed sequence, original hashes, processing plan, noise-window selections and the historical Audacity/encoding QA reports. Those records describe the original processing, **not a new run performed for this repository**. Temporary waveform files, application logs with local workspace paths, ASR experiments and unrelated protected-file inventories are excluded.

Decoding, envelope/peak checks and nominal processing parameters do not establish pronunciation, acoustic sound level or hardware safety. No new recordings, synthetic speech, native-speaker certification or speaker test is created by this package.

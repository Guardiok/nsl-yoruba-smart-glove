# Audacity processing and validation

## Source and naming

- Original Drive archive: `yoruba_audio_output.zip`, 909,424 bytes.
- Source archive MD5: `3d288ffa50ab7701cf3cd089e472b3fd`; unchanged.
- 22 originals: 21 short clips plus one 23.664-second K–Y recording.
- User confirmed A–J in chronological order and K–Y in the long recording.
- User supplied the ten-expression order: Báwo ni?; Bẹ́ẹ̀ ni; Rárá; Ìwọ; Èmi; Ó dára; Ó dàbọ̀; Ẹ má bínú; Ẹ jọ̀wọ́; Ebi ń pa mí.
- Those confirmations, not unreliable ASR guesses, determine the identities.
- Exact output paths follow the delivered integrated firmware's audio manifest.
- 25 letter files + 10 expressions = **35 files**. V is a silent space.
- **No independent native-speaker listening certification.** The embedded playback page lets you check every file. No physical glove/speaker test was possible here.

## Actual Audacity workflow

Audacity **3.7.3**, Debian package `3.7.3+dfsg-1`, was run under a virtual display and controlled through its actual `mod-script-pipe`. Python did not substitute for its noise-reduction or normalization effects. The complete command/response audit is retained in the working files.

1. Decode/import the original MP3s into Audacity and convert stereo to mono.
2. Audacity high-pass filter: **80 Hz, 12 dB/octave**.
3. A composite noise-only profile used 0.30-second low-level windows from all 22 sources, high-pass filtered the same way before profiling.
4. Audacity spectral Noise Reduction: **6 dB**, sensitivity **6**, frequency smoothing **3 bands**. A conservative setting was chosen instead of aggressive maximum suppression that could damage weak consonants or tonal detail. This does not remove all noise or repair existing recording damage.
5. Audacity Compressor: threshold **−18 dBFS**, ratio **2.5:1**, knee **6 dB**, makeup **0 dB**, lookahead **1 ms**, attack **10 ms**, release **120 ms**.
6. Trim the short utterances with protective margins. Split K–Y at observed inter-item pauses using the user's confirmed sequence. The shortest L/M boundary retains the quiet interval; no equal-duration blind chopping was used.
7. Audacity independently peak-normalized every final clip to **−2 dBFS**, removed DC offset and applied **10 ms** edge fades. No pitch/time changes.
8. Export 48 kHz / mono / 16-bit PCM working masters. FFmpeg/libmp3lame then encoded the distribution files: **44.1 kHz, mono, constant 128 kbps MP3**, no ID3 tags or Xing header. FFmpeg was used for decoding analysis and MP3 encoding, not denoising or level normalization.

Original files were not overwritten. The 964 pre-existing protected workspace files also remained byte-identical. No synthetic speech was used, and the firmware/model/manuscripts were not modified.

## Measured software checks

- Correct nonempty MP3 filenames: **35 / 35**, no extra files in `mp3`.
- Full decode of every final MP3: **PASS**.
- Codec/sample rate/channels/bitrate and absence of ID3 tags: **PASS**.
- Final durations: **0.8620–2.0375 seconds**; all below the firmware's 12-second timeout.
- Per-clip PCM peak normalization: **−2 dBFS**, verified within 0.02 dB before MP3 encoding.
- Approximate decoded MP3 true peaks: **-2.65 to -2.21 dBTP**. This uses 4× polyphase oversampling, not a certified hardware or BS.1770 meter.
- Controlled noise-only comparisons, after the same high-pass and **before compression or normalization**: median **5.99 dB reduction**, range **4.62–6.00 dB**, across 22 selected quiet windows. Normalization can raise the remaining noise along with speech; these numbers are not measured speaker loudness or a guarantee of noise-free output.
- Source/processed 10 ms amplitude-envelope correlations: **0.964–0.999**. This is a signal-preservation check, not linguistic validation.
- The original firmware's read-only audio-card checker passed with `--probe` on the package folder.

## Loudness and scope

Peak normalization and moderate compression improve level consistency, especially for quieter clips, but cannot guarantee a particular acoustic loudness from your 16 Ω / 0.5 W speaker. Some original files already had high decoded peaks; their improvement is not a universal extra gain in dB. No restoration of already-clipped details is claimed.

The processing above predates the current manual firmware. Current playback settings come from `src/Config.h`: audio enabled at startup, volume30/30 and cap30/30. These values are not measured speaker-wattage limits. Stop for distortion or heating. The old automatic-output instructions are not used by this repository; see `audio/README.md` and the root README.

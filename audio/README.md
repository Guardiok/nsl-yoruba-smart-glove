# Card-ready Yorùbá recordings

`mp3/` contains35 processed, real human recordings. Their identities and order follow the project owner's confirmations. The original source archive and unprocessed recordings were not modified or replaced with synthetic speech.

## Copy to the card

Copy **the folder named `mp3`** to the root of a compatible FAT16/FAT32 microSD card. Back up existing data first. Do not copy the ZIP, nest it inside another project folder, or mix conflicting old numbered files. Turn the glove off before inserting/removing the card.

```text
CARD_ROOT/mp3/0001.mp3
...
CARD_ROOT/mp3/0035.mp3
```

## Mapping authority

- `../src/Codebook.h`: executable label/display/track mapping.
- `../docs/codebook.csv`: readable export of all36 entries in model order.
- `TRACK_MAP.csv`:35 recordings, source-file/split information and SHA256 values.
- `PROCESSING_NOTES.md`: retained processing method, with the obsolete playback-default paragraph updated for this manual configuration.

The mapping is not alphabetical track = classifier index+1. Important assignments:

| Label | Text | File |
|---|---|---|
| `c` | Ẹ | `0005.mp3` |
| `q` | Gb | `0008.mp3` |
| `x` | Ọ | `0017.mp3` |
| `z` | Ṣ | `0021.mp3` |
| `please` | Ẹ jọ̀wọ́ | `0032.mp3` |
| `sorry` | Ẹ má bínú | `0033.mp3` |
| `yes` | Bẹ́ẹ̀ ni | `0034.mp3` |
| `you` | Ìwọ | `0035.mp3` |
| `v` | Space | **Silent; no file** |

The original expression source sequence placed SORRY before PLEASE; the explicit file mapping above is intentional. Do not swap tracks32/33 or reorder them using transcription guesses.

## Current playback behaviour

Audio starts enabled at **30/30**, with the maximum also30/30. A new manual capture may request the same mapped track again. The driver has no FIFO of stale speech; the newest deliberate pending request replaces the old one. A missing file-count reply alone does not prevent a playback request, but a missing/bad card, wiring or supply fault can still prevent sound.

Do not use the old automatic-firmware card instructions: those described a different volume cap, mute default and output gates. The original archive title `Vol25` is also not the current startup setting.

## Read-only checks

```sh
python tools/check_audio_card.py audio
python tools/check_audio_card.py audio --probe
python tools/check_repository.py
```

Run from the repository root. `--probe` requires `ffprobe`; the full repository check also compares recording hashes and the executable codebook.

Optional processing scripts and the retained split/effect/encoding records are documented in [tools/audio/README.md](../tools/audio/README.md). They write a separate workspace and are not needed to use the supplied files.

File integrity, decoding and user-confirmed identity do not constitute independent native-language certification or a physical speaker test. The16 Ω/0.5 W speaker remains quieter than desired; digital processing cannot establish amplifier power or acoustic loudness. Volume30 is not a measured wattage limiter. Stop if sound distorts or the speaker heats.

Keep separate audio/logic supplies and USB/LDO isolation intact. **No simultaneous USB commands with DFPlayer connected.**

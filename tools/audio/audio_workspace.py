"""Portable, opt-in workspace shared by the historical audio-processing tools."""
from pathlib import Path
import os
ROOT = Path(__file__).resolve().parents[2]
WORK = Path(os.environ.get('NSL_AUDIO_WORK', str(ROOT / 'audio/generated/rebuild'))).resolve()
if not (WORK / 'originals').is_dir():
    raise RuntimeError('Prepare a fresh workspace first; see tools/audio/README.md.')
# Effects/exports must never target the repository's supplied final recordings.
if WORK == ROOT / 'audio' or (ROOT / 'audio/mp3') == WORK or (ROOT / 'audio/mp3') in WORK.parents:
    raise RuntimeError('Use a separate audio/generated or external workspace, not the supplied audio folder.')

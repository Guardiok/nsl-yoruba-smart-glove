#!/usr/bin/env python3
"""Copy verified original MP3s into a NEW optional processing workspace; never edit originals."""
from pathlib import Path, PurePosixPath
from zipfile import ZipFile
import argparse, hashlib, json, shutil, sys
ROOT = Path(__file__).resolve().parents[2]

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('original_archive', type=Path, help='The project owner\'s unchanged yoruba_audio_output.zip; not downloaded by this script.')
    parser.add_argument('--work', type=Path, default=ROOT / 'audio/generated/rebuild')
    args = parser.parse_args()
    if hashlib.md5(args.original_archive.read_bytes()).hexdigest() != '3d288ffa50ab7701cf3cd089e472b3fd':
        raise ValueError('Wrong source archive. Do not infer file identities from a different recording order.')
    inventory = json.loads((ROOT / 'audio/processing/source_inventory.json').read_text())
    expected = {row['source']: row['sha256'] for row in inventory}
    output = args.work.resolve()
    if output.exists():
        raise ValueError('Use a NEW workspace; refusing to overwrite: ' + str(output))
    payload = {}
    with ZipFile(args.original_archive) as archive:
        for info in archive.infolist():
            path = PurePosixPath(info.filename)
            if info.is_dir():
                continue
            if path.name not in expected or len(path.parts) != 1:
                raise ValueError('Unexpected source archive member: ' + info.filename)
            if path.name in payload:
                raise ValueError('Duplicate archive member: ' + info.filename)
            raw = archive.read(info)
            if hashlib.sha256(raw).hexdigest() != expected[path.name]:
                raise ValueError('Source hash mismatch: ' + path.name)
            payload[path.name] = raw
    if set(payload) != set(expected) or len(payload) != 22:
        raise ValueError('Expected the exact22 original recordings.')
    (output / 'originals').mkdir(parents=True)
    for name, raw in payload.items():
        (output / 'originals' / name).write_bytes(raw)
    for name in ['user_confirmed_sequence.json', 'processing_plan.json', 'noise_profile_sources.json']:
        shutil.copy2(ROOT / 'audio/processing' / name, output / name)
    print(json.dumps({'status': 'COPIED_VERIFIED_ORIGINALS', 'files': 22,
                      'workspace': str(output), 'source_archive_modified': False,
                      'effects_run': False, 'instructions': 'See tools/audio/README.md before opening Audacity.'}, indent=2))
    return 0

if __name__ == '__main__':
    try:
        sys.exit(main())
    except (OSError, ValueError) as error:
        print('AUDIO WORKSPACE ERROR:', error, file=sys.stderr)
        sys.exit(1)

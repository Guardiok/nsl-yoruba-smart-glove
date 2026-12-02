#!/usr/bin/env python3
"""Install the exact supplied model SDK locally, without publishing or re-licensing it."""
from pathlib import Path, PurePosixPath
from zipfile import ZipFile, BadZipFile
import argparse, hashlib, json, shutil, tempfile, sys

ROOT = Path(__file__).resolve().parents[1]
LIBRARY = 'NSL_GLOVE_IMU_inferencing'
PREFIX = 'lib/' + LIBRARY + '/'

def digest(raw):
    return hashlib.sha256(raw).hexdigest()

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--archive', required=True, type=Path, help='Existing project or exact standalone model-library ZIP.')
    parser.add_argument('--accept-model-terms', action='store_true', help='Confirm that your local use is authorised under the export\'s actual file-specific terms; this does not grant rights.')
    parser.add_argument('--verify-only', action='store_true', help='Check archive identities without extracting files.')
    args = parser.parse_args()
    if not args.verify_only and not args.accept_model_terms:
        parser.error('Read model/README.md and your export notices; authorised installation requires --accept-model-terms.')
    expected = json.loads((ROOT / 'provenance/model_sdk_sha256.json').read_text(encoding='utf-8'))
    if len(expected) != 1336 or any(not p.startswith(PREFIX) for p in expected):
        raise ValueError('Unexpected SDK identity manifest; do not silently accept a new model.')
    relative = {p[len(PREFIX):]: value for p, value in expected.items()}
    marker = 'src/model-parameters/model_metadata.h'
    with ZipFile(args.archive) as archive:
        members = {}
        for info in archive.infolist():
            name = info.filename.replace('\\', '/')
            path = PurePosixPath(name)
            if path.is_absolute() or '..' in path.parts or any(':' in part for part in path.parts):
                raise ValueError('Unsafe archive path: ' + name)
            if ((info.external_attr >> 16) & 0o170000) == 0o120000:
                raise ValueError('Archive symlink refused: ' + name)
            if info.is_dir():
                continue
            if name in members:
                raise ValueError('Duplicate archive member refused: ' + name)
            members[name] = info
        candidates = []
        for name, info in members.items():
            if name.endswith(marker) and info.file_size < 2_000_000:
                if digest(archive.read(info)) == relative[marker]:
                    candidates.append(name[:-len(marker)])
        if len(candidates) != 1:
            raise ValueError('Expected one hash-matched model library; found ' + str(len(candidates)))
        base = candidates[0]
        payloads = {}
        total = 0
        for name, expected_hash in relative.items():
            info = members.get(base + name)
            if info is None:
                raise ValueError('Missing required SDK file: ' + name)
            total += info.file_size
            if info.file_size > 10_000_000 or total > 80_000_000:
                raise ValueError('Unexpected SDK size; extraction stopped.')
            raw = archive.read(info)
            if digest(raw) != expected_hash:
                raise ValueError('SDK identity differs: ' + name)
            payloads[name] = raw
    destination = ROOT / 'lib' / LIBRARY
    if not args.verify_only:
        if destination.exists():
            raise ValueError('Refusing to overwrite ' + str(destination) + '; verify/review the existing library first.')
        destination.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix='.sdk-import-', dir=destination.parent) as temporary:
            staging = Path(temporary) / LIBRARY
            for name, raw in payloads.items():
                path = staging.joinpath(*PurePosixPath(name).parts)
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(raw)
            shutil.move(str(staging), str(destination))
    print(json.dumps({
        'status': 'VERIFIED' if args.verify_only else 'INSTALLED_LOCALLY',
        'sdk_files': len(payloads), 'bytes': total,
        'destination': 'lib/' + LIBRARY,
        'git_ignored': True, 'licence_headers_modified': False,
        'scope': 'Exact file identity only; does not grant rights or validate hardware/model performance.'
    }, indent=2))
    return 0

if __name__ == '__main__':
    try:
        sys.exit(main())
    except (OSError, ValueError, BadZipFile, KeyError) as error:
        print('MODEL IMPORT ERROR:', error, file=sys.stderr)
        sys.exit(1)

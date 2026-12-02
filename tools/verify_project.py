#!/usr/bin/env python3
"""Read-only source/audio/resource identity checks; no hardware or model execution."""
from pathlib import Path
import argparse, hashlib, json, sys
ROOT = Path(__file__).resolve().parents[1]

def sha(path):
    value = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            value.update(chunk)
    return value.hexdigest()

def check_manifest(manifest, required=True):
    missing, changed = [], []
    for relative, expected in manifest.items():
        path = ROOT / relative
        if not path.is_file():
            missing.append(relative)
        elif sha(path) != expected:
            changed.append(relative)
    return {'checked': len(manifest), 'missing': missing, 'changed': changed,
            'ok': not changed and (not missing or not required)}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--require-sdk', action='store_true', help='Fail if the authorised SDK is not locally installed.')
    args = parser.parse_args()
    original = json.loads((ROOT / 'provenance/uploaded_application_sha256.json').read_text())
    resources = json.loads((ROOT / 'provenance/resource_sha256.json').read_text())
    model = json.loads((ROOT / 'provenance/model_sdk_sha256.json').read_text())
    report = {'uploaded_application': check_manifest(original), 'technical_resources': check_manifest(resources)}
    if (ROOT / 'lib/NSL_GLOVE_IMU_inferencing').is_dir():
        report['model_sdk'] = check_manifest(model)
    else:
        report['model_sdk'] = {'status': 'NOT_INSTALLED_PUBLIC_TREE_EXPECTED', 'ok': not args.require_sdk,
                               'expected_files': len(model), 'help': 'See model/README.md; import only if authorised.'}
    ok = all(item['ok'] for item in report.values())
    print(json.dumps({'status': 'PASS' if ok else 'FAIL', **report,
                      'scope': 'File identity only; no physical test, flash or new recognition result.'}, indent=2))
    return 0 if ok else 1

if __name__ == '__main__':
    sys.exit(main())

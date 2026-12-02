#!/usr/bin/env python3
"""Offline consistency checks for the public package; no SDK, network or board required."""
from pathlib import Path
from collections import Counter
import ast, csv, gzip, hashlib, json, re, sys
from summarize_results import summarize, EXPECTED_LABELS
ROOT = Path(__file__).resolve().parents[1]

def require(condition, message):
    if not condition:
        raise ValueError(message)

def main():
    config = (ROOT / 'src/Config.h').read_text()
    require(re.search(r'\bButton\s*=\s*14\b', config), 'Expected external GPIO14.')
    require(re.search(r'\bInitialVolume\s*=\s*30\b', config), 'Expected user-confirmed startup volume30.')
    require(re.search(r'\bAudioAtBoot\s*=\s*true\b', config), 'Expected audio enabled at startup.')
    code = (ROOT / 'src/Codebook.h').read_text()
    codebook = re.findall(r'\{"([^"\n]+)","([^"\n]*)",(\d+),TokenKind::(\w+)\}', code)
    require(len(codebook) == 36, 'Expected 36 codebook entries.')
    require([row[0] for row in codebook] == EXPECTED_LABELS, 'Codebook/model label order differs.')
    require(sorted(int(row[2]) for row in codebook if int(row[2])) == list(range(1, 36)), 'Track mapping differs.')
    require([(label, track) for label, _, track, _ in codebook if track == '0'] == [('v', '0')], 'Silent V mapping differs.')
    with (ROOT / 'docs/codebook.csv').open(encoding='utf-8-sig', newline='') as stream:
        exported = list(csv.DictReader(stream))
    for index, (source, exported_row) in enumerate(zip(codebook, exported)):
        label, display, track, kind = source
        require(exported_row['model_index'] == str(index) and exported_row['source_label'] == label and
                exported_row['display_text'] == display and exported_row['track'] == track,
                'Readable codebook differs from application: ' + label)
    with (ROOT / 'audio/TRACK_MAP.csv').open(encoding='utf-8-sig', newline='') as stream:
        tracks = list(csv.DictReader(stream))
    require(len(tracks) == 35, 'Expected 35 track-map rows.')
    mapping = {label: int(track) for label, _, track, _ in codebook}
    for row in tracks:
        path = ROOT / 'audio' / row['Filename']
        require(path.is_file() and path.stat().st_size > 0, 'Missing/empty recording: ' + str(path))
        require(hashlib.sha256(path.read_bytes()).hexdigest() == row['MP3 SHA256'], 'Recording hash differs: ' + path.name)
        require(mapping[row['Source label']] == int(row['Track']), 'Recording-to-codebook mismatch.')
    require(len(list((ROOT / 'audio/mp3').glob('*'))) == 35, 'Unexpected card folder entries.')
    split = json.loads((ROOT / 'data/metadata/subject_split.json').read_text())
    require(len(split['training_subjects']) == 20 and len(split['testing_subjects']) == 5, 'Participant split differs.')
    require(not set(split['training_subjects']) & set(split['testing_subjects']), 'Overlapping participants.')
    with gzip.open(ROOT / 'data/metadata/trial_manifest.csv.gz', 'rt', encoding='utf-8-sig', newline='') as stream:
        trials = list(csv.DictReader(stream))
    require(len(trials) == 9000, 'Expected 9,000 reconstructed trials.')
    require(Counter(row['category'] for row in trials) == {'training': 7200, 'testing': 1800}, 'Trial-category counts differ.')
    require(all(row['sample_count'] == '150' and row['channel_count'] == '16' for row in trials), 'Trial dimensions differ.')
    require(all((row['participant'] in split['testing_subjects']) == (row['category'] == 'testing') for row in trials), 'Manifest/split mismatch.')
    for category, expected in [('training', 200), ('testing', 50)]:
        counts = Counter(row['label'] for row in trials if row['category'] == category)
        require(set(counts) == set(EXPECTED_LABELS) and set(counts.values()) == {expected}, 'Per-class dataset counts differ.')
    result = summarize()
    # Parse scripts without importing/running training globals or board code.
    python_files = [path for folder in ['tools', 'training', 'evaluation/live'] for path in (ROOT / folder).rglob('*.py')]
    for path in python_files:
        ast.parse(path.read_text(encoding='utf-8-sig'), filename=str(path.relative_to(ROOT)))
    require(not list(ROOT.glob('firmware/*.bin')), 'Obsolete precompiled image must not be published as current.')
    print(json.dumps({'status': 'PASS', 'capture_gpio': 14, 'startup_volume': 30,
                      'codebook_entries': 36, 'verified_recordings': 35,
                      'dataset_trials': 9000, 'prepared_training': 7200, 'prepared_test': 1800,
                      'int8_test_correct': result['test']['int8']['correct'],
                      'python_files_parsed': len(python_files),
                      'scope': 'Public resource consistency only; no hardware flash, new training or live experiment.'}, indent=2))
    return 0

if __name__ == '__main__':
    try:
        sys.exit(main())
    except (OSError, ValueError, KeyError) as error:
        print('REPOSITORY CHECK ERROR:', error, file=sys.stderr)
        sys.exit(1)

#!/usr/bin/env python3
"""Recalculate recorded offline metrics from complete count matrices, using stdlib only."""
from pathlib import Path
import argparse, csv, json, math, sys
ROOT = Path(__file__).resolve().parents[1]
EXPECTED_LABELS = 'a b c d e f g good goodbye h hello hungry i j k l m me n no o p please q r s sorry t u v w x y yes you z'.split()
WORDS = {'good', 'goodbye', 'hello', 'hungry', 'me', 'no', 'please', 'sorry', 'yes', 'you'}

def analyze(path):
    with path.open(encoding='utf-8-sig', newline='') as stream:
        rows = list(csv.reader(stream))
    labels = rows[0][1:]
    if labels != EXPECTED_LABELS or [row[0] for row in rows[1:]] != labels:
        raise ValueError('Matrix labels/order differ: ' + str(path))
    matrix = [[int(value) for value in row[1:]] for row in rows[1:]]
    if len(matrix) != 36 or any(len(row) != 36 or any(x < 0 for x in row) for row in matrix):
        raise ValueError('Invalid complete count matrix: ' + str(path))
    support = [sum(row) for row in matrix]
    predicted = [sum(row[i] for row in matrix) for i in range(36)]
    total, correct = sum(support), sum(matrix[i][i] for i in range(36))
    per_class = []
    for i, label in enumerate(labels):
        precision = matrix[i][i] / predicted[i] if predicted[i] else 0.0
        recall = matrix[i][i] / support[i] if support[i] else 0.0
        f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
        per_class.append({'label': label, 'support': support[i], 'correct': matrix[i][i],
                          'precision': precision, 'recall': recall, 'f1': f1})
    groups = {}
    for name, group in [('letters_except_j_z', set('abcdefghijklmnopqrstuvwxyz') - {'j', 'z'}),
                        ('j_and_z', {'j', 'z'}), ('ten_words', WORDS)]:
        indices = [i for i, label in enumerate(labels) if label in group]
        n = sum(support[i] for i in indices)
        k = sum(matrix[i][i] for i in indices)
        groups[name] = {'support': n, 'correct': k, 'accuracy_percent': 100 * k / n}
    return {'support': total, 'correct': correct, 'errors': total - correct,
            'accuracy_percent': 100 * correct / total,
            'macro_f1_percent': 100 * sum(item['f1'] for item in per_class) / 36,
            'weighted_f1_percent': 100 * sum(item['f1'] * item['support'] for item in per_class) / total,
            'groups': groups, 'per_class': per_class}

def summarize():
    retained = json.loads((ROOT / 'evaluation/offline/analysis_summary.json').read_text())['metrics']
    result = {}
    for split in ['validation', 'test']:
        result[split] = {}
        for variant in ['float32', 'int8']:
            actual = analyze(ROOT / f'evaluation/offline/confusion_matrix_{split}_{variant}.csv')
            expected = retained[split][variant]
            for field in ['support', 'correct', 'errors', 'accuracy_percent', 'macro_f1_percent', 'weighted_f1_percent']:
                if not math.isclose(actual[field], expected[field], rel_tol=1e-10, abs_tol=1e-8):
                    raise ValueError(f'Retained metric mismatch: {split}/{variant}/{field}')
            for group, values in actual['groups'].items():
                for field in ['support', 'correct']:
                    if values[field] != expected['groups'][group][field]:
                        raise ValueError(f'Group metric mismatch: {split}/{variant}/{group}/{field}')
            if split == 'test' and any(item['support'] != 50 for item in actual['per_class']):
                raise ValueError('Test support is not 50 per class.')
            result[split][variant] = actual
    return result

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--json', action='store_true', help='Print all recalculated per-class metrics.')
    args = parser.parse_args()
    result = summarize()
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print('| Split | Variant | Correct / total | Accuracy | Macro F1 |')
        print('|---|---|---:|---:|---:|')
        for split, variants in result.items():
            for variant, values in variants.items():
                print(f"| {split} | {variant} | {values['correct']}/{values['support']} | {values['accuracy_percent']:.2f}% | {values['macro_f1_percent']:.2f}% |")
        print('\nINT8 Test true-class groups, with all 36 outputs active:')
        for name, values in result['test']['int8']['groups'].items():
            print(f"- {name}: {values['correct']}/{values['support']} = {values['accuracy_percent']:.2f}%")
        print('\nPASS: all four complete matrices agree with the retained summary. No new model execution or trials.')
    return 0

if __name__ == '__main__':
    try:
        sys.exit(main())
    except (OSError, ValueError, KeyError) as error:
        print('RESULT CHECK ERROR:', error, file=sys.stderr)
        sys.exit(1)

# Evaluation evidence: keep the stages separate

## 1. Retained offline36-class experiment

`offline/source_metrics.json` is the supplied full validation/Test evaluation export. The four complete count matrices, per-class/group CSVs and `analysis_summary.json` are retained analysis outputs. No cells or metrics were fabricated to fill missing data.

| Split | Variant | Correct / support | Accuracy |
|---|---|---:|---:|
| Internal validation | Float32 | 700/1,440 | 48.61% |
| Internal validation | INT8 | 694/1,440 | 48.19% |
| External Test | Float32 | 703/1,800 | 39.06% |
| External Test | INT8 | 696/1,800 | 38.67% |

The outer Test split is participant-separated from development. The internal-validation split is not claimed to be participant-separated. All36 classes remain model outputs.

INT8 Test true-class groups **within that same36-output model**:

| True-class group | Correct / support | Accuracy |
|---|---:|---:|
| Letters excluding J/Z | 236/1,200 | 19.67% |
| J/Z | 85/100 | 85.00% |
| Ten words | 375/500 | 75.00% |

These are not three separately trained classifiers. Group membership is based on the known true class; it does not remove the other output classes at inference.

Recalculate using only the Python standard library:

```sh
python tools/summarize_results.py
python tools/summarize_results.py --json
```

The script checks complete matrices, row/column order, per-class Test support and retained summary agreement. It does not re-execute the model or imply that a new training run will reproduce the same scores.

## 2. Historical limited live demonstration

`live/` preserves three byte-identical user-supplied logs, explicit target annotations, all33 unique complete capture rows and an auditable standard-library analysis script.

-39 complete logged occurrences become33 unique captures after six exact repeated Q records are deduplicated.
-22 captures have declared/user-confirmed target labels. Practice/unlabelled captures are retained but not assigned correctness from the predicted label.
-HELLO5/5 is post-familiarisation. Planned Q was4/5, plus an additional1/1; the extra does not erase the planned error. Confirmed YES3/3, Y7/7 and Z1/1 are exploratory small blocks.
-No pooled all-vocabulary live accuracy is claimed.
-Mean classifier wall time: **194.975 ms**. Mean capture-request-to-OLED completion: **2.140 s**.
-**Audio was OFF**. These are not acoustic-onset or sign-to-speech latency measurements.

Those logs belong to the earlier36-class GPIO0 evaluation workflow. `live/RESULTS.md` is its historical standalone review; its use of “current” is relative to that recorded review, **not** the uploadedGPIO14/volume30 source being packaged now. No new physical test is claimed for the manual revision.

To regenerate the historical analysis, run this in a disposable copy if you want to avoid rewriting the tracked result files:

```sh
python evaluation/live/reproduce_analysis.py
```

The script verifies source hashes, annotations, score tables, duplicate accounting and timing consistency; it writes the same review/CSV/manifest outputs next to itself. It does not retrain, flash hardware or access cloud services.

## 3. Current source checks

Current compilation/host-mock checks are documented separately in [docs/VALIDATION.md](../docs/VALIDATION.md). They do not create additional gesture trials, participants, recognition percentages or power/audio measurements. The older40-class principal experiment is a different experiment, not a controlled36-class flex-only comparison.

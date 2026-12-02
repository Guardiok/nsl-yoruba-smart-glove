# IMU36 — limited live demonstration results

## 1. What the supplied records support

The current 36-class IMU-only glove produced live outputs consistent with the user-confirmed or declared test labels **HELLO, YES, Q, Y and Z** in the small blocks below. All **36 model outputs remained active**; no confidence rejection, idle/wear detector or vocabulary reduction was used.

| Target / block | Correct / captures | Interpretation |
|---|---:|---|
| HELLO, initial log runs 7–11 | **5/5** | Post-familiarization/reference-gesture demonstration; earlier six practice captures retained separately |
| Q, planned first five | **4/5** | Run 2 incorrectly predicted NO at a model score of 81.64% |
| Q, additional sixth capture | **1/1** | Additional Q success; does not replace the planned-block error |
| Q, all six logged | **5/6** | Includes the same planned five plus the extra capture; do not add this row to the previous two |
| YES, combined log pre-reset runs 28–30 | **3/3** | User confirmed these were YES attempts; model scores 99.22% each |
| Y, combined log pre-reset runs 31–37 | **7/7** | User confirmed letter Y, not Z; model scores 15.62–19.14% |
| Z, combined log pre-reset run 25 | **1/1** | One user-confirmed Z attempt; model score 47.27%; repeatability is not established by n=1 |

These are **observed small, selected-class blocks**, not an unbiased or participant-independent evaluation of all 36 classes. Their protocols differ: HELLO followed familiarization; Q had a requested five-attempt block and an extra capture; the other blocks were exploratory tests supplied afterward. **No pooled overall accuracy percentage is reported.** Model-score percentages are not recognition accuracy.

Under the agreed argmax-only method, the Y and Z outputs remain correct against their user-confirmed labels despite lower scores. No low-score correct case or high-score error has been filtered away. Ground truth is the user's explicit confirmation, not independent video verification.

## 2. Measured processing and workflow timing

**33 complete, deduplicated live capture records** are available across the three supplied logs. Every complete record reports 150 samples and a 1,490 ms first-to-last span (149 intervals at nominal 100 Hz). No acquisition/inference fault is present in these supplied complete records.

| Metric, all 33 unique valid captures | Mean | Range |
|---|---:|---:|
| Classifier wall time | **194.975 ms** | 194.908–196.014 ms |
| SDK DSP time | 5.199 ms | 5.181–5.432 ms |
| SDK neural-network time | 189.265 ms | 189.202–190.019 ms |
| Capture request → prediction completed | **2.041 s** | 2.037–2.045 s |
| Capture request → OLED result completed | **2.140 s** | 2.136–2.144 s |

Timing includes all 33 complete valid windows, **including practice, incorrect and unlabelled captures**. It is not filtered to successful recognitions. Classifier wall time surrounds the classifier call; application OLED/serial work is outside that interval. Request-to-display includes capture, settling, UI and workflow overhead. These nested metrics must not be added together as separate stages.

The logs report CPU 240 MHz and ESP_NN=1. The Q log and the combined log after reset identify the **baseline configuration** with a main.cpp size-optimization macro (usually -Os), not the optional O3 experiment. This does not prove every operator uses an optimized kernel. The earlier 3,263 ms Studio figure was a reference estimate, not the measured glove baseline.

**Audio was OFF.** Physical sign onset was not instrumented. These records therefore do not establish sign-onset-to-speech latency, Yoruba speech correctness, automatic sign segmentation or wear/idle detection. Short heap snapshots are not a long-duration leak or peak-RAM test.

## 3. Accounting for every supplied record

- Initial HELLO-session log: 11 complete records. Runs 1–6 were user-confirmed practice/reference-gesture mismatch; runs 7–11 were user-confirmed reference HELLO.
- Q log: 6 complete records. First five form the requested block; the sixth is additional.
- Combined log: 22 complete record occurrences. Its pre-reset runs 22–37 add **16 new** captures; its post-reset Q runs 1–6 exactly repeat the six Q records already supplied.
- Total: **39 complete occurrences, 33 unique complete records**, after excluding only the six exact duplicated occurrences. Duplicate checks use the full recorded payload: run, all 36 scores, input/output hashes, timing, window and heap fields—not the predicted label or output hash alone.
- The combined log begins with five score lines from an incomplete, unattributed leading tail. No missing header, run number, true label or extra count has been invented for it.
- Of the 33 unique captures, 22 have user-confirmed/declared target labels used in the block tables. Eleven remain unscored: six known practice/reference-mismatch captures and five later mixed captures whose intended labels were not supplied (pre-reset run 22 predicts H; runs 23, 24, 26 and 27 predict HELLO). These observations remain in `trial_results.csv`; they are neither silently removed nor counted as correct by assuming predictions are truth.
- The ESP32 ROM banner's July 2019 string is **not** the test date. No actual collection date is inferred from it.

The logs demonstrate a limited prototype result, not a completed full-vocabulary or Yoruba/audio validation. The separately audited offline INT8 Test remains **696/1,800 = 38.67%**; selected live demonstrations do not replace it or resolve the deployment-page accuracy discrepancy.

## 4. Suitable concise wording for the write-up

> A limited live demonstration was conducted using the 36-output IMU-only classifier. Following familiarization with the reference gesture, HELLO was correctly classified in five observed captures. The planned five-capture Q block produced four correct predictions, with one further correct Q prediction recorded separately. User-confirmed exploratory blocks produced three correct YES predictions, seven correct Y predictions and one correct Z prediction. Across 33 complete, deduplicated live capture records, mean classifier wall time was 194.975 ms and mean capture-request-to-display time was 2.140 s. These selected, small-sample observations demonstrate limited live operation rather than general 36-class accuracy. Audio was disabled and speech latency was not evaluated.

This is a **standalone evidence review**. The formal report manuscript, original evidence workbook, firmware, model, scaler, class vocabulary, threshold and cloud dataset were **not edited**. No further gesture trials are required to complete this review.

## 5. Files and reproducibility

- `trial_results.csv`: all 33 unique complete capture records, target/phase/correctness fields, timings, source locations and payload fingerprints; unknown correctness is blank.
- `block_summary.csv`: block-level counts and timings. Q summary rows overlap and are explicitly marked; do not sum them.
- `timing_summary.csv`: all-window and per-block timing summaries.
- `source_manifest.json`: input hashes, duplicate accounting, incomplete-tail record and limits.
- `annotations.json`: explicit user confirmations and target provenance.
- `source_logs/`: byte-identical copies of the three supplied files, retaining practice, errors, unknown cases and duplicated occurrences.
- `reproduce_analysis.py`: standard-library Python script. Run `python reproduce_analysis.py` in this folder to regenerate the review and audit outputs. No board, model SDK or internet access is required.

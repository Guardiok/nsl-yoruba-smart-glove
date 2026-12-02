# Dataset provenance and reproducible preparation

## Source, licence and download

**Faisal, Md. Ahasan Atick (2022), *DU-ASL-DATA-GLOVE-DB*, version2.**

- Dataset DOI: https://doi.org/10.6084/m9.figshare.20031017.v2
- Pinned source ZIP: https://ndownloader.figshare.com/files/35776586
- Licence: **CC BY4.0**, https://creativecommons.org/licenses/by/4.0/
- Related study: https://doi.org/10.1038/s41598-022-25108-2
- Source archive: **87,404,674 bytes**
- MD5: `2e3c1ab545d8475ffca7326b89a759f2`
- SHA256: `c03fe6f132cc942a192135a175cce6dfc22fcb460c4248fff9b43f1a7cc7d306`

The source data are **ASL**, used for an NSL-oriented prototype because the selected gestures are quite similar to their intended NSL counterparts. No new NSL/community dataset is claimed.

The large source and generated import archive are **not committed**. This repository contains the small example, provenance/split metadata, compressed complete trial manifest and portable reconstruction scripts. The metadata alone is not an importable sensor dataset.

## Preparation performed

From the public40-class source, the IMU-only experiment retains26 letter labels plus `good`, `goodbye`, `hello`, `hungry`, `me`, `no`, `please`, `sorry`, `yes`, `you`. `bad`, `deaf`, `fine` and `thankyou` are excluded. All36 retained outputs remain active during inference.

- Audit900 selected source CSVs from25 participants.
- Recover10 complete150-row trials per file using timestamp/participant boundaries and a50 ms inter-record gap threshold: **9,000 trials**.
- Retain the16 inertial/derived field strings; remove five flex fields and user-ID from learned inputs.
- Do not rescale, interpolate, denoise, pad, clip or change the retained feature strings.
- Retimestamp each output CSV nominally as0,10,…,1490 ms. This is nominal row indexing, not proof of jitter-free physical acquisition. Original timestamps/ranges remain in the manifest.
- Define an outer participant-separated split before training: **7,200 development-category trials** from20 participants, **1,800 Test trials** from five participants;200/50 per class.

The retained category is called `training` for upload. The historical training job divided its7,200 examples into5,760 fitting and1,440 internal-validation examples. The internal split is **not claimed to be participant-disjoint**.

Test participants: **002,004,010,021,025**. `metadata/subject_split.json` records the deterministic SHA256-ranking rule and why inspected source participants001/008 were kept in development. This is a new experiment split, not a recovered split from the earlier40-class project.

## Included resources

| File | Purpose |
|---|---|
| `example.csv` / `example_source.txt` | One already-counted training trial for schema setup; not an extra trial |
| `metadata/trial_manifest.csv.gz` | All9,000 output/source identities, participant/category, original rows/timing and hashes |
| `metadata/source_recordings.csv` | Source-file audit index |
| `metadata/source_audit.json` | Scope, boundaries and numerical/timing checks |
| `metadata/trial_boundary_audit_note.json` | Why the final boundary threshold is50 ms |
| `metadata/subject_split.json` | Outer development/Test participant assignment |
| `metadata/class_counts.csv` | Expected200 development +50 Test trials per class |
| `metadata/preparation_summary.json` | Retained historical preparation outcome |
| `metadata/model_input_configuration.json` | Input shape and feature order |
| `../tools/dataset/` | Standard-library audit and import-ZIP builder |

`src/KnownYou.h` is a separate retained **source-replay fixture**, derived from participant008's first YOU trial. Its21-column array includes the historical five flex fields; the application selects the16 inertial fields. It is not live input and not a held-out Test success. The source attribution in that header is retained.

## Reconstruct on your computer

Use Python3.9+ without `-O`; assertions are part of the data validation. Download the pinned public ZIP, verify its hash, and keep it unchanged. From the repository root:

```sh
python tools/dataset/audit_source.py "/path/to/ASL-Sensor-Dataglove-Dataset.zip" --work data/generated/audit
python tools/dataset/build_package.py "/path/to/ASL-Sensor-Dataglove-Dataset.zip" --audit data/generated/audit --output data/generated/import
```

The builder writes `data/generated/import/NSL_IMU_36_EdgeImpulse.zip`, metadata, validation results and an example. It refuses to replace an existing final ZIP. Use a fresh output directory for another reconstruction.

An optional `--reference-csv /path/to/you.csv` lets the audit repeat the historical source-byte comparison if you possess that original example. Its absence yields an unperformed optional comparison, not a failed source-data audit.

The audit validates the pinned source MD5. Compare the rebuilt manifest's output/source hashes with the retained compressed manifest to confirm data identity. Trial files and the participant split are deterministic; elapsed-time fields and optional historical checks can differ, so the whole generated ZIP need not match its old container hash. The earlier68,910,137-byte import ZIP was intentionally removed from this workspace; its existence is not implied by the retained metadata.

The scripts prepare files only. They do **not** upload, train, alter the cloud project or require an account/API key. Do not re-upload duplicates merely because you rebuilt a local archive. Follow [IMPORT_GUIDE.md](IMPORT_GUIDE.md) if a new upload is actually needed.

## Interpretation

Feature removal, class reduction and a new split are distinct changes; the40-class principal and36-class alternative are not a controlled flex-only ablation. Source-data performance does not establish physical-glove accuracy. Units, mounting, orientation/yaw reference, feature conventions and capture timing also matter.

Original participant identifiers are the dataset's numeric pseudonyms; no new participant identities or private recordings are added. Preparation does not imply endorsement by the dataset creator. Original attribution/licence notices remain applicable to the included sample, fixture and derived metadata.

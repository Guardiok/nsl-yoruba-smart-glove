# Model contract and local SDK import

## Exact deployment interface

| Property | Required value |
|---|---|
| Edge Impulse project | 1169448 |
| Exported library | `NSL_GLOVE_IMU_inferencing` |
| Window | 150 frames ×16 fields =2,400 float input values |
| Nominal rate | 100 Hz,10 ms sample interval |
| Outputs | 36 source labels, all active |
| Deployment | INT8, Edge Optimized Neural (EON) compiler export |
| Input preprocessing | Exported scaler; no extra application scaler |

Ordered fields:

```text
Qw Qx Qy Qz GYRx GYRy GYRz ACCx ACCy ACCz
ACCx_body ACCy_body ACCz_body ACCx_world ACCy_world ACCz_world
```

`ModelContract.h` maps this interface against the export's axis string. `main.cpp` contains dimension/project assertions; `Codebook.h` supplies the label-to-output association. Six physical accelerometer/gyro axes contribute measured and derived fields. Do not substitute the earlier21-field/40-class principal export.

The uploaded application retains its existing SI-unit feature calculations. The source dataset's numeric strings are also retained during data preparation; matching dimensions alone is not proof that different devices, mounting, calibration and feature conventions are equivalent.

## Why the model library is not in public Git

Thirty-eight files in the supplied export—including model metadata, compiled-model sources and some SDK DSP files—contain notices stating that use requires an active paid Edge Impulse subscription and compliance with applicable terms. The SDK's general licence also explicitly permits file-specific exceptions. A general SDK licence must not be used to erase those exceptions.

This repository therefore does **not** publish the supplied export or a firmware binary containing it. No licence header is stripped, rewritten or replaced. This is a cautious packaging boundary, not a determination of the project owner's contractual rights.

See the actual notices in your export and the applicable [Edge Impulse terms](https://edgeimpulse.com/legal/terms-of-service) / [enterprise terms](https://edgeimpulse.com/legal/enterprise-terms-of-service). Confirm any public-redistribution permission with the platform if needed.

## Import an export you are authorised to use

From the repository root:

```sh
python tools/import_model_sdk.py --archive "/path/to/NSL_Glove_Manual_Demo_Vol25_v1.zip" --accept-model-terms
python tools/verify_project.py --require-sdk
```

You may instead provide a standalone library archive **only if** all expected files match. The importer checks every file against `provenance/model_sdk_sha256.json`, refuses a different model/scaler, rejects unsafe paths/symlinks, and never executes archive content. It refuses to overwrite an installed library.

The1,336 expected files install under:

```text
lib/NSL_GLOVE_IMU_inferencing/
```

That entire directory is Git-ignored. Do not force-add it merely to bypass the publication boundary. A newer export requires an intentional model/manifest review, not silent hash regeneration. Public checks and host tests work without the SDK; an actual ESP32 build requires it.

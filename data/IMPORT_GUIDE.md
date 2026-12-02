# Import a reconstructed36-class package

This is a reproducibility guide for preparing a **new** experiment project. The historical project was already imported and trained; do not duplicate its data unnecessarily. First rebuild the sensor package as described in [README.md](README.md). The repository's retained metadata alone cannot be uploaded as9,000 sensor recordings.

## Configure the CSV schema first

1. Use a separate16-field project; do not mix it with the principal21-field/40-class experiment.
2. Extract the generated `NSL_IMU_36_EdgeImpulse.zip` locally.
3. In Studio → Data acquisition → CSV Wizard, select one training CSV. The repository's `example.csv` is a copy of an already-counted training trial, not an additional sample.
4. Set comma separator, header present, multi-row time series. `timestamp` is relative milliseconds; spacing is nominal10 ms /100 Hz.
5. Select only the16 `Qw` through `ACCz_world` fields as sensor values. No label or participant-ID column is a learned input.
6. Keep each150-row file as one sample. Use a1,500 ms or longer import limit if requested; do not split it into shorter gestures.
7. Confirm16 channels and10 ms interval in the preview. The wizard configures the schema; it does not bulk-upload the dataset.

## Preserve labels and the outer Test split

The generated package contains `info.labels` with explicit paths, labels, categories and numeric participant metadata. From its extracted root, use a locally authenticated Edge Impulse uploader, for example:

```sh
npm install -g edge-impulse-cli
edge-impulse-uploader --info-file info.labels
```

Check the intended project before upload. Follow the installed uploader's current help/documentation for login/reset details; never share account passwords/API keys in an issue or chat.

Alternatively, upload `training/` as TRAINING and `testing/` as TESTING, with filename labels taken from the prefix before the first dot. Do **not** let an automatic random category split replace the explicit participant assignment.

Expected totals:

| Category | Trials | Participants | Per class |
|---|---:|---:|---:|
| Training/development | 7,200 | 20 | 200 |
| Testing | 1,800 | 5 | 50 |

Test participant IDs are002,004,010,021,025; none may appear in development. Retry failed uploads only. Do not upload documentation/manifests as sensor CSVs, or add the example as a duplicate trial.

## Training and export

- Input100 Hz;1,500 ms window;150 frames ×16 fields =2,400 raw values.
- Use the correct field order in `metadata/model_input_configuration.json`.
- Fit preprocessing on training data only and export it with the model. Do not reuse the21-field scaler/weights or add a second live scaler.
- The retained expert code and historical settings are documented in [training](../training/README.md).
- Report the actual internal validation split honestly; the external five-participant Test split does not make internal validation automatically participant-disjoint.
- Check platform account quotas and deployment terms before upload/training/export.
- Evaluate the untouched Test category and preserve actual results. A new run can differ; do not present the retained historical metrics as a result of your new run.
- Export the model library. Changing dimension/count macros in an old library is not training or conversion.

Official references:

- https://docs.edgeimpulse.com/studio/projects/data-acquisition/csv-wizard
- https://docs.edgeimpulse.com/tools/clis/edge-impulse-cli/uploader
- https://docs.edgeimpulse.com/studio/projects/impulse-design

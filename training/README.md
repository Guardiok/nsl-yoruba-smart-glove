# Historical training configuration

`edge_impulse_expert.py` is the supplied **Keras expert-editor code**, preserved byte-for-byte. It expects Studio-provided globals such as `args`, `train_dataset`, `validation_dataset`, `classes` and callbacks. Running it as a normal standalone Python program will not reconstruct those objects.

`logs/job_56436937.txt` is the retained user-supplied training log, including its original platform-rendered timestamps and project/job references. Those embedded timestamps are source metadata, not dates invented by this repository or evidence of a new training run.

## Recorded run

| Setting / outcome | Evidence |
|---|---|
| Input | Flat2,400 features reshaped to150×16 |
| Architecture | LSTM32 (sequences) → Dropout0.2 → LSTM16 (last output) → Dropout0.2 → Dense16 ReLU → Dense36 softmax |
| Parameters | 10,292 trainable |
| Loss | Categorical cross-entropy |
| Optimizer | Adam; β₁0.9, β₂0.999 |
| Learning rate | **Code fallback0.0005**; resolved runtime argument is not printed |
| Epochs | 50 completed, confirmed in log |
| Batch | 32, confirmed in log |
| Fitting / internal validation | 5,760 /1,440 windows |
| Checkpoint rule | Best validation loss |
| Numerical random seed | Not explicitly recorded; do not infer0 or42 |

Studio's selected StandardScaler is outside the neural model and included in the deployment export. The firmware must not standardise a second time. Dropout is training-only; it is not a mechanism to disable live model classes.

The final epoch prints training accuracy49.62% and validation accuracy48.47%. The retained post-conversion evaluation separately reports float32 validation48.61% and INT8 validation48.19%. These are different reported stages; do not overwrite one with the other or invent a cause for the difference.

The outer Test category contains1,800 trials from five participants excluded from development. The1,440 internal-validation windows are not claimed to come from participants excluded from the5,760 fitting examples.

## Reuse

Rebuild/import the data first, create the matching input/preprocessing pipeline in an authorised Studio project, inspect the supplied expert script and retain the platform's current fitting/export hooks. Platform versions, seeds and runtime settings may change results. This repository has not trained or retrained the model while being packaged.

[Dataset reconstruction](../data/README.md) · [Retained results](../evaluation/README.md) · [Deployment contract](../model/README.md)

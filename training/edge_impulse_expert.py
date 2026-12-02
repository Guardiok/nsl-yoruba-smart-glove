# Corrected training layout: proposal Section 3.5.2 / Figure 3.17.
# Paste this complete file into this project's Keras (expert) editor.
# It uses Edge Impulse-provided globals; it is not a standalone trainer.
import tensorflow as tf
from tensorflow.keras.models import Sequential
from tensorflow.keras.layers import Dense, InputLayer, Reshape, LSTM, Dropout
from tensorflow.keras.optimizers.legacy import Adam

# Preserve the current Studio settings and template defaults.
EPOCHS = args.epochs or 50
LEARNING_RATE = args.learning_rate or 0.0005
ENSURE_DETERMINISM = args.ensure_determinism
BATCH_SIZE = args.batch_size or 32

TIME_STEPS = 150
CHANNELS = 16
INPUT_FEATURES = TIME_STEPS * CHANNELS
EXPECTED_CLASSES = 36
# Proposed initial rate: the proposal leaves dropout rates for validation.
# Keras uses the fraction DROPPED; 0.2 drops 20%, not keeps 20%.
DROPOUT_RATE = 0.2

if int(classes) != EXPECTED_CLASSES:
    raise ValueError(
        f"Expected {EXPECTED_CLASSES} classes, received {classes}. "
        "Check this IMU-only project's labels before training."
    )

# Inspect unbatched feature vectors without consuming/shuffling any samples.
for split_name, dataset in (("training", train_dataset),
                            ("validation", validation_dataset)):
    feature_shape = dataset.element_spec[0].shape
    if feature_shape.rank is not None and feature_shape.rank != 1:
        raise ValueError(
            f"Expected flat, unbatched {INPUT_FEATURES}-value {split_name} "
            f"features, received shape {feature_shape}."
        )
    if (feature_shape.rank == 1 and feature_shape[0] is not None
            and int(feature_shape[0]) != INPUT_FEATURES):
        raise ValueError(
            f"Expected {INPUT_FEATURES} {split_name} features, "
            f"received {feature_shape[0]}. Check the window and axes."
        )

# Preserve the supplied template's batching and determinism behaviour.
if not ENSURE_DETERMINISM:
    train_dataset = train_dataset.shuffle(buffer_size=BATCH_SIZE*4)
train_dataset = train_dataset.batch(BATCH_SIZE, drop_remainder=False)
validation_dataset = validation_dataset.batch(BATCH_SIZE, drop_remainder=False)

# Studio's selected StandardScaler handles normalization outside this model.
# Do NOT add another scaler/Normalization layer or transpose the sensor axes.
# The second LSTM returns only its final timestep, matching the old last-step
# selection. Keep ordinary compact LSTMs rather than expanding every timestep.
model = Sequential()
model.add(InputLayer(input_shape=(INPUT_FEATURES,), name='imu_window'))
model.add(Reshape((TIME_STEPS, CHANNELS), name='imu_sequence'))
model.add(LSTM(32, return_sequences=True, name='lstm_32'))
model.add(Dropout(DROPOUT_RATE, name='dropout_after_lstm_32'))
model.add(LSTM(16, return_sequences=False, name='lstm_16'))
model.add(Dropout(DROPOUT_RATE, name='dropout_after_lstm_16'))
model.add(Dense(16, activation='relu', name='dense_16'))
model.add(Dense(classes, name='y_pred', activation='softmax'))
model.summary()

# Preserve the supplied optimizer, Studio callback and fit/export hooks.
opt = Adam(learning_rate=LEARNING_RATE, beta_1=0.9, beta_2=0.999)
callbacks.append(BatchLoggerCallback(BATCH_SIZE, train_sample_count, epochs=EPOCHS, ensure_determinism=ENSURE_DETERMINISM))

model.compile(loss='categorical_crossentropy', optimizer=opt, metrics=["accuracy"])
model.fit(train_dataset, epochs=EPOCHS, validation_data=validation_dataset, verbose=2, callbacks=callbacks)

# Keep the supplied template's quantization setting.
# Dropout is training-only; do not add recurrent_dropout to the LSTM cells.
disable_per_channel_quantization = False

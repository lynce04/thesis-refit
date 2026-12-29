"""
Task 2 models: TCN on 60 one-minute values.
"""
import keras
from keras import layers

DILATIONS = [1, 2, 4, 8]       # kernel 3: the last value sees 1 + 2 * (1+2+4+8) = 31 minutes back


def encoder(x, filters):
    for d in DILATIONS:
        x = layers.Conv1D(filters, 3, padding="causal", activation="relu", dilation_rate=d)(x)
    return x


def build_autoencoder(window=60, filters=16, latent=8, batch_size=None):
    inputs = keras.Input(shape=(window, 1), batch_size=batch_size)
    x = layers.Flatten()(encoder(inputs, filters))
    x = layers.Dense(latent, name="latent")(x)                 # bottleneck: 60 values -> 8 numbers
    x = layers.Dense(64, activation="relu")(x)
    outputs = layers.Dense(window)(x)                          # rebuild the 60 values
    return keras.Model(inputs, outputs)


def build_classifier(window=60, filters=16, batch_size=None):
    inputs = keras.Input(shape=(window, 1), batch_size=batch_size)
    x = layers.Flatten()(encoder(inputs, filters))
    outputs = layers.Dense(1, activation="sigmoid")(x)         # probability "anomaly"
    return keras.Model(inputs, outputs)

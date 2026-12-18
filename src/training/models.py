"""
Model builders (E24, E25). Window: 6 points before + anchor + n points after.
batch_size=None for training; batch_size=1 to build the same model for TFLite conversion (E25).
"""
import keras
from keras import layers

from src.training.data import LABELS


def build_tcn(window_length=9, filters=16, kernel_size=3, batch_size=None):
    inputs = keras.Input(shape=(window_length, 1), batch_size=batch_size)
    x = layers.Conv1D(filters, kernel_size, padding="causal", activation="relu")(inputs)
    x = layers.Conv1D(filters, kernel_size, padding="causal", activation="relu", dilation_rate=2)(x)
    x = layers.Flatten()(x)
    outputs = layers.Dense(len(LABELS), activation="softmax")(x)
    return keras.Model(inputs, outputs)


def build_lstm(window_length=9, units=16, num_layers=1, batch_size=None):
    inputs = keras.Input(shape=(window_length, 1), batch_size=batch_size)
    x = inputs
    for i in range(num_layers):
        last = i == num_layers - 1
        x = layers.LSTM(units, return_sequences=not last, unroll=True)(x)   # unroll: needed for TFLite Micro (E25)
    outputs = layers.Dense(len(LABELS), activation="softmax")(x)
    return keras.Model(inputs, outputs)

@keras.saving.register_keras_serializable(package="thesis")
class PositionEmbedding(layers.Layer):
    """Learned position vector per time step, added to the input (the model knows which point is which)."""

    def build(self, input_shape):
        self.positions = self.add_weight(shape=(input_shape[1], input_shape[2]), initializer="random_normal", name="positions")

    def call(self, x):
        return x + self.positions


def build_transformer(window_length=9, d_model=16, num_heads=2, batch_size=None):
    inputs = keras.Input(shape=(window_length, 1), batch_size=batch_size)
    x = layers.Dense(d_model)(inputs)                       # 1 value -> d_model values per time step
    x = PositionEmbedding()(x)
    attn = layers.MultiHeadAttention(num_heads=num_heads, key_dim=d_model // num_heads)(x, x)
    x = layers.LayerNormalization()(x + attn)               # residual + norm
    ff = layers.Dense(2 * d_model, activation="relu")(x)    # feed-forward part of the encoder block
    ff = layers.Dense(d_model)(ff)
    x = layers.LayerNormalization()(x + ff)
    x = layers.Flatten()(x)
    outputs = layers.Dense(len(LABELS), activation="softmax")(x)
    return keras.Model(inputs, outputs)


BUILDERS = {"tcn": build_tcn, "lstm": build_lstm, "transformer": build_transformer}
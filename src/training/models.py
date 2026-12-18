"""
Model builders (E24, E25). Window: 6 points before + anchor + n points after.
"""
import keras
from keras import layers

from src.training.data import LABELS


def build_tcn(window_length=9, filters=16, kernel_size=3):
    inputs = keras.Input(shape=(window_length, 1))
    x = layers.Conv1D(filters, kernel_size, padding="causal", activation="relu")(inputs)
    x = layers.Conv1D(filters, kernel_size, padding="causal", activation="relu", dilation_rate=2)(x)
    x = layers.Flatten()(x)
    outputs = layers.Dense(len(LABELS), activation="softmax")(x)
    return keras.Model(inputs, outputs)
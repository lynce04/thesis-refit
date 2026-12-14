"""
Smoke test (E25): can LSTM, TCN and Tiny Transformer be converted to pure INT8 TFLite?
Usage: python -m src.training.smoke_test_tflite
"""
import tensorflow as tf
from tensorflow import keras
from tensorflow.keras import layers
import numpy as np
import os

def build_lstm():  # Long Short-Term Memory
    inputs = keras.Input(shape=(9, 1),batch_size=1)
    x = layers.LSTM(16 ,unroll=True)(inputs)
    outputs = layers.Dense(6, activation="softmax")(x)
    return keras.Model(inputs, outputs)
 
def build_tcn(): #Temporal Convolutional Network
    inputs = keras.Input(shape=(9, 1), batch_size=1)
    x= layers.Conv1D(16, 3, padding="causal", activation="relu")(inputs)
    x= layers.Conv1D(16, 3, padding="causal", activation="relu",dilation_rate =2)(x)
    x= layers.GlobalAveragePooling1D()(x)
    outputs = layers.Dense(6, activation="softmax")(x)
    return keras.Model(inputs, outputs)
  
def build_transformer():
    inputs = keras.Input(shape=(9, 1),batch_size=1)
    x = layers.Dense(16)(inputs)
    attn = layers.MultiHeadAttention(num_heads=2, key_dim=8)(x, x)
    x = layers.LayerNormalization()(x + attn)
    x = layers.GlobalAveragePooling1D()(x)
    outputs = layers.Dense(6, activation="softmax")(x)
    return keras.Model(inputs, outputs)
  
def representative_data():
    for _ in range(100):
        yield [np.random.randn(1, 9, 1).astype(np.float32)]  # example inputs to learn value ranges


def convert_int8(model):
    converter = tf.lite.TFLiteConverter.from_keras_model(model)
    converter.optimizations = [tf.lite.Optimize.DEFAULT]             # turn on quantization
    converter.representative_dataset = representative_data           # data to measure ranges
    converter.target_spec.supported_ops = [tf.lite.OpsSet.TFLITE_BUILTINS_INT8]  # pure INT8 or fail
    converter.inference_input_type = tf.int8                         # input is int8
    converter.inference_output_type = tf.int8                        # output is int8
    return converter.convert()    # bytes of the .tflite file
  
  
  
model_builders = [
    ("lstm", build_lstm),                      # (name, function) – the function itself, no ()
    ("tcn", build_tcn),
    ("transformer", build_transformer),
]

os.makedirs("models", exist_ok=True)           # create folder models/, no error if it exists

for name, build in model_builders:             # name = "lstm", build = build_lstm, ...
    print(f"\n===== {name} =====")             # header, so the output is easy to read
    try:
        model = build()                        # NOW call the function → creates the model
        tflite_model = convert_int8(model)
        size_kb = len(tflite_model) / 1024     # bytes → KB
        print(f"{name}: OK, size {size_kb:.1f} KB")
        tf.lite.experimental.Analyzer.analyze(model_content=tflite_model)   # prints the operations
        with open(f"models/smoke_{name}.tflite", "wb") as f:      # "wb" = write bytes
            f.write(tflite_model)
    except Exception as e:                     # if conversion fails …
        print(f"{name}: conversion FAILED: {e}")   # … print why and go on

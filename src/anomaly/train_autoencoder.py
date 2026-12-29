"""
Task 2, step 1: TCN autoencoder on normal windows vs. the two baselines, on validation (protocol section 6).
Usage: python -m src.anomaly.train_autoencoder
"""
import keras
import numpy as np
import pandas as pd

from src.anomaly.models import build_autoencoder
from src.anomaly.profile_data import load_profiles, fit_scale, normalize, report

LATENTS = [4, 8, 16]            # compared with seed 0, the best one gets 3 seeds
SEEDS = [0, 1, 2]

train, val = load_profiles("train"), load_profiles("val")
normal = np.flatnonzero(train["y"] == 0)[::3]                  # learn only what is normal; every 3rd window (runtime)
scale = fit_scale(train["X"][normal])
Xn, Xv = normalize(train["X"][normal], scale), normalize(val["X"], scale)
print(f"scale {scale:.4f}, train {Xn.shape}, val {Xv.shape}, chance level {val['y'].mean():.4f}", flush=True)

rows = [report("z-score", val, val["z"]), report("runtime limit", val, val["runtime"].astype(float))]
print(pd.DataFrame(rows).round(3).to_string(index=False), flush=True)

quiet = np.flatnonzero(val["y"] == 0)[::7]                     # normal validation windows for early stopping
done = {}
for seed in SEEDS:
    for latent in (LATENTS if seed == 0 else [max(done, key=done.get)]):
        keras.utils.set_random_seed(seed)
        model = build_autoencoder(latent=latent)
        model.compile(optimizer=keras.optimizers.Adam(0.001), loss="mse")
        stop = keras.callbacks.EarlyStopping(monitor="val_loss", patience=3, restore_best_weights=True)
        h = model.fit(Xn, Xn[..., 0], validation_data=(Xv[quiet], Xv[quiet][..., 0]),
                      epochs=30, batch_size=512, callbacks=[stop], verbose=0)
        error = np.mean((model.predict(Xv, batch_size=4096, verbose=0) - Xv[..., 0]) ** 2, axis=1)
        model.save(f"models/ae_latent{latent}_seed{seed}.keras")
        rows.append({**report(f"autoencoder latent {latent} seed {seed}", val, error), "epochs": len(h.history["loss"])})
        if seed == 0:
            done[latent] = rows[-1]["pr_auc"]
        print(pd.DataFrame(rows[-1:]).round(3).to_string(index=False, header=False), flush=True)
        pd.DataFrame(rows).round(4).to_csv("reports/anomaly_val_autoencoder.csv", index=False)

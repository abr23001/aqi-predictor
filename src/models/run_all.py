"""Train and evaluate every model on the same windows; write tables and plots.

Run from the project root:
    python src/models/run_all.py --only baselines     (persistence, climatology, linear: seconds)
    python src/models/run_all.py                      (+ RNN, LSTM, GRU, 5 seeds each: about 6 minutes)
    python src/models/run_all.py --seeds 1            (one seed each: about a minute)
Needs your TODOs in src/evaluation/metrics.py, src/models/baselines.py, rnn.py and train.py.

Outputs:
    reports/tables/results_{val,test}.csv     one row per model and horizon (all metrics);
                                              recurrent models: metrics averaged over the seeds
    reports/tables/results_seeds_{val,test}.csv   recurrent models only, one row per seed and horizon
    reports/tables/results_summary.csv        test MAE / RMSE / R² / category accuracy at h = 1, 6, 12, 24
    reports/figures/mae_by_horizon.png        test MAE vs horizon, one line per model
    reports/figures/training_curves.png       validation loss per epoch (one line per model and seed)
    models/{rnn,lstm,gru}_seed{s}.pt          trained weights

Seeds: a network starts from random weights, so its score depends on the seed. Each recurrent model is
trained once per seed (0, 1, 2, ...), with the seed set BEFORE the model is built, so every run repeats.
"""
import argparse
import sys
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")  # save plots to files without opening windows
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import torch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src" / "models"))
sys.path.insert(0, str(ROOT / "src" / "evaluation"))
from baselines import climatology, fit_linear, persistence, predict_linear  # noqa: E402
from metrics import majority_class_accuracy, results_table  # noqa: E402
from rnn import Forecaster  # noqa: E402
from train import fit_scaler, predict, scale, train_model  # noqa: E402

TABLES, FIGURES, MODELS = ROOT / "reports" / "tables", ROOT / "reports" / "figures", ROOT / "models"
SETTINGS = dict(hidden=64, layers=1)                                   # model size
TRAINING = dict(epochs=100, patience=10, lr=1e-3, batch=128, seed=0)   # optimiser and early stopping


def load_windows():
    data = np.load(ROOT / "data" / "processed" / "windows.npz")
    split, features = data["split"], list(data["features"])
    sets = {name: (data["X"][split == name], data["y"][split == name]) for name in ["train", "val", "test"]}
    return sets, features


def run_baselines(sets, features):
    """Predictions of persistence, climatology, and ridge for the val and test windows."""
    (X_tr, y_tr), aqi = sets["train"], features.index("aqi")
    start = time.time()
    linear = fit_linear(X_tr, y_tr)
    print(f"  linear regression fitted in {time.time() - start:.0f}s")
    return {name: {"persistence": persistence(X, aqi),
                   "climatology": climatology(y_tr, len(X)),
                   "linear": predict_linear(linear, X)}
            for name, (X, _) in sets.items() if name != "train"}


def run_recurrent(sets, cells, epochs, seeds):
    """Scale with training statistics, train each recurrent model once per seed, return unscaled predictions.

    predictions[split][cell] is a list with one (n, 24) array per seed.
    """
    (X_tr, y_tr), (X_va, y_va) = sets["train"], sets["val"]
    mean, std = fit_scaler(X_tr)
    y_mean, y_std = y_tr.mean(), y_tr.std()           # the target is scaled too, then un-scaled after
    Xs = {name: scale(X, mean, std).astype(np.float32) for name, (X, _) in sets.items()}
    ys = {name: ((y - y_mean) / y_std).astype(np.float32) for name, (_, y) in sets.items()}

    predictions, curves = {"val": {}, "test": {}}, {}
    MODELS.mkdir(exist_ok=True)
    for cell in cells:
        print(f"\n  training {cell.upper()} ({seeds} seed{'s' if seeds > 1 else ''}) ...")
        curves[cell] = []
        for name in ["val", "test"]:
            predictions[name][cell] = []
        for seed in range(seeds):
            start = time.time()
            torch.manual_seed(seed)                   # BEFORE building: fixes the starting weights
            model = Forecaster(n_features=X_tr.shape[2], cell=cell, **SETTINGS)
            model, history = train_model(model, Xs["train"], ys["train"], Xs["val"], ys["val"],
                                         **{**TRAINING, "epochs": epochs, "seed": seed}, verbose=False)
            print(f"  {cell.upper()} seed {seed}: {len(history)} epochs, best val loss {min(history):.4f}, "
                  f"{time.time() - start:.0f}s")
            torch.save(model.state_dict(), MODELS / f"{cell}_seed{seed}.pt")
            curves[cell].append(history)
            for name in ["val", "test"]:
                predictions[name][cell].append(predict(model, Xs[name]) * y_std + y_mean)
    return predictions, curves


def write_outputs(sets, predictions, curves):
    TABLES.mkdir(parents=True, exist_ok=True)
    FIGURES.mkdir(parents=True, exist_ok=True)
    for name in ["val", "test"]:
        y = sets[name][1]
        tables, per_seed = [], []
        for model, pred in predictions[name].items():
            if isinstance(pred, list):                # recurrent: one table per seed, then the average
                runs = pd.concat([results_table(y, p, model).assign(seed=s) for s, p in enumerate(pred)])
                per_seed.append(runs)
                tables.append(runs.drop(columns="seed").groupby(["model", "horizon"], as_index=False,
                                                                sort=False).mean())
            else:
                tables.append(results_table(y, pred, model))
        table = pd.concat(tables)
        table.round(4).to_csv(TABLES / f"results_{name}.csv", index=False)
        if per_seed:
            seeds = pd.concat(per_seed)
            seeds.round(4).to_csv(TABLES / f"results_seeds_{name}.csv", index=False)
        print(f"\n{name.upper()}: majority class ('always Moderate') accuracy "
              f"{majority_class_accuracy(y):.1%}")
        if name == "test":
            summary = table[table["horizon"].isin([1, 6, 12, 24])].pivot(index="model", columns="horizon")
            summary = summary[["mae", "rmse", "r2", "category_accuracy"]].round(3)
            summary.to_csv(TABLES / "results_summary.csv")
            print(summary.to_string())
            if per_seed:
                h24 = seeds[seeds["horizon"] == 24].groupby("model", sort=False)["mae"]
                print("\nTEST MAE at 24 h across seeds (mean, min - max):")
                for model, mae in h24:
                    print(f"  {model:5s} {mae.mean():6.2f}   {mae.min():.2f} - {mae.max():.2f}")

            fig, ax = plt.subplots(figsize=(8, 4.5))
            for model, group in table.groupby("model", sort=False):
                ax.plot(group["horizon"], group["mae"], marker="o", markersize=3, label=model)
            ax.set(xlabel="Forecast horizon (hours ahead)", ylabel="MAE (AQI points)",
                   title="Test error by horizon, Harris County (Oct–Dec 2024)")
            ax.grid(alpha=0.3)
            ax.legend()
            fig.tight_layout()
            fig.savefig(FIGURES / "mae_by_horizon.png", dpi=150)

    if curves:
        fig, ax = plt.subplots(figsize=(8, 4.5))
        for i, (cell, histories) in enumerate(curves.items()):
            for s, history in enumerate(histories):
                ax.plot(range(1, len(history) + 1), history, color=f"C{i}", alpha=0.7,
                        label=cell.upper() if s == 0 else None)
        ax.set(xlabel="Epoch", ylabel="Validation loss (MSE, scaled)", title="Training curves")
        ax.grid(alpha=0.3)
        ax.legend()
        fig.tight_layout()
        fig.savefig(FIGURES / "training_curves.png", dpi=150)
    print(f"\nSaved tables to {TABLES.relative_to(ROOT)} and plots to {FIGURES.relative_to(ROOT)}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--only", choices=["baselines"], help="skip the recurrent models")
    parser.add_argument("--models", default="rnn,lstm,gru", help="comma-separated: rnn,lstm,gru")
    parser.add_argument("--epochs", type=int, default=TRAINING["epochs"])
    parser.add_argument("--seeds", type=int, default=5, help="training runs per recurrent model")
    args = parser.parse_args()

    sets, features = load_windows()
    print("windows:", {name: len(X) for name, (X, _) in sets.items()})
    predictions = run_baselines(sets, features)
    curves = {}
    if args.only != "baselines":
        recurrent, curves = run_recurrent(sets, args.models.split(","), args.epochs, args.seeds)
        for name in predictions:
            predictions[name].update(recurrent[name])
    write_outputs(sets, predictions, curves)


if __name__ == "__main__":
    main()

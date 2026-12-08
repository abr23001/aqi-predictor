"""How good is a forecast? Error metrics for each forecast horizon.            YOU write the # TODO lines.

Every function gets
    y_true  (n, 24)   the real AQI    for n forecasts, 24 hours ahead each
    y_pred  (n, 24)   the predicted AQI, same shape
Column h-1 holds horizon h (column 0 = 1 hour ahead, column 23 = 24 hours ahead).
"Per horizon" means: one number per column, so each function returns an array of shape (24,).

Check your work:   python src/evaluation/metrics.py      -> prints "metrics.py: all checks passed"
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "features"))
from aqi import category  # category(array of AQI values) -> array of EPA category names


def mae_per_horizon(y_true, y_pred):
    """Mean absolute error for each horizon: average of |true - predicted| down each column."""
    # TODO (1 line). Hint: np.abs(...), then .mean(axis=0) averages over the rows (the n forecasts).
    return np.abs(y_true - y_pred).mean(axis=0)


def rmse_per_horizon(y_true, y_pred):
    """Root mean squared error for each horizon: sqrt of the average squared error down each column."""
    # TODO (1 line). Hint: like MAE, but square the errors, average, then np.sqrt.
    x_bar = (y_true - y_pred)**2
    return np.sqrt(x_bar.mean(axis=0))


def r2_per_horizon(y_true, y_pred):
    """R² for each horizon: 1 - (sum of squared errors) / (sum of squares around the column's mean).

    1.0 = perfect; 0.0 = no better than always predicting the mean of the true values.
    """
    # TODO (about 3 lines):
    #   ss_res = squared errors, summed down each column
    #   ss_tot = (y_true - the column means of y_true) squared, summed down each column
    #   return 1 - ss_res / ss_tot
    # Hint: y_true.mean(axis=0) gives the 24 column means.
    ss_res = ((y_true - y_pred)**2).sum(axis=0)
    ss_tot = ((y_true - y_true.mean(axis=0))**2).sum(axis=0)
    return 1 - ss_res / ss_tot


def category_accuracy_per_horizon(y_true, y_pred):
    """Share of forecasts that land in the same EPA category (Good, Moderate, ...) as the truth."""
    # TODO (about 3 lines). category() works on a 1-D array, so:
    #   1. flatten both arrays (.ravel()), turn each into categories with category(...)
    #   2. compare them with ==, which gives True/False per value
    #   3. .reshape(y_true.shape) back to (n, 24), then .mean(axis=0)  (True counts as 1)
    cat_yt = category(y_true.ravel())
    cat_yp = category(y_pred.ravel())
    return (cat_yp == cat_yt).reshape(y_true.shape).mean(axis=0)


def results_table(y_true, y_pred, model):
    """One row per horizon with every metric. (Written for you; uses your four functions.)"""
    return pd.DataFrame({
        "model": model,
        "horizon": np.arange(1, y_true.shape[1] + 1),
        "n": len(y_true),
        "mae": mae_per_horizon(y_true, y_pred),
        "rmse": rmse_per_horizon(y_true, y_pred),
        "r2": r2_per_horizon(y_true, y_pred),
        "category_accuracy": category_accuracy_per_horizon(y_true, y_pred),
    })


def majority_class_accuracy(y_true, label="Moderate"):
    """Accuracy of always guessing one category. Report it next to category accuracy:
    in Houston "always Moderate" is already right ~80 % of the time."""
    return (category(y_true.ravel()) == label).mean()


if __name__ == "__main__":
    truth = np.array([[50.0, 100.0], [60.0, 120.0]])   # 2 forecasts, 2 horizons
    guess = np.array([[52.0, 90.0], [56.0, 120.0]])
    assert np.allclose(mae_per_horizon(truth, guess), [3.0, 5.0]), "MAE should be [3, 5]"
    assert np.allclose(rmse_per_horizon(truth, guess), [np.sqrt(10), np.sqrt(50)]), "RMSE should be [3.16, 7.07]"
    assert np.allclose(r2_per_horizon(truth, guess), [1 - 20 / 50, 1 - 100 / 200]), "R² should be [0.6, 0.5]"
    assert np.allclose(category_accuracy_per_horizon(truth, guess), [0.5, 1.0]), \
        "category accuracy should be [0.5, 1.0]: 50 is Good but 52 is Moderate"
    assert results_table(truth, guess, "test").shape == (2, 7)
    print("metrics.py: all checks passed")

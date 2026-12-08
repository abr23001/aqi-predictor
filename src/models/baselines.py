"""Baselines: simple forecasts the neural networks must beat.                 YOU write the # TODO lines.

Inputs come from data/processed/windows.npz (built by src/features/windows.py):
    X  (n, 48, 25)   48 past hours x 25 features, oldest hour first, so X[:, -1, :] is hour t (now)
    y  (n, 24)       AQI for the next 24 hours
Every function returns predictions of shape (n, 24).

Check your work:   python src/models/baselines.py      -> prints "baselines.py: all checks passed"
"""
import numpy as np
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler


def persistence(X, aqi_column):
    """Repeat the AQI of the last hour (hour t) for all 24 hours ahead.

    aqi_column = position of "aqi" among the 25 features (run_all.py passes it in).
    """
    # TODO (about 2 lines):
    #   1. last = the AQI at the last input hour for every example -> shape (n,)
    #      Hint: X[:, -1, aqi_column]
    last = X[:, -1, aqi_column]
    #   2. repeat it 24 times side by side -> shape (n, 24)
    #      Hint: np.repeat(last[:, None], 24, axis=1)   ([:, None] turns (n,) into (n, 1))
    return np.repeat(last[:, None], 24, axis=1)



def climatology(y_train, n):
    """Predict the average training AQI for every example and every hour: the 'no information' baseline."""
    # TODO (1 line). Hint: np.full((n, 24), <the mean of y_train>)
    return np.full((n, 24), y_train.mean(axis=0))

def fit_linear(X_train, y_train, alpha=1.0):
    """Ridge regression on the flattened window: all 48 x 25 = 1,200 numbers -> 24 outputs.

    A linear model can't read a sequence, so we flatten each window into one long row.
    Ridge = linear regression with a small penalty on large weights (alpha), which keeps
    1,200 correlated inputs from blowing up. The scaler is fitted on TRAINING data only.
    Returns the fitted model.
    """
    # TODO (about 3 lines):
    #   1. flat = X_train reshaped to (n, 48 * 25).  Hint: X_train.reshape(len(X_train), -1)
    #   2. model = make_pipeline(StandardScaler(), Ridge(alpha=alpha))
    #   3. model.fit(flat, y_train), then return model
    flat = X_train.reshape(len(X_train), -1)
    model = make_pipeline(StandardScaler(), Ridge(alpha=alpha))
    model.fit(flat, y_train)
    return model


def predict_linear(model, X):
    """Predictions of a fitted linear model on windows X -> (n, 24)."""
    # TODO (1 line). Hint: flatten X the same way as in fit_linear, then model.predict(...)
    flat = X.reshape(len(X), -1)
    pred = model.predict(flat)
    return pred


if __name__ == "__main__":
    rng = np.random.default_rng(0)
    X = rng.normal(size=(30, 48, 25)).astype(np.float32)
    X[:, -1, 3] = np.arange(30)                          # pretend feature 3 is the AQI
    p = persistence(X, aqi_column=3)
    assert p.shape == (30, 24) and (p[:, 0] == np.arange(30)).all() and (p[:, 23] == np.arange(30)).all(), \
        "persistence: every column should equal the last hour's AQI"
    c = climatology(np.full((10, 24), 61.5), n=30)
    assert c.shape == (30, 24) and np.allclose(c, 61.5), "climatology: should be the training mean everywhere"
    y = X[:, -1, 3:4] * 2 + np.zeros((30, 24))            # a target a linear model can learn exactly
    model = fit_linear(X, y, alpha=1e-3)
    assert predict_linear(model, X).shape == (30, 24), "predict_linear should return (n, 24)"
    assert np.abs(predict_linear(model, X) - y).max() < 1, "the linear model should fit this easy target"
    print("baselines.py: all checks passed")

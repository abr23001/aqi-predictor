"""Training: scaling, the PyTorch training loop, early stopping.             YOU write the # TODO lines.

Check your work:   python src/models/train.py      -> prints "train.py: all checks passed"
"""
import copy

import numpy as np
import torch
from torch import nn
from torch.utils.data import DataLoader, TensorDataset


def fit_scaler(X_train):
    """Mean and standard deviation of each feature, from the TRAINING windows only -> two arrays (25,).

    Fitting on train only matters: using validation/test data here would leak the future into training.
    X_train is (n, 48, 25); a feature's values are spread over the first two axes (windows and hours).
    """
    # TODO (2 lines). Hint: X_train.mean(axis=(0, 1)) averages over windows AND hours, leaving one per feature.
    #   Return mean, std. Guard against a constant feature: std where std > 0, else 1 (np.where).
    mean = X_train.mean(axis=(0, 1))
    std = X_train.std(axis=(0, 1))
    return mean, np.where(std > 0, std, 1)


def scale(X, mean, std):
    """Standardise: every feature gets mean 0 and std 1 (on the training data)."""
    # TODO (1 line). numpy broadcasting applies the (25,) mean and std to every window and hour.
    return (X - mean) / std


def train_model(model, X_train, y_train, X_val, y_val, epochs=100, patience=10, lr=1e-3, batch=128,
                seed=0, verbose=True):
    """Train with Adam on MSE loss; stop when validation loss hasn't improved for `patience` epochs.

    Returns the model with its BEST weights (lowest validation loss) and the list of validation losses.
    All arrays must already be scaled.
    """
    torch.manual_seed(seed)
    loader = DataLoader(TensorDataset(torch.tensor(X_train), torch.tensor(y_train)),
                        batch_size=batch, shuffle=True)
    X_val, y_val = torch.tensor(X_val), torch.tensor(y_val)
    optimizer = torch.optim.Adam(model.parameters(), lr=lr)
    loss_fn = nn.MSELoss()
    best_loss, best_state, bad_epochs, history = float("inf"), None, 0, []

    for epoch in range(epochs):
        model.train()                       # training mode (turns dropout on)
        for xb, yb in loader:               # one mini-batch of `batch` windows at a time
            # TODO (6 lines), the core of every PyTorch training loop:
            #   1. optimizer.zero_grad()                  clear the gradients from the previous batch
            #   2. pred = model(xb)                       forward pass -> (batch, 24)
            #   3. loss = loss_fn(pred, yb)               how wrong were we?
            #   4. loss.backward()                        backpropagation: gradient of loss w.r.t. every weight
            #   5. nn.utils.clip_grad_norm_(model.parameters(), 1.0)   stops exploding gradients (RNNs!)
            #   6. optimizer.step()                       move every weight a little downhill
            optimizer.zero_grad()
            pred = model(xb)
            loss = loss_fn(pred, yb)
            loss.backward()
            nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            optimizer.step()
        model.eval()                        # evaluation mode (dropout off)
        with torch.no_grad():               # no gradients needed to just measure
            # TODO (1 line): val_loss = the loss on (X_val, y_val) as a plain number (.item())
            pred = model(X_val)
            val_loss = loss_fn(pred, y_val).item()
        history.append(val_loss)

        # TODO early stopping (about 6 lines):
        #   if val_loss < best_loss:  remember it -> best_loss = val_loss,
        #                             best_state = copy.deepcopy(model.state_dict()), bad_epochs = 0
        #   else:                     bad_epochs += 1, and if bad_epochs >= patience: break
        if val_loss < best_loss:
            best_state = copy.deepcopy(model.state_dict())
            best_loss = val_loss
            bad_epochs = 0
        else:
            bad_epochs += 1
            if bad_epochs >= patience:
                break

        if verbose:
            print(f"    epoch {epoch + 1:3d}  val loss {val_loss:.4f}{'  *' if bad_epochs == 0 else ''}")

    model.load_state_dict(best_state)       # go back to the best epoch, not the last one
    return model, history


def predict(model, X):
    """Model output for windows X (scaled), as a numpy array. (Written for you.)"""
    model.eval()
    with torch.no_grad():
        return model(torch.tensor(X)).numpy()


if __name__ == "__main__":
    rng = np.random.default_rng(0)
    X = rng.normal(5, 3, size=(200, 4, 3)).astype(np.float32)
    mean, std = fit_scaler(X)
    assert mean.shape == (3,) and std.shape == (3,), "fit_scaler should return one mean and std per feature"
    Xs = scale(X, mean, std)
    assert np.allclose(Xs.mean(axis=(0, 1)), 0, atol=1e-5) and np.allclose(Xs.std(axis=(0, 1)), 1, atol=1e-4), \
        "scaled training data should have mean 0 and std 1 per feature"

    y = (Xs[:, -1, :2] * 2).astype(np.float32)                    # an easy target to learn
    model = nn.Sequential(nn.Flatten(), nn.Linear(12, 2))
    model, history = train_model(model, Xs[:150], y[:150], Xs[150:], y[150:],
                                 epochs=60, patience=5, lr=1e-2, batch=32, verbose=False)
    assert history[-1] < history[0] / 10, "validation loss should drop a lot on this easy problem"
    assert min(history) == history[int(np.argmin(history))]
    print(f"  val loss {history[0]:.3f} -> {min(history):.4f} in {len(history)} epochs")
    print("train.py: all checks passed")

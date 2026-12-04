"""Designated LSTM forecaster for monthly delay rate and volume.

Implements a small univariate LSTM with chronological train/val/test splits,
train-only scaling, and early stopping. Torch is required at runtime.
"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error, mean_squared_error
from sklearn.preprocessing import StandardScaler

from scope.logging_config import setup_logging
from scope.models.common import project_paths, save_json, save_model_bundle

logger = setup_logging()

try:
    import torch
    from torch import nn
    from torch.utils.data import DataLoader, TensorDataset

    _HAS_TORCH = True
except ImportError:  # pragma: no cover
    torch = None  # type: ignore[assignment]
    nn = None  # type: ignore[assignment]
    _HAS_TORCH = False


LOOKBACK = 12
HIDDEN = 32
EPOCHS = 80
PATIENCE = 10
BATCH = 16
LR = 1e-3


class _LSTMNet(nn.Module if _HAS_TORCH else object):
    def __init__(self, hidden: int = HIDDEN) -> None:
        if not _HAS_TORCH:
            raise ImportError("PyTorch is required for LSTM forecasting")
        super().__init__()
        self.lstm = nn.LSTM(input_size=1, hidden_size=hidden, batch_first=True)
        self.head = nn.Linear(hidden, 1)

    def forward(self, x):  # type: ignore[no-untyped-def]
        out, _ = self.lstm(x)
        return self.head(out[:, -1, :])


def torch_available() -> bool:
    return _HAS_TORCH


def _sequences(values: np.ndarray, lookback: int) -> tuple[np.ndarray, np.ndarray]:
    xs, ys = [], []
    for i in range(lookback, len(values)):
        xs.append(values[i - lookback : i])
        ys.append(values[i])
    return np.asarray(xs, dtype=np.float32), np.asarray(ys, dtype=np.float32)


def _chronological_slices(n: int) -> tuple[slice, slice, slice]:
    n_test = max(8, int(n * 0.2))
    n_val = max(8, int((n - n_test) * 0.2))
    n_train = n - n_test - n_val
    return slice(0, n_train), slice(n_train, n_train + n_val), slice(n_train + n_val, n)


def train_lstm_series(
    ts: pd.DataFrame,
    value_col: str,
    series_name: str,
    *,
    lower: float = 0.0,
    upper: float | None = None,
    lookback: int = LOOKBACK,
) -> dict[str, Any]:
    """Train and evaluate an LSTM on one monthly series; compare to lag-1 naive."""
    if not _HAS_TORCH:
        return {
            "trained": False,
            "series": series_name,
            "reason": "PyTorch is not installed; pip install torch to enable the designated LSTM.",
        }

    ordered = ts.dropna(subset=[value_col]).sort_values("period_start").reset_index(drop=True)
    raw = ordered[value_col].astype(float).to_numpy()
    if len(raw) < lookback + 24:
        return {
            "trained": False,
            "series": series_name,
            "n_periods": int(len(raw)),
            "reason": f"Need at least {lookback + 24} periods for LSTM; found {len(raw)}.",
        }

    train_sl, val_sl, test_sl = _chronological_slices(len(raw))
    scaler = StandardScaler()
    train_vals = scaler.fit_transform(raw[train_sl].reshape(-1, 1)).ravel()
    # Transform full series with train-only scaler for sequence building.
    scaled = scaler.transform(raw.reshape(-1, 1)).ravel()

    def bound(arr: np.ndarray) -> np.ndarray:
        out = np.maximum(arr, lower)
        return np.clip(out, lower, upper) if upper is not None else out

    device = torch.device("cpu")
    model = _LSTMNet().to(device)
    opt = torch.optim.Adam(model.parameters(), lr=LR)
    loss_fn = nn.MSELoss()

    def make_loader(start: int, end: int, shuffle: bool) -> DataLoader | None:
        # Sequences whose target index is in [start, end)
        xs, ys = [], []
        for i in range(max(lookback, start), end):
            xs.append(scaled[i - lookback : i])
            ys.append(scaled[i])
        if len(xs) < 4:
            return None
        xt = torch.tensor(np.asarray(xs)[:, :, None], dtype=torch.float32)
        yt = torch.tensor(np.asarray(ys)[:, None], dtype=torch.float32)
        return DataLoader(TensorDataset(xt, yt), batch_size=BATCH, shuffle=shuffle)

    train_loader = make_loader(train_sl.start, train_sl.stop, shuffle=True)
    val_loader = make_loader(val_sl.start, val_sl.stop, shuffle=False)
    if train_loader is None or val_loader is None:
        return {
            "trained": False,
            "series": series_name,
            "reason": "Insufficient sequence windows after chronological split.",
        }

    best_state = None
    best_val = float("inf")
    stale = 0
    history: list[dict[str, float]] = []
    for epoch in range(EPOCHS):
        model.train()
        train_losses = []
        for xb, yb in train_loader:
            xb, yb = xb.to(device), yb.to(device)
            opt.zero_grad()
            pred = model(xb)
            loss = loss_fn(pred, yb)
            loss.backward()
            opt.step()
            train_losses.append(float(loss.item()))
        model.eval()
        val_losses = []
        with torch.no_grad():
            for xb, yb in val_loader:
                xb, yb = xb.to(device), yb.to(device)
                val_losses.append(float(loss_fn(model(xb), yb).item()))
        tr = float(np.mean(train_losses))
        va = float(np.mean(val_losses))
        history.append({"epoch": epoch + 1, "train_mse": tr, "val_mse": va})
        if va + 1e-8 < best_val:
            best_val = va
            best_state = {k: v.detach().cpu().clone() for k, v in model.state_dict().items()}
            stale = 0
        else:
            stale += 1
            if stale >= PATIENCE:
                break
    if best_state is not None:
        model.load_state_dict(best_state)

    def predict_range(start: int, end: int) -> np.ndarray:
        model.eval()
        preds = []
        with torch.no_grad():
            for i in range(max(lookback, start), end):
                window = torch.tensor(scaled[i - lookback : i][None, :, None], dtype=torch.float32)
                preds.append(float(model(window).cpu().numpy().ravel()[0]))
        if not preds:
            return np.array([])
        return scaler.inverse_transform(np.asarray(preds).reshape(-1, 1)).ravel()

    val_pred = bound(predict_range(val_sl.start, val_sl.stop))
    test_pred = bound(predict_range(test_sl.start, test_sl.stop))
    val_actual = raw[max(lookback, val_sl.start) : val_sl.stop]
    test_actual = raw[max(lookback, test_sl.start) : test_sl.stop]
    # Align lengths if lookback clipped the start.
    val_pred, val_actual = val_pred[: len(val_actual)], val_actual[: len(val_pred)]
    test_pred, test_actual = test_pred[: len(test_actual)], test_actual[: len(test_pred)]

    naive_test = raw[max(lookback, test_sl.start) - 1 : test_sl.stop - 1]
    naive_test = naive_test[: len(test_actual)]

    metrics = {
        "trained": True,
        "designated_model": "lstm",
        "series": series_name,
        "target": value_col,
        "lookback": lookback,
        "hidden": HIDDEN,
        "n_periods": int(len(raw)),
        "n_train": int(train_sl.stop - train_sl.start),
        "n_val": int(val_sl.stop - val_sl.start),
        "n_test": int(test_sl.stop - test_sl.start),
        "epochs_run": len(history),
        "best_val_mse_scaled": best_val,
        "val": {
            "mae": float(mean_absolute_error(val_actual, val_pred)) if len(val_actual) else None,
            "rmse": float(np.sqrt(mean_squared_error(val_actual, val_pred))) if len(val_actual) else None,
        },
        "test": {
            "mae": float(mean_absolute_error(test_actual, test_pred)) if len(test_actual) else None,
            "rmse": float(np.sqrt(mean_squared_error(test_actual, test_pred))) if len(test_actual) else None,
            "naive_lag1_mae": float(mean_absolute_error(test_actual, naive_test)) if len(test_actual) else None,
        },
        "beats_naive_on_test": bool(
            len(test_actual)
            and mean_absolute_error(test_actual, test_pred) < mean_absolute_error(test_actual, naive_test)
        ),
        "last_actual": test_actual.tolist(),
        "last_pred": test_pred.tolist(),
        "training_history_tail": history[-5:],
        "note": (
            "Designated LSTM experiment with chronological splits and train-only scaling. "
            "Compare MAE against classical selected forecast; do not claim superiority without a win."
        ),
    }
    bundle = {
        "pipeline": model.cpu(),
        "scaler": scaler,
        "lookback": lookback,
        "target": value_col,
        "series_name": series_name,
        "prediction_bounds": [lower, upper],
        "selected_model": "lstm",
        "metrics": metrics,
    }
    out = save_model_bundle(f"forecast_lstm_{series_name}", bundle)
    metrics["artifact_dir"] = str(out)
    save_json(project_paths()["metrics"] / f"forecast_lstm_{series_name}.json", metrics)
    logger.info("LSTM forecast saved for %s -> %s (test MAE=%s)", series_name, out, metrics["test"]["mae"])
    return metrics


def train_designated_lstms(
    delay: pd.DataFrame,
    volume: pd.DataFrame,
) -> dict[str, Any]:
    """Train designated LSTMs for late-rate and volume monthly series."""
    if not _HAS_TORCH:
        return {
            "trained": False,
            "designated_model": "lstm",
            "reason": "PyTorch is not installed; pip install torch to enable LSTM forecasting.",
            "late_rate_monthly": {"trained": False},
            "volume_monthly": {"trained": False},
        }
    late = train_lstm_series(delay, "late_rate", "late_rate_monthly", lower=0.0, upper=1.0)
    vol = train_lstm_series(
        volume, "total_line_item_quantity", "volume_quantity_monthly", lower=0.0, upper=None
    )
    return {
        "trained": bool(late.get("trained") or vol.get("trained")),
        "designated_model": "lstm",
        "torch_available": True,
        "late_rate_monthly": late,
        "volume_monthly": vol,
        "summary": {
            "late_rate_beats_naive": late.get("beats_naive_on_test"),
            "volume_beats_naive": vol.get("beats_naive_on_test"),
            "late_rate_test_mae": (late.get("test") or {}).get("mae"),
            "volume_test_mae": (vol.get("test") or {}).get("mae"),
        },
    }

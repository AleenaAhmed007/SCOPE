"""Phase 05 — Monthly late-rate and volume forecasting.

Kept classical models: naive_lag1, mean_baseline, recent_mean, random_forest.
Served forecaster: LSTM when it beats naive (see lstm_model.py).
"""

from __future__ import annotations

import re
from typing import Any

import numpy as np
import pandas as pd
from sklearn.dummy import DummyRegressor
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error

from scope.data.table_io import read_table
from scope.features.observation import observation_cutoff
from scope.features.volume_features import build_volume_timeseries
from scope.logging_config import setup_logging
from scope.models.common import load_shipments, model_config, project_paths, save_json, save_model_bundle
from scope.models.forecasting.lstm_model import train_designated_lstms

logger = setup_logging()

SIMPLE_FORECAST_MODELS = ("naive_lag1", "recent_mean", "mean_baseline")
KEPT_CLASSICAL = ("naive_lag1", "recent_mean", "mean_baseline", "random_forest")


class LagOneRegressor:
    """Persistence baseline that predicts the last observed period."""

    def fit(self, X: pd.DataFrame, y: pd.Series, sample_weight=None) -> "LagOneRegressor":
        return self

    def predict(self, X: pd.DataFrame) -> np.ndarray:
        return X["lag_1"].to_numpy(dtype=float)


class RecentMeanRegressor:
    """Trailing 4-period mean known at the forecast origin."""

    def fit(self, X: pd.DataFrame, y: pd.Series, sample_weight=None) -> "RecentMeanRegressor":
        return self

    def predict(self, X: pd.DataFrame) -> np.ndarray:
        return X["rolling_mean_4"].to_numpy(dtype=float)


def _make_lag_frame(series: pd.Series, lags: list[int] | None = None) -> pd.DataFrame:
    if lags is None:
        lags = [1, 2, 3, 4]
    df = pd.DataFrame({"y": series.astype(float)})
    for lag in lags:
        df[f"lag_{lag}"] = df["y"].shift(lag)
    df["rolling_mean_4"] = df["y"].shift(1).rolling(4).mean()
    return df.dropna()


def _forecast_splits(ts: pd.DataFrame, value_col: str) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    ordered = ts.dropna(subset=[value_col]).sort_values("period_start").reset_index(drop=True)
    frame = _make_lag_frame(ordered[value_col])
    if value_col == "late_rate" and "shipment_count" in ordered:
        frame["sample_weight"] = ordered.loc[frame.index, "shipment_count"].astype(float).to_numpy()
    n_test = max(8, int(len(frame) * 0.2))
    development = frame.iloc[:-n_test]
    test = frame.iloc[-n_test:]
    n_val = max(8, int(len(development) * 0.2))
    train = development.iloc[:-n_val]
    val = development.iloc[-n_val:]
    return train, val, test


def _candidates() -> dict[str, Any]:
    return {
        "naive_lag1": LagOneRegressor(),
        "recent_mean": RecentMeanRegressor(),
        "mean_baseline": DummyRegressor(strategy="mean"),
        "random_forest": RandomForestRegressor(
            n_estimators=300, min_samples_leaf=5, max_features=0.8, random_state=42, n_jobs=2
        ),
    }


def _prefer_simple_margin() -> float:
    cfg = model_config("forecasting") or {}
    return float(cfg.get("prefer_simple_margin", 0.05))


def select_forecast_model(
    validation_mae: dict[str, float],
    prefer_simple_margin: float | None = None,
) -> tuple[str, str]:
    """Return ``(selected_name, best_unpenalised_name)`` from rolling-origin MAE."""
    if not validation_mae:
        raise ValueError("validation_mae is empty")
    margin = _prefer_simple_margin() if prefer_simple_margin is None else float(prefer_simple_margin)
    best_name = min(validation_mae, key=validation_mae.get)
    best_mae = validation_mae[best_name]
    eligible_simple = [
        name
        for name in SIMPLE_FORECAST_MODELS
        if name in validation_mae and validation_mae[name] <= best_mae * (1.0 + margin)
    ]
    if eligible_simple:
        return min(eligible_simple, key=lambda name: validation_mae[name]), best_name
    return best_name, best_name


def _rolling_origin_errors(
    development: pd.DataFrame,
    feats: list[str],
    bound,
    *,
    lookback: int = 24,
    step: int = 2,
    weighted: bool = False,
) -> tuple[dict[str, float], dict[str, str], int]:
    if len(development) < lookback + 2:
        lookback = max(8, len(development) // 3)
    first_origin = min(max(lookback, len(development) - lookback), len(development) - 1)
    origins = list(range(first_origin, len(development), step))
    errors: dict[str, list[float]] = {name: [] for name in _candidates()}
    weights: list[float] = []
    failed: dict[str, str] = {}
    for start in origins:
        fit_part = development.iloc[:start]
        block = development.iloc[start : start + 1]
        if not len(block):
            continue
        fit_w = fit_part["sample_weight"] if weighted else None
        weights.append(float(block["sample_weight"].iloc[0]) if weighted else 1.0)
        for candidate_name, candidate in _candidates().items():
            if candidate_name in failed:
                continue
            try:
                candidate.fit(fit_part[feats], fit_part["y"], sample_weight=fit_w)
                block_pred = bound(candidate.predict(block[feats]))
            except Exception as exc:  # noqa: BLE001
                failed[candidate_name] = str(exc)
                continue
            errors[candidate_name].append(abs(float(block["y"].iloc[0]) - float(block_pred[0])))
    w = np.asarray(weights, dtype=float)
    validation_mae = {
        k: float(np.average(v, weights=w))
        for k, v in errors.items()
        if k not in failed and len(v) == len(w) and len(v)
    }
    return validation_mae, failed, len(origins)


def _train_one(ts: pd.DataFrame, value_col: str, name: str) -> dict[str, Any]:
    train, val, test = _forecast_splits(ts, value_col)
    development = pd.concat([train, val])
    frame = pd.concat([train, val, test])
    feats = [c for c in frame.columns if c not in {"y", "sample_weight"}]
    weighted = "sample_weight" in frame
    test_weight = test["sample_weight"] if weighted else None
    lower, upper = (0.0, 1.0) if "rate" in name else (0.0, None)

    def bound(values: np.ndarray) -> np.ndarray:
        return np.clip(values, lower, upper) if upper is not None else np.maximum(values, lower)

    lookback, step = 24, 2
    validation_mae, failed, n_origins = _rolling_origin_errors(
        development, feats, bound, lookback=lookback, step=step, weighted=weighted
    )
    margin = _prefer_simple_margin()
    selected_name, best_name = select_forecast_model(validation_mae, prefer_simple_margin=margin)
    model = _candidates()[selected_name]
    development_weight = development["sample_weight"] if weighted else None
    model.fit(development[feats], development["y"], sample_weight=development_weight)
    pred = bound(model.predict(test[feats]))
    naive_pred = test["lag_1"].to_numpy()
    development_mean = float(
        np.average(development["y"], weights=development_weight)
        if weighted
        else development["y"].mean()
    )
    mean_pred = np.full(len(test), development_mean)
    model_mae = float(mean_absolute_error(test["y"], pred, sample_weight=test_weight))
    naive_mae = float(mean_absolute_error(test["y"], naive_pred, sample_weight=test_weight))
    mean_mae = float(mean_absolute_error(test["y"], mean_pred, sample_weight=test_weight))
    metrics = {
        "mae": model_mae,
        "rmse": float(np.sqrt(mean_squared_error(test["y"], pred, sample_weight=test_weight))),
        "selected_model": selected_name,
        "failed_candidates": failed,
        "validation_mae": validation_mae,
        "selection_method": (
            f"one-step rolling-origin on last ~{lookback} development months "
            f"({n_origins} origins, step {step}); simple models preferred within {margin:.0%}"
        ),
        "prefer_simple_margin": margin,
        "best_unpenalised_model": best_name,
        "validation_selected_mae": validation_mae[selected_name],
        "naive_lag1_test_mae": naive_mae,
        "mean_baseline_test_mae": mean_mae,
        "beats_naive_baseline_on_test": model_mae < naive_mae,
        "beats_mean_baseline_on_test": model_mae < mean_mae,
        "test_result_note": "Selected with development rolling-origin only; test is a holdout diagnostic.",
        "is_baseline": selected_name in {"mean_baseline", "naive_lag1", "recent_mean"},
        "metric_weighting": "shipment_count_weighted" if weighted else "unweighted",
        "n_train": len(development),
        "n_validation": len(val),
        "n_test": len(test),
        "last_actual": test["y"].tolist(),
        "last_pred": pred.tolist(),
    }
    bundle = {
        "pipeline": model,
        "features": feats,
        "target": value_col,
        "series_name": name,
        "prediction_bounds": [lower, upper],
        "selected_model": selected_name,
        "training_mean": development_mean,
        "metrics": metrics,
    }
    out = save_model_bundle(f"forecast_{name}", bundle)
    metrics["artifact_dir"] = str(out)
    return metrics


def _suitability(ts: pd.DataFrame, value_col: str, name: str) -> dict[str, Any]:
    s = ts.dropna(subset=[value_col]).sort_values("period_start")
    n = len(s)
    gaps = int(s["period_start"].diff().dt.days.gt(45).sum()) if n else 0
    return {
        "series": name,
        "n_periods": n,
        "min_period": str(s["period_start"].min()) if n else None,
        "max_period": str(s["period_start"].max()) if n else None,
        "approx_gap_flags": gaps,
        "mean": float(s[value_col].mean()) if n else None,
        "std": float(s[value_col].std()) if n else None,
    }


def _baseline_naive(ts: pd.DataFrame, value_col: str) -> dict[str, Any]:
    _, _, test = _forecast_splits(ts, value_col)
    if len(test) < 1:
        return {"status": "insufficient_data"}
    weight = test["sample_weight"] if "sample_weight" in test else None
    return {
        "model": "naive_lag1",
        "mae": float(mean_absolute_error(test["y"], test["lag_1"], sample_weight=weight)),
        "rmse": float(np.sqrt(mean_squared_error(test["y"], test["lag_1"], sample_weight=weight))),
        "n_test": len(test),
        "metric_weighting": "shipment_count_weighted" if weight is not None else "unweighted",
    }


def _slug(value: Any) -> str:
    return re.sub(r"[^a-z0-9]+", "_", str(value).lower()).strip("_") or "unknown"


def _train_by_product_group(min_periods: int = 48, max_zero_share: float = 0.5) -> dict[str, Any]:
    shipments = load_shipments()
    cutoff = observation_cutoff(shipments)
    out: dict[str, Any] = {}
    for group, part in shipments.groupby("Product_Group", dropna=True):
        ts = build_volume_timeseries(part, freq="ME", observation_cutoff=cutoff)
        n = len(ts)
        zero_share = float((ts["total_line_item_quantity"] == 0).mean()) if n else 1.0
        if n < min_periods or zero_share > max_zero_share:
            out[str(group)] = {
                "status": "skipped_insufficient_history",
                "n_periods": n,
                "zero_month_share": zero_share,
            }
            continue
        try:
            out[str(group)] = {
                "status": "ok",
                **_train_one(ts, "total_line_item_quantity", f"volume_{_slug(group)}_monthly"),
            }
        except Exception as exc:  # noqa: BLE001
            out[str(group)] = {"status": "failed", "error": str(exc)}
    return out


def train_forecasts() -> dict[str, Any]:
    paths = project_paths()
    delay = read_table(paths["processed"] / "delay_timeseries_monthly.csv")
    volume = read_table(paths["processed"] / "volume_timeseries_monthly.csv")

    suitability = {
        "late_rate_monthly": _suitability(delay, "late_rate", "late_rate_monthly"),
        "volume_monthly": _suitability(volume, "total_line_item_quantity", "volume_quantity_monthly"),
    }
    classical_late = _train_one(delay, "late_rate", "late_rate_monthly")
    classical_volume = _train_one(volume, "total_line_item_quantity", "volume_quantity_monthly")
    lstm = train_designated_lstms(delay, volume)

    served_late = (
        "lstm"
        if (lstm.get("late_rate_monthly") or {}).get("beats_naive_on_test")
        else classical_late.get("selected_model")
    )
    served_volume = (
        "lstm"
        if (lstm.get("volume_monthly") or {}).get("beats_naive_on_test")
        else classical_volume.get("selected_model")
    )
    results = {
        "note": (
            "Volume is a shipment/order quantity proxy. "
            "Served forecaster is LSTM when it beats naive; classical keep-set is for comparison."
        ),
        "kept_models": ["lstm", *KEPT_CLASSICAL],
        "served_forecast": {"late_rate": served_late, "volume": served_volume},
        "suitability": suitability,
        "baselines": {
            "late_rate_naive": _baseline_naive(delay, "late_rate"),
            "volume_naive": _baseline_naive(volume, "total_line_item_quantity"),
        },
        "frequency": "monthly",
        "late_rate_monthly": {**classical_late, "served_model": served_late},
        "volume_monthly": {**classical_volume, "served_model": served_volume},
        "volume_by_product_group": _train_by_product_group(),
        "lstm": lstm,
    }
    save_json(paths["metrics"] / "forecasting.json", results)
    save_json(paths["metrics"] / "forecast_suitability.json", suitability)
    logger.info("Forecast trained; served late=%s volume=%s", served_late, served_volume)
    return results


if __name__ == "__main__":
    from scope.models.forecasting.train_forecast import train_forecasts as _train

    print(_train())

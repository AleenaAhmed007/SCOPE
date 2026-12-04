"""Forecast keep-set and selection helpers."""

from __future__ import annotations

import numpy as np
import pandas as pd

from scope.models.forecasting.train_forecast import (
    KEPT_CLASSICAL,
    RecentMeanRegressor,
    _candidates,
    _make_lag_frame,
    select_forecast_model,
)


def test_lag_frame_has_recent_mean_inputs() -> None:
    frame = _make_lag_frame(pd.Series(np.arange(12, dtype=float)))
    assert {"lag_1", "lag_4", "rolling_mean_4"}.issubset(frame.columns)
    assert "lag_12" not in frame.columns


def test_kept_classical_candidates_only() -> None:
    assert set(_candidates()) == set(KEPT_CLASSICAL)


def test_recent_mean_uses_known_feature() -> None:
    X = pd.DataFrame({"rolling_mean_4": [0.3, 0.4], "lag_1": [0.5, 0.6]})
    assert np.allclose(RecentMeanRegressor().fit(X, X["lag_1"]).predict(X), [0.3, 0.4])


def test_select_prefers_simple_within_margin() -> None:
    mae = {
        "random_forest": 0.078,
        "recent_mean": 0.080,
        "naive_lag1": 0.090,
        "mean_baseline": 0.088,
    }
    selected, best = select_forecast_model(mae, prefer_simple_margin=0.05)
    assert best == "random_forest"
    assert selected == "recent_mean"


def test_select_keeps_rf_when_clearly_better() -> None:
    mae = {
        "random_forest": 0.70,
        "recent_mean": 0.90,
        "naive_lag1": 1.0,
        "mean_baseline": 0.95,
    }
    selected, best = select_forecast_model(mae, prefer_simple_margin=0.05)
    assert selected == best == "random_forest"

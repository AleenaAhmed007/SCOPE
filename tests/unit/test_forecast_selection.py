"""Forecast model selection prefers walk-forward-aligned simple baselines."""

from __future__ import annotations

import numpy as np
import pandas as pd

from scope.models.forecasting.train_forecast import (
    RecentMeanRegressor,
    SeasonalNaiveRegressor,
    _make_lag_frame,
    select_forecast_model,
)


def test_lag_frame_includes_seasonal_lag() -> None:
    series = pd.Series(np.arange(20, dtype=float))
    frame = _make_lag_frame(series)
    assert "lag_12" in frame.columns
    assert "rolling_mean_4" in frame.columns
    assert len(frame) == 20 - 12


def test_seasonal_and_recent_baselines_use_known_features() -> None:
    X = pd.DataFrame({"lag_12": [0.1, 0.2], "rolling_mean_4": [0.3, 0.4], "lag_1": [0.5, 0.6]})
    assert np.allclose(SeasonalNaiveRegressor().fit(X, X["lag_1"]).predict(X), [0.1, 0.2])
    assert np.allclose(RecentMeanRegressor().fit(X, X["lag_1"]).predict(X), [0.3, 0.4])


def test_select_prefers_simple_within_margin() -> None:
    mae = {
        "extra_trees": 0.078,
        "persistence_linear": 0.080,
        "naive_lag1": 0.090,
        "mean_baseline": 0.088,
    }
    selected, best = select_forecast_model(mae, prefer_simple_margin=0.05)
    assert best == "extra_trees"
    assert selected == "persistence_linear"


def test_select_keeps_complex_when_clearly_better() -> None:
    mae = {
        "random_forest": 0.70,
        "persistence_linear": 0.90,
        "extra_trees": 0.75,
        "naive_lag1": 1.0,
    }
    selected, best = select_forecast_model(mae, prefer_simple_margin=0.05)
    assert best == "random_forest"
    assert selected == "random_forest"


def test_select_picks_best_simple_when_several_eligible() -> None:
    mae = {
        "extra_trees": 0.100,
        "persistence_linear": 0.104,
        "recent_mean": 0.102,
        "naive_lag1": 0.110,
    }
    selected, _ = select_forecast_model(mae, prefer_simple_margin=0.05)
    assert selected == "recent_mean"

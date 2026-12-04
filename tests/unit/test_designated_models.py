"""Keep-list config matches organised training code."""

from __future__ import annotations

from pathlib import Path

import yaml

from scope.models.classification import train_late
from scope.models.forecasting import lstm_model
from scope.models.forecasting.train_forecast import KEPT_CLASSICAL, _candidates
from scope.models.regression import train_duration


def test_keep_config() -> None:
    path = Path(__file__).resolve().parents[2] / "configs" / "designated_models.yaml"
    cfg = yaml.safe_load(path.read_text(encoding="utf-8"))
    assert cfg["delay_and_volume_forecasting"]["served"] == "lstm"
    assert "lstm" in cfg["delay_and_volume_forecasting"]["keep"]
    assert "schedule_formula" in cfg["lead_time_prediction"]["keep"]
    assert "random_forest" in cfg["late_delivery_risk"]["keep"]


def test_late_grid_is_rf_xgb_logreg_only() -> None:
    assert {family for family, _, _ in train_late._candidate_grid()} == {
        "xgboost",
        "random_forest",
        "logistic_regression",
    }


def test_duration_has_no_xgb_or_rf_candidates() -> None:
    src = Path(train_duration.__file__).read_text(encoding="utf-8")
    assert "XGBRegressor" not in src
    assert "RandomForestRegressor" not in src
    assert "schedule_formula" in src
    assert "GradientBoostingRegressor" in src


def test_forecast_classical_keep_set() -> None:
    assert set(_candidates()) == set(KEPT_CLASSICAL)
    assert "extra_trees" not in _candidates()
    assert "arima" not in _candidates()
    assert callable(lstm_model.train_designated_lstms)

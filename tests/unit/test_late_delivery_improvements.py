"""Unit tests for late-delivery feature and threshold upgrades on Testing."""

from __future__ import annotations

import numpy as np
import pandas as pd

from scope.models.classification.train_late import (
    CAT,
    LATE_EXTRA_NUM,
    NUM,
    _recency_weights,
)
from scope.models.common import precision_constrained_threshold


def test_late_feature_lists_include_new_signals() -> None:
    assert "Manufacturing_Site" in CAT
    assert "Brand" in CAT
    assert "vendor_hist_shipment_count" in NUM
    assert "planned_lead_days" in LATE_EXTRA_NUM
    assert "planned_lead_days" not in NUM


def test_recency_weights_favor_newer_rows() -> None:
    dates = pd.Series(["2014-01-01", "2015-01-01", "2015-06-01"])
    weights = _recency_weights(dates, half_life_days=365.0)
    assert weights[-1] == 1.0
    assert weights[0] < weights[1] < weights[2]


def test_precision_constrained_threshold_prefers_eligible_f1() -> None:
    y = np.array([0, 0, 0, 0, 1, 1, 1, 1])
    # High scores for positives; a mid band that can hit precision >= 0.5
    proba = np.array([0.1, 0.2, 0.3, 0.45, 0.55, 0.7, 0.85, 0.95])
    threshold, info = precision_constrained_threshold(y, proba, min_precision=0.5)
    assert 0.0 < threshold < 1.0
    assert info["constraint_met"] is True
    assert info["precision_at_threshold"] >= 0.5 - 1e-9

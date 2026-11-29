"""Schedule-anchored duration estimator contract."""

import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.dummy import DummyRegressor

from scope.models.regression.schedule_anchored import ScheduleAnchoredRegressor


def _data():
    X = pd.DataFrame({"planned_lead_days": [100.0, 50.0, 80.0, np.nan], "x": [1, 2, 3, 4]})
    y = pd.Series([102.0, 50.0, 80.0, 90.0])  # delays 2, 0, 0; last row has no anchor
    return X, y


def test_median_residual_reduces_to_schedule_formula():
    X, y = _data()
    model = ScheduleAnchoredRegressor(DummyRegressor(strategy="median")).fit(X, y)
    pred = model.predict(X)
    # Median known delay is 0, so known rows get exactly their planned lead.
    assert np.allclose(pred[:3], [100.0, 50.0, 80.0])


def test_missing_anchor_falls_back_to_training_median():
    X, y = _data()
    model = ScheduleAnchoredRegressor(DummyRegressor(strategy="median")).fit(X, y)
    assert model.predict(X)[3] == float(y.median())


def test_is_cloneable_for_backtests():
    X, y = _data()
    fitted = clone(ScheduleAnchoredRegressor(DummyRegressor())).fit(X, y)
    assert len(fitted.predict(X)) == len(X)

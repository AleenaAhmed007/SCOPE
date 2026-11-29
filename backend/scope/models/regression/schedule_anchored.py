"""Schedule-anchored duration estimator.

PO-to-client duration decomposes exactly as::

    delivery_duration_days = planned_lead_days + delay_days

where ``planned_lead_days`` (scheduled delivery - PO sent) is known at the
prediction moment. This estimator predicts the planned lead plus a learned
residual (the expected delay), so a model only has to learn the uncertain part.
With a median residual model it reduces to the plain schedule formula.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, RegressorMixin, clone

ANCHOR_COL = "planned_lead_days"


class ScheduleAnchoredRegressor(BaseEstimator, RegressorMixin):
    def __init__(self, residual_model, anchor_col: str = ANCHOR_COL):
        self.residual_model = residual_model
        self.anchor_col = anchor_col

    def fit(self, X: pd.DataFrame, y) -> "ScheduleAnchoredRegressor":
        y = pd.Series(np.asarray(y, dtype=float), index=X.index)
        anchor = X[self.anchor_col].astype(float)
        known = anchor.notna()
        self.residual_model_ = clone(self.residual_model).fit(X[known], y[known] - anchor[known])
        # Rows without a usable PO/scheduled date fall back to the training median.
        self.fallback_ = float(y.median())
        return self

    def predict(self, X: pd.DataFrame) -> np.ndarray:
        anchor = X[self.anchor_col].astype(float).to_numpy()
        pred = anchor + self.residual_model_.predict(X)
        pred = np.where(np.isnan(anchor), self.fallback_, pred)
        return np.maximum(pred, 0.0)

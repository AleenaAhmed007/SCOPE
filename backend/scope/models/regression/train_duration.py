"""Phase 04 — PO-to-client delivery duration regression.

Served model: lowest validation MAE (schedule_formula in practice).
Kept comparator: gradient_boosting + median baseline.
"""

from __future__ import annotations

from typing import Any

import numpy as np
from sklearn.dummy import DummyRegressor
from sklearn.ensemble import GradientBoostingRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, median_absolute_error, r2_score
from sklearn.pipeline import Pipeline

from scope.db.experiments import log_experiment
from scope.logging_config import setup_logging
from scope.models.classification.train_late import CAT, NUM
from scope.models.common import (
    build_preprocessor,
    load_shipments,
    project_paths,
    save_json,
    save_model_bundle,
)
from scope.models.regression.schedule_anchored import ANCHOR_COL, ScheduleAnchoredRegressor

logger = setup_logging()


def _reg_metrics(y_true, y_pred) -> dict[str, Any]:
    return {
        "mae": float(mean_absolute_error(y_true, y_pred)),
        "rmse": float(np.sqrt(mean_squared_error(y_true, y_pred))),
        "r2": float(r2_score(y_true, y_pred)),
        "median_ae": float(median_absolute_error(y_true, y_pred)),
        "mean_actual": float(np.mean(y_true)),
        "mean_pred": float(np.mean(y_pred)),
    }


def train_delivery_duration() -> dict[str, Any]:
    df = load_shipments()
    work = df[df["delivery_duration_days"].notna() & df["split"].isin(["train", "val", "test"])].copy()
    hi = work.loc[work["split"] == "train", "delivery_duration_days"].quantile(0.99)
    work = work[work["delivery_duration_days"] <= hi]

    features = [c for c in CAT + NUM + [ANCHOR_COL] if c in work.columns]
    cat = [c for c in CAT if c in features]
    num = [c for c in NUM + [ANCHOR_COL] if c in features]
    train = work[work["split"] == "train"]
    val = work[work["split"] == "val"]
    test = work[work["split"] == "test"]

    # schedule_formula / GB are schedule-anchored (planned lead + residual).
    models = {
        "dummy_median": DummyRegressor(strategy="median"),
        "schedule_formula": DummyRegressor(strategy="median"),
        "gradient_boosting": GradientBoostingRegressor(
            loss="absolute_error",
            n_estimators=300,
            max_depth=3,
            learning_rate=0.05,
            subsample=0.8,
            random_state=42,
        ),
    }

    results: dict[str, Any] = {
        "target": "delivery_duration_days",
        "definition": "Delivered_To_Client_Date - PO_Sent_To_Vendor_Date (plausible only)",
        "note": "PO-to-client delivery duration — not generic supplier procurement lead time",
        "prediction_moment": "Scheduled delivery date known, delivery outcome unknown",
        "decomposition": "delivery_duration_days = planned_lead_days + delay_days",
        "planned_lead_coverage": float(work[ANCHOR_COL].notna().mean()) if ANCHOR_COL in work else 0.0,
        "features": features,
        "n_train": len(train),
        "n_val": len(val),
        "n_test": len(test),
        "kept_models": ["schedule_formula", "gradient_boosting", "dummy_median"],
        "serve_policy": "lowest_validation_mae",
        "target_diagnostics": {
            "zero_day_rows_before_cap": int((df["delivery_duration_days"] == 0).sum()),
            "median_by_split": {
                split_name: float(part["delivery_duration_days"].median()) if len(part) else None
                for split_name, part in (("train", train), ("val", val), ("test", test))
            },
            "extreme_value_cap_from_train_p99": float(hi),
            "exactly_on_schedule_share": (
                float((work["delay_days"] == 0).mean()) if "delay_days" in work else None
            ),
        },
        "models": {},
    }

    fitted: dict[str, Any] = {}
    best_by_mae_name, best_mae = None, float("inf")
    for name, reg in models.items():
        pipe: Any = Pipeline([("pre", build_preprocessor(num, cat)), ("model", reg)])
        if name != "dummy_median":
            pipe = ScheduleAnchoredRegressor(pipe)
        pipe.fit(train[features], train["delivery_duration_days"])
        split_metrics = {}
        for split_name, part in [("val", val), ("test", test)]:
            if len(part) == 0:
                continue
            pred = pipe.predict(part[features])
            split_metrics[split_name] = _reg_metrics(part["delivery_duration_days"], pred)
        results["models"][name] = split_metrics
        fitted[name] = pipe
        mae = split_metrics.get("val", {}).get("mae", float("inf"))
        if mae < best_mae:
            best_mae, best_by_mae_name = mae, name

    served_name = best_by_mae_name
    served_pipe = fitted[served_name]
    served_mae = results["models"][served_name].get("val", {}).get("mae", float("inf"))
    baseline_val_mae = results["models"]["dummy_median"].get("val", {}).get("mae")
    formula_val_mae = results["models"]["schedule_formula"].get("val", {}).get("mae")
    results["selected_model_beats_median_baseline_on_validation"] = bool(
        baseline_val_mae is not None and served_mae < baseline_val_mae - 1e-9
    )
    results["selected_model_beats_schedule_formula_on_validation"] = bool(
        formula_val_mae is not None and served_mae < formula_val_mae - 1e-9
    )
    results["best_by_mae_model"] = best_by_mae_name
    results["serve_note"] = "Served model is the MAE winner (usually schedule_formula)."

    prediction_basis = {
        "dummy_median": "historical_median_baseline",
        "schedule_formula": "schedule_formula",
    }.get(served_name, "schedule_anchored_ml")
    results["prediction_basis"] = prediction_basis
    bundle = {
        "pipeline": served_pipe,
        "model_name": served_name,
        "best_by_mae_model": best_by_mae_name,
        "prediction_basis": prediction_basis,
        "features": features,
        "categorical": cat,
        "numeric": num,
        "target": "delivery_duration_days",
        "metrics": results,
    }
    out = save_model_bundle("delivery_duration_regressor", bundle)
    results["artifact_dir"] = str(out)
    results["best_model"] = served_name
    save_json(project_paths()["metrics"] / "delivery_duration_regression.json", results)
    try:
        results["db_ids"] = log_experiment(
            phase="04",
            task="delivery_duration_regression",
            model_name=str(served_name),
            metrics=results,
            artifact_path=str(out),
            features=features,
        )
    except Exception as exc:
        logger.warning("Could not persist experiment metadata: %s", exc)
    logger.info("Duration model saved %s served=%s mae=%.3f", out, served_name, served_mae)
    return results


if __name__ == "__main__":
    print(train_delivery_duration())

"""Phase 03 — Late delivery classification.

Per the proposal: XGBoost compared against a Logistic Regression baseline.
Random Forest and (when installed) LightGBM are additional tree comparisons.
Model selection uses validation PR-AUC; the decision threshold maximises F1
among thresholds that clear a minimum precision floor.
"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import TimeSeriesSplit, cross_validate
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.pipeline import Pipeline
from xgboost import XGBClassifier

from scope.logging_config import setup_logging
from scope.db.experiments import log_experiment
from scope.models.common import (
    CalibratedClassifier,
    build_preprocessor,
    calibration_report,
    fit_platt,
    load_shipments,
    model_config,
    precision_constrained_threshold,
    project_paths,
    save_json,
    save_model_bundle,
)

logger = setup_logging()

try:
    from lightgbm import LGBMClassifier

    _HAS_LIGHTGBM = True
except ImportError:  # pragma: no cover - optional dependency
    LGBMClassifier = None  # type: ignore[misc, assignment]
    _HAS_LIGHTGBM = False

CAT = [
    "Country",
    "Managed_By",
    "Fulfill_Via",
    "Vendor_INCO_Term",
    "Shipment_Mode",
    "Product_Group",
    "Sub_Classification",
    "Vendor",
    "Manufacturing_Site",
    "Brand",
    "Dosage_Form",
    "First_Line_Designation",
]
NUM = [
    "Line_Item_Quantity",
    "Line_Item_Value",
    "Pack_Price",
    "Unit_Price",
    "Unit_Of_Measure_Per_Pack",
    "Weight_Kilograms_Numeric",
    "Freight_Cost_USD_Numeric",
    "Line_Item_Insurance_USD",
    "Scheduled_Month",
    "Scheduled_Quarter",
    "Scheduled_DOW",
    "Weight_NonNumeric_Flag",
    "Freight_NonNumeric_Flag",
    "vendor_hist_late_rate",
    "vendor_hist_median_delay",
    "vendor_hist_shipment_count",
]
# Known at prediction time; kept out of shared NUM so duration training can
# attach planned_lead_days once via ScheduleAnchoredRegressor.
LATE_EXTRA_NUM = ["planned_lead_days"]

MIN_PRECISION_DEFAULT = 0.35
RECENCY_HALF_LIFE_DAYS = 365.0


def _metrics(y_true, y_pred, y_prob) -> dict[str, Any]:
    return {
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "precision": float(precision_score(y_true, y_pred, zero_division=0)),
        "recall": float(recall_score(y_true, y_pred, zero_division=0)),
        "f1": float(f1_score(y_true, y_pred, zero_division=0)),
        "roc_auc": float(roc_auc_score(y_true, y_prob)) if len(np.unique(y_true)) > 1 else None,
        "pr_auc": float(average_precision_score(y_true, y_prob))
        if len(np.unique(y_true)) > 1
        else None,
        "confusion_matrix": confusion_matrix(y_true, y_pred).tolist(),
        "classification_report": classification_report(y_true, y_pred, output_dict=True, zero_division=0),
    }


def _recency_weights(dates: pd.Series, half_life_days: float = RECENCY_HALF_LIFE_DAYS) -> np.ndarray:
    """Exponential recency weights; most recent scheduled rows get weight 1."""
    parsed = pd.to_datetime(dates, errors="coerce")
    if parsed.isna().all():
        return np.ones(len(dates), dtype=float)
    latest = parsed.max()
    age_days = (latest - parsed).dt.days.to_numpy(dtype=float)
    age_days = np.where(np.isfinite(age_days), np.clip(age_days, 0, None), 0.0)
    return np.power(0.5, age_days / max(half_life_days, 1.0))


def _fit_pipeline(pipe: Pipeline, X: pd.DataFrame, y: pd.Series, sample_weight: np.ndarray) -> Pipeline:
    pipe.fit(X, y, model__sample_weight=sample_weight)
    return pipe


def _candidate_grid() -> list[tuple[str, Any, dict[str, Any]]]:
    """Light validation search grids: (family, base_estimator_factory_kwargs skipped — concrete clones)."""
    cfg = model_config("classification") or {}
    params = cfg.get("params") or {}

    pos_weight_placeholder = 1.0  # replaced after seeing train imbalance
    grid: list[tuple[str, Any, dict[str, Any]]] = []

    for max_depth, lr in ((4, 0.05), (5, 0.05), (6, 0.08)):
        grid.append(
            (
                "xgboost",
                XGBClassifier(
                    n_estimators=int(params.get("n_estimators", 200)),
                    max_depth=max_depth,
                    learning_rate=lr,
                    subsample=float(params.get("subsample", 0.8)),
                    colsample_bytree=float(params.get("colsample_bytree", 0.8)),
                    min_child_weight=2,
                    eval_metric="logloss",
                    scale_pos_weight=pos_weight_placeholder,
                    random_state=42,
                    n_jobs=2,
                ),
                {"max_depth": max_depth, "learning_rate": lr},
            )
        )

    for max_depth, leaf in ((10, 5), (12, 5), (14, 3)):
        grid.append(
            (
                "random_forest",
                RandomForestClassifier(
                    n_estimators=300,
                    max_depth=max_depth,
                    min_samples_leaf=leaf,
                    class_weight="balanced",
                    random_state=42,
                    n_jobs=2,
                ),
                {"max_depth": max_depth, "min_samples_leaf": leaf},
            )
        )

    grid.append(
        (
            "logistic_regression",
            LogisticRegression(
                C=1.0,
                class_weight="balanced",
                max_iter=2000,
                solver="lbfgs",
            ),
            {"C": 1.0},
        )
    )

    if _HAS_LIGHTGBM:
        for num_leaves, lr in ((31, 0.05), (63, 0.05), (31, 0.08)):
            grid.append(
                (
                    "lightgbm",
                    LGBMClassifier(
                        n_estimators=300,
                        num_leaves=num_leaves,
                        learning_rate=lr,
                        subsample=0.8,
                        colsample_bytree=0.8,
                        class_weight="balanced",
                        random_state=42,
                        n_jobs=2,
                        verbose=-1,
                    ),
                    {"num_leaves": num_leaves, "learning_rate": lr},
                )
            )
    return grid


def train_late_delivery() -> dict[str, Any]:
    df = load_shipments()
    work = df[df["is_late"].notna() & df["split"].isin(["train", "val", "test"])].copy()
    work["is_late"] = work["is_late"].astype(int)

    features = [c for c in CAT + NUM + LATE_EXTRA_NUM if c in work.columns]
    cat = [c for c in CAT if c in features]
    num = [c for c in NUM + LATE_EXTRA_NUM if c in features]

    train = work[work["split"] == "train"].sort_values("Scheduled_Delivery_Date_Parsed")
    val = work[work["split"] == "val"].sort_values("Scheduled_Delivery_Date_Parsed")
    test = work[work["split"] == "test"].sort_values("Scheduled_Delivery_Date_Parsed")

    pos = (train["is_late"] == 1).sum()
    neg = (train["is_late"] == 0).sum()
    spw = float(neg / max(pos, 1))
    sample_weight = _recency_weights(train["Scheduled_Delivery_Date_Parsed"])

    cfg = model_config("classification") or {}
    min_precision = float(cfg.get("min_precision", MIN_PRECISION_DEFAULT))
    selection_metric = str(cfg.get("selection_metric", "pr_auc"))

    results: dict[str, Any] = {
        "target": "is_late",
        "definition": "1 if Delivered > Scheduled else 0",
        "prediction_moment": "Before delivery outcome; uses scheduled date calendar + order/vendor attrs",
        "features": features,
        "n_train": len(train),
        "n_val": len(val),
        "n_test": len(test),
        "class_balance_train": train["is_late"].value_counts().to_dict(),
        "class_balance_by_split": {
            split_name: {
                "n": int(len(part)),
                "positive_rate": float(part["is_late"].mean()) if len(part) else None,
            }
            for split_name, part in (("train", train), ("val", val), ("test", test))
        },
        "models": {},
        "search": {"candidates": [], "selection_metric": selection_metric, "min_precision": min_precision},
        "training": {
            "recency_half_life_days": RECENCY_HALF_LIFE_DAYS,
            "sample_weight_mean": float(sample_weight.mean()),
            "sample_weight_min": float(sample_weight.min()),
            "lightgbm_available": _HAS_LIGHTGBM,
        },
        "proposal_comparison": "xgboost vs logistic_regression (baseline); random_forest/lightgbm extra",
    }

    train_prevalence = float(train["is_late"].mean())
    results["baselines"] = {
        "train_prevalence_probability": train_prevalence,
        "majority_class": int(train_prevalence >= 0.5),
        "vendor_history_only": {},
    }
    for split_name, part in (("val", val), ("test", test)):
        if not len(part):
            continue
        vendor_score = part["vendor_hist_late_rate"].fillna(train_prevalence).clip(0, 1).to_numpy()
        prior_score = np.full(len(part), train_prevalence)
        results["baselines"]["vendor_history_only"][split_name] = _metrics(
            part["is_late"], (vendor_score >= 0.5).astype(int), vendor_score
        )
        results["baselines"].setdefault("prevalence_probability", {})[split_name] = _metrics(
            part["is_late"], (prior_score >= 0.5).astype(int), prior_score
        )

    best_name = None
    best_score = -1.0
    best_pipe = None
    best_threshold = 0.5
    best_threshold_info: dict[str, Any] = {}
    best_hparams: dict[str, Any] = {}
    family_best: dict[str, dict[str, Any]] = {}

    for family, clf, hparams in _candidate_grid():
        estimator = clone(clf)
        if family == "xgboost":
            estimator.set_params(scale_pos_weight=spw)
        scale = family == "logistic_regression"
        pipe = Pipeline([("pre", build_preprocessor(num, cat, scale_numeric=scale)), ("model", estimator)])
        _fit_pipeline(pipe, train[features], train["is_late"], sample_weight)

        if not len(val):
            continue
        val_proba = pipe.predict_proba(val[features])[:, 1]
        threshold, thresh_info = precision_constrained_threshold(
            val["is_late"].to_numpy(), val_proba, min_precision=min_precision
        )
        val_pred = (val_proba >= threshold).astype(int)
        val_metrics = _metrics(val["is_late"], val_pred, val_proba)
        score = float(val_metrics.get(selection_metric) or val_metrics.get("pr_auc") or -1.0)

        entry = {
            "family": family,
            "hparams": hparams,
            "val_pr_auc": val_metrics.get("pr_auc"),
            "val_roc_auc": val_metrics.get("roc_auc"),
            "val_f1": val_metrics.get("f1"),
            "val_precision": val_metrics.get("precision"),
            "val_recall": val_metrics.get("recall"),
            "decision_threshold": threshold,
            "threshold_diagnostics": thresh_info,
            "selection_score": score,
        }
        results["search"]["candidates"].append(entry)

        prev = family_best.get(family)
        if prev is None or score > prev["selection_score"]:
            family_best[family] = {
                "selection_score": score,
                "pipe": pipe,
                "threshold": threshold,
                "threshold_info": thresh_info,
                "hparams": hparams,
                "val_metrics": val_metrics,
            }

        if score > best_score:
            best_score = score
            best_name = family
            best_pipe = pipe
            best_threshold = float(threshold)
            best_threshold_info = thresh_info
            best_hparams = hparams

    for family, info in family_best.items():
        pipe = info["pipe"]
        threshold = float(info["threshold"])
        split_metrics: dict[str, Any] = {"val": info["val_metrics"], "decision_threshold": threshold}
        split_metrics["hparams"] = info["hparams"]
        split_metrics["threshold_diagnostics"] = info["threshold_info"]
        if len(test):
            proba = pipe.predict_proba(test[features])[:, 1]
            pred = (proba >= threshold).astype(int)
            split_metrics["test"] = _metrics(test["is_late"], pred, proba)
        results["models"][family] = split_metrics

    xgb_test = results["models"].get("xgboost", {}).get("test", {})
    lr_test = results["models"].get("logistic_regression", {}).get("test", {})
    if xgb_test and lr_test:
        results["xgboost_vs_logistic_baseline_test"] = {
            metric: {
                "xgboost": xgb_test.get(metric),
                "logistic_regression": lr_test.get(metric),
                "gain": (xgb_test[metric] - lr_test[metric])
                if xgb_test.get(metric) is not None and lr_test.get(metric) is not None
                else None,
            }
            for metric in ("precision", "recall", "f1", "roc_auc", "pr_auc")
        }

    results["search"]["best_family"] = best_name
    results["search"]["best_hparams"] = best_hparams
    results["search"]["best_selection_score"] = best_score

    # Rolling-origin diagnostic includes the full development period, including
    # validation dates, so it reflects the drift the model must face later.
    development = pd.concat([train, val]).sort_values("Scheduled_Delivery_Date_Parsed")
    cv_scores = cross_validate(
        best_pipe,
        development[features],
        development["is_late"],
        cv=TimeSeriesSplit(n_splits=3),
        scoring={"roc_auc": "roc_auc", "pr_auc": "average_precision"},
        n_jobs=1,
    )
    results["rolling_origin_cv"] = {
        "method": "TimeSeriesSplit",
        "n_splits": 3,
        "period": "train_plus_validation",
        "roc_auc_mean": float(cv_scores["test_roc_auc"].mean()),
        "roc_auc_std": float(cv_scores["test_roc_auc"].std()),
        "pr_auc_mean": float(cv_scores["test_pr_auc"].mean()),
        "pr_auc_std": float(cv_scores["test_pr_auc"].std()),
    }
    recent_train = train[train["Scheduled_Delivery_Date_Parsed"] >= "2010-01-01"]
    if len(recent_train) and len(val) and len(test) and best_pipe is not None:
        recent_weights = _recency_weights(recent_train["Scheduled_Delivery_Date_Parsed"])
        recent_pipe = clone(best_pipe)
        _fit_pipeline(recent_pipe, recent_train[features], recent_train["is_late"], recent_weights)
        recent_val_proba = recent_pipe.predict_proba(val[features])[:, 1]
        recent_test_proba = recent_pipe.predict_proba(test[features])[:, 1]
        results["post_2010_training_sensitivity"] = {
            "n_train": len(recent_train),
            "validation": _metrics(
                val["is_late"], (recent_val_proba >= best_threshold).astype(int), recent_val_proba
            ),
            "test": _metrics(
                test["is_late"], (recent_test_proba >= best_threshold).astype(int), recent_test_proba
            ),
            "threshold_source": "full-training validation split; not retuned on test",
        }

    model = best_pipe
    if best_pipe is not None and len(val) and val["is_late"].nunique() > 1:
        raw_val = best_pipe.predict_proba(val[features])[:, 1]
        a, b = fit_platt(raw_val, val["is_late"].to_numpy())
        model = CalibratedClassifier(best_pipe, a, b, fitted_on="validation split")
        cal_val = model.calibrate(raw_val)
        best_threshold, best_threshold_info = precision_constrained_threshold(
            val["is_late"].to_numpy(), cal_val, min_precision=min_precision
        )
        results["calibration"] = {
            "method": "platt_on_validation",
            "a": a,
            "b": b,
            "validation_raw": calibration_report(val["is_late"], raw_val),
            "validation_calibrated": calibration_report(val["is_late"], cal_val),
            "threshold_diagnostics": best_threshold_info,
        }
        if len(test):
            raw_test = best_pipe.predict_proba(test[features])[:, 1]
            results["calibration"]["test_raw"] = calibration_report(test["is_late"], raw_test)
            results["calibration"]["test_calibrated"] = calibration_report(
                test["is_late"], model.calibrate(raw_test)
            )
        results["calibration"]["note"] = (
            "Validation late rate differs from test (prior shift); use "
            "recalibrate_late_model() on recent delivered outcomes to refresh "
            "calibration and threshold as conditions drift."
        )

    if best_name and len(test) and model is not None:
        test_proba = model.predict_proba(test[features])[:, 1]
        results["models"][best_name]["test"] = _metrics(
            test["is_late"], (test_proba >= best_threshold).astype(int), test_proba
        )
        results["models"][best_name]["decision_threshold"] = best_threshold
        results["models"][best_name]["threshold_diagnostics"] = best_threshold_info
        results["models"][best_name]["probabilities"] = (
            "calibrated" if model is not best_pipe else "raw"
        )
        results["class_balance_test"] = {
            "positive_rate": float(test["is_late"].mean()),
            "n": len(test),
        }
        results["test_roc_auc_gain_over_vendor_only"] = (
            results["models"][best_name]["test"]["roc_auc"]
            - results["baselines"]["vendor_history_only"]["test"]["roc_auc"]
        )

    bundle = {
        "pipeline": model,
        "model_name": best_name,
        "calibrated": model is not best_pipe,
        "features": features,
        "categorical": cat,
        "numeric": num,
        "threshold": best_threshold,
        "min_precision": min_precision,
        "selection_metric": selection_metric,
        "hparams": best_hparams,
        "target": "is_late",
        "metrics": results,
    }
    out = save_model_bundle("late_delivery_classifier", bundle)
    paths = project_paths()
    results["best_model"] = best_name
    results["artifact_dir"] = str(out)
    save_json(paths["metrics"] / "late_delivery_classification.json", results)
    try:
        results["db_ids"] = log_experiment(
            phase="03",
            task="late_delivery_classification",
            model_name=str(best_name),
            metrics=results,
            artifact_path=str(out),
            features=features,
        )
    except Exception as exc:
        logger.warning("Could not persist experiment metadata: %s", exc)
    logger.info(
        "Late delivery model saved to %s (best=%s %s=%.3f threshold=%.3f)",
        out,
        best_name,
        selection_metric,
        best_score,
        best_threshold,
    )
    return results


def recalibrate_late_model(
    recent: pd.DataFrame | None = None, window_days: int = 365
) -> dict[str, Any]:
    """Refresh calibration + decision threshold on recent delivered outcomes.

    Drift fix for operations: the base model is unchanged; only the probability
    mapping and threshold are refit on the most recent ``window_days`` of
    shipments whose outcome is known. Do not run this on the held-out test
    period when reporting test metrics.
    """
    from scope.models.common import project_paths as _paths
    import joblib

    path = _paths()["models"] / "late_delivery_classifier" / "model.joblib"
    bundle = joblib.load(path)
    model = bundle["pipeline"]
    base = getattr(model, "base_pipeline", model)
    if recent is None:
        df = load_shipments()
        known = df[df["is_late"].notna() & df["Delivered_To_Client_Date_Parsed"].notna()]
        cutoff = known["Delivered_To_Client_Date_Parsed"].max() - pd.Timedelta(days=window_days)
        recent = known[known["Scheduled_Delivery_Date_Parsed"] >= cutoff]
    y = recent["is_late"].astype(int).to_numpy()
    if len(recent) < 200 or len(np.unique(y)) < 2:
        raise ValueError(f"Not enough recent labelled outcomes to recalibrate ({len(recent)} rows).")
    raw = base.predict_proba(recent[bundle["features"]])[:, 1]
    a, b = fit_platt(raw, y)
    new_model = CalibratedClassifier(base, a, b, fitted_on=f"recent {window_days} days")
    min_precision = float(bundle.get("min_precision", MIN_PRECISION_DEFAULT))
    threshold, thresh_info = precision_constrained_threshold(
        y, new_model.calibrate(raw), min_precision=min_precision
    )
    bundle.update(
        {
            "pipeline": new_model,
            "threshold": threshold,
            "calibrated": True,
            "threshold_diagnostics": thresh_info,
        }
    )
    joblib.dump(bundle, path)
    info = {
        "n_rows": len(recent),
        "threshold": threshold,
        "threshold_diagnostics": thresh_info,
        "calibration": calibration_report(y, new_model.calibrate(raw)),
    }
    logger.info("Late model recalibrated on %d recent rows (threshold=%.3f)", len(recent), threshold)
    return info


if __name__ == "__main__":
    print(train_late_delivery())

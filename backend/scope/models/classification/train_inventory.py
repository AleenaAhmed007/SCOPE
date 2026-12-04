"""Phase 07 - Inventory risk classifier (stock cover vs lead time).

Designated task: classify stockout risk from stock-cover signals relative to
lead time. Opening stock is treated as the cover level; line-item quantity is
excluded so the model is not a restatement of the deterministic stockout rule.
"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, f1_score, precision_recall_curve, roc_auc_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from scope.logging_config import setup_logging
from scope.models.common import (
    build_preprocessor,
    load_shipments,
    project_paths,
    save_json,
    save_model_bundle,
)

logger = setup_logging()

# Stock cover vs lead time focus. Opening stock = cover; lead time + reorder policy
# are the planning signals. Line_Item_Quantity is forbidden (label operand).
INVENTORY_CATEGORICAL = [
    "Vendor",
    "Country",
    "Product_Group",
    "Shipment_Mode",
    "Vendor_INCO_Term",
    "Managed_By",
]
INVENTORY_NUMERIC = [
    "Inventory_Opening_Stock",
    "Inventory_Reorder_Level",
    "Inventory_Lead_Time_Days",
    "stock_cover_to_lead_ratio",
    "reorder_to_lead_ratio",
    "below_reorder",
    "Scheduled_Month",
    "Scheduled_Quarter",
    "Scheduled_DOW",
    "Line_Item_Value",
    "Pack_Price",
    "Unit_Price",
    "Weight_Kilograms_Numeric",
    "Freight_Cost_USD_Numeric",
]
INVENTORY_FORBIDDEN_FEATURES = {
    "Line_Item_Quantity",
    "Inventory_Stockout_Flag",
    "Inventory_Shortage_Quantity",
    "Inventory_Closing_Stock",
    "Inventory_Replenishment_Triggered",
    "Inventory_Stock_Out",
}


def _attach_cover_features(frame: pd.DataFrame) -> pd.DataFrame:
    out = frame.copy()
    lead = out["Inventory_Lead_Time_Days"].replace(0, np.nan)
    out["stock_cover_to_lead_ratio"] = out["Inventory_Opening_Stock"] / lead
    out["reorder_to_lead_ratio"] = out["Inventory_Reorder_Level"] / lead
    out["below_reorder"] = (
        out["Inventory_Opening_Stock"] < out["Inventory_Reorder_Level"]
    ).astype(float)
    return out


def _binary_metrics(y_true: pd.Series, probability: np.ndarray, threshold: float) -> dict[str, Any]:
    prediction = (probability >= threshold).astype(int)
    return {
        "f1": float(f1_score(y_true, prediction, zero_division=0)),
        "roc_auc": float(roc_auc_score(y_true, probability)) if y_true.nunique() > 1 else None,
        "pr_auc": float(average_precision_score(y_true, probability)) if y_true.nunique() > 1 else None,
        "precision": float(((prediction == 1) & (y_true.to_numpy() == 1)).sum() / max(prediction.sum(), 1)),
        "recall": float(((prediction == 1) & (y_true.to_numpy() == 1)).sum() / max((y_true.to_numpy() == 1).sum(), 1)),
        "confusion_matrix": [
            [int(((y_true == 0) & (prediction == 0)).sum()), int(((y_true == 0) & (prediction == 1)).sum())],
            [int(((y_true == 1) & (prediction == 0)).sum()), int(((y_true == 1) & (prediction == 1)).sum())],
        ],
    }


def _best_f1_threshold(y_true: pd.Series, probability: np.ndarray) -> float:
    precision, recall, thresholds = precision_recall_curve(y_true, probability)
    if not len(thresholds):
        return 0.5
    f1 = 2 * precision[:-1] * recall[:-1] / (precision[:-1] + recall[:-1] + 1e-12)
    return float(thresholds[int(np.argmax(f1))])


def train_inventory_experiment() -> dict[str, Any]:
    df = _attach_cover_features(load_shipments())
    target = "Inventory_Stockout_Flag"
    work = df[df[target].notna() & df["split"].isin(["train", "val", "test"])].copy()
    work[target] = work[target].astype(int)
    categorical = [column for column in INVENTORY_CATEGORICAL if column in work]
    numeric = [column for column in INVENTORY_NUMERIC if column in work]
    features = categorical + numeric
    forbidden_present = sorted(set(features) & INVENTORY_FORBIDDEN_FEATURES)
    if forbidden_present:
        raise ValueError(f"Inventory target leakage features selected: {forbidden_present}")

    train = work[work["split"] == "train"]
    val = work[work["split"] == "val"]
    test = work[work["split"] == "test"]
    if train.empty or val.empty or test.empty:
        raise ValueError("Inventory classifier requires non-empty chronological train/val/test splits.")

    candidates = {
        "logistic_regression": LogisticRegression(
            max_iter=1000, class_weight="balanced", random_state=42
        ),
        "random_forest": RandomForestClassifier(
            n_estimators=300,
            min_samples_leaf=5,
            class_weight="balanced_subsample",
            random_state=42,
            n_jobs=2,
        ),
    }
    results: dict[str, Any] = {
        "target": target,
        "task": "inventory_risk_stock_cover_vs_lead_time",
        "designated_model": "random_forest",
        "target_rule": "Inventory_Opening_Stock - Line_Item_Quantity < 0",
        "features": features,
        "forbidden_features": sorted(INVENTORY_FORBIDDEN_FEATURES),
        "feature_focus": [
            "Inventory_Opening_Stock",
            "Inventory_Lead_Time_Days",
            "stock_cover_to_lead_ratio",
            "reorder_to_lead_ratio",
            "below_reorder",
        ],
        "class_prevalence": {
            name: float(part[target].mean()) for name, part in (("train", train), ("val", val), ("test", test))
        },
        "models": {},
        "validation_baseline": {
            "model": "training_prevalence_probability",
            "probability": float(train[target].mean()),
            "pr_auc": float(average_precision_score(val[target], np.full(len(val), train[target].mean()))),
        },
        "experimental_warning": (
            "Inventory fields are unverified augmented data. The classifier uses stock-cover "
            "and lead-time signals and excludes Line_Item_Quantity so it is not the deterministic rule."
        ),
    }

    fitted: dict[str, Any] = {}
    best_name = None
    best_score = -1.0
    best_threshold = 0.5
    for model_name, estimator in candidates.items():
        steps = [("pre", build_preprocessor(numeric, categorical))]
        if model_name == "logistic_regression":
            steps.append(("scale", StandardScaler()))
        steps.append(("model", estimator))
        pipeline = Pipeline(steps)
        pipeline.fit(train[features], train[target])
        val_probability = pipeline.predict_proba(val[features])[:, 1]
        threshold = _best_f1_threshold(val[target], val_probability)
        val_metrics = _binary_metrics(val[target], val_probability, threshold)
        val_metrics["threshold"] = threshold
        results["models"][model_name] = {"validation": val_metrics}
        fitted[model_name] = (pipeline, threshold)
        score = val_metrics["pr_auc"] if val_metrics["pr_auc"] is not None else -1.0
        if score > best_score:
            best_name, best_score = model_name, score

    # Serve designated Random Forest for inventory risk; still report MAE/PR-AUC best.
    designated_name = "random_forest"
    designated_pipeline, designated_threshold = fitted[designated_name]
    test_probability = designated_pipeline.predict_proba(test[features])[:, 1]
    results["models"][designated_name]["test"] = _binary_metrics(
        test[target], test_probability, designated_threshold
    )
    results["models"][designated_name]["test"]["threshold"] = designated_threshold
    results["best_model"] = designated_name
    results["best_by_pr_auc_model"] = best_name
    results["predictive_model_trained"] = True
    selected_val_ap = results["models"][designated_name]["validation"]["pr_auc"]
    prevalence_val_ap = results["validation_baseline"]["pr_auc"]
    results["selected_model_beats_prevalence_baseline"] = bool(
        selected_val_ap is not None
        and prevalence_val_ap is not None
        and selected_val_ap > prevalence_val_ap + 1e-9
    )

    rule = (test["Inventory_Opening_Stock"] - test["Line_Item_Quantity"] < 0).astype(int)
    results["test_rule_agreement"] = float((rule == test[target]).mean())

    bundle = {
        "pipeline": designated_pipeline,
        "model_name": designated_name,
        "designated_model": designated_name,
        "features": features,
        "categorical": categorical,
        "numeric": numeric,
        "threshold": designated_threshold,
        "target": target,
        "prediction_basis": "stock_cover_vs_lead_time_classification",
        "metrics": results,
    }
    artifact = save_model_bundle("inventory_stockout_classifier", bundle)
    results["artifact_dir"] = str(artifact)
    save_json(project_paths()["metrics"] / "inventory_experiment.json", results)
    logger.info("Inventory stock-cover classifier saved: %s (designated=%s)", artifact, designated_name)
    return results


if __name__ == "__main__":
    print(train_inventory_experiment())

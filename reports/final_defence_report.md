# SCOPE Final Evaluation and Defence Report

Generated: `2026-11-29T09:16:37.696253+00:00`

## System summary

SCOPE integrates:
- Chronological preprocessing and leakage-aware features (Phase 02)
- Late-delivery classification (Phase 03)
- Delivery-duration regression (Phase 04)
- Monthly forecasting with baseline comparison (Phase 05)
- Vendor segmentation and anomaly detection (Phase 06)
- Inventory target rule audit (Phase 07)
- SHAP explainability (Phase 08)
- Hybrid RAG with synthetic-document labeling (Phase 09)
- Evidence ledger + Checker (Phase 10)
- Agentic investigation workflow (Phase 11)
- FastAPI + React frontend (Phase 12)

## Primary ML result — late delivery

- Best model: **random_forest**
- Test recall: **0.8579234972677595**
- Test precision: **0.2828828828828829**
- Test F1: **0.4254742547425474**
- Test ROC-AUC: **0.8030808159545252**
- Test PR-AUC: **0.2961392230840407**
- Test positive prevalence: **0.11806451612903225**
- Positive prevalence by split: **{'train': 0.0988098533075007, 'val': 0.1866925064599483, 'test': 0.11806451612903225}**
- Post-2010 training sensitivity test ROC-AUC: **0.8132582616794785**
- Vendor-history-only baseline ROC-AUC: **0.7866693849161142**
- Rolling-origin ROC-AUC: **0.6151698311758964 ± 0.1220933722288888**

## Supporting results

- Duration best model: **schedule_formula**
- Duration median baseline validation MAE: **86.74802110817942**
- Duration test MAE / R²: **0.2160633484162896 / 0.99986098434609**
- Forecasting frequency: **monthly**; results include naive and mean baselines.
- Monthly late-rate model MAE: **0.06330736308833093**; beats naive: **True**, beats mean: **True**.
- Monthly volume model MAE: **890661.326041589**; beats naive: **True**, beats mean: **True**.
- Inventory proxy model: **random_forest**; validation PR-AUC **0.6462308317064775** vs prevalence baseline **0.33785529715762275**; test ROC-AUC / PR-AUC: **0.7732623244014923 / 0.6950332064125123**. It excludes the two operands of the deterministic target rule and is experimental against unverified augmented fields.
- Inventory rule agreement on test rows: **1.0** (consistency check, not model accuracy).
- RAG retrieval wiring sanity MRR: **1.0** over 20 hand-authored synthetic queries; this is not a retrieval-quality claim.
- RAG runtime components: **dense embeddings + Okapi BM25 + cross-encoder reranking**; check per-query mode in the API response because optional components may be unavailable in another environment.
- Claim Checker corpus-corruption evaluation: **1.0 detection rate; 0.0 false-positive rate** over 533 cases (125 extractive claims from the current corpus). This is a controlled synthetic-corpus evaluation, not a free-form semantic-accuracy estimate.
- Vendor segmentation: **k=4, silhouette=0.26827670925046854**, with small-history and profile-outlier vendors separated.
- Unusual shipment profile flags: **89 / 1550** test shipments; flagged late-rate diagnostic **0.0898876404494382** (descriptive only).
- SHAP status: **ok**

## Model evaluation table

Supervised metrics use the held-out test split unless marked as validation. Forecast candidates are selected on validation data; only the selected estimator is scored separately on test data. Unsupervised rows show descriptive diagnostics because they have no labeled ground truth.

| Task | Model | Validation result | Test / sample result | Note |
|---|---|---|---|---|
| Late delivery | xgboost | val F1 0.454; ROC-AUC 0.742; PR-AUC 0.325 | test F1 0.371; ROC-AUC 0.774; PR-AUC 0.268 | Candidate; threshold 0.218 |
| Late delivery | logistic_regression | val F1 0.444; ROC-AUC 0.731; PR-AUC 0.305 | test F1 0.278; ROC-AUC 0.697; PR-AUC 0.199 | Candidate; threshold 0.371 |
| Late delivery | random_forest | val F1 0.514; ROC-AUC 0.788; PR-AUC 0.355 | test F1 0.425; ROC-AUC 0.803; PR-AUC 0.296 | Selected; threshold 0.191 |
| Delivery duration | dummy_median | val MAE 86.748 days | test MAE 81.188 days; R2 -0.111 | Baseline |
| Delivery duration | schedule_formula | val MAE 0.768 days | test MAE 0.216 days; R2 1.000 | Selected |
| Delivery duration | gradient_boosting | val MAE 2.859 days | test MAE 0.568 days; R2 1.000 | Candidate (schedule-anchored) |
| Delivery duration | xgboost | val MAE 1.295 days | test MAE 0.594 days; R2 1.000 | Candidate (schedule-anchored) |
| Delivery duration | random_forest | val MAE 1.829 days | test MAE 1.528 days; R2 0.998 | Candidate (schedule-anchored) |
| Monthly late-rate forecast | naive_lag1 | validation MAE 0.093 | test MAE 0.084 | Test baseline; n_test 21; shipment_count_weighted |
| Monthly late-rate forecast | mean_baseline | validation MAE 0.094 | test MAE 0.071 | Test baseline; n_test 21; shipment_count_weighted |
| Monthly late-rate forecast | persistence_linear | validation MAE 0.094 | not scored on test | Validation candidate; n_test N/A; N/A |
| Monthly late-rate forecast | gradient_boosting | validation MAE 0.083 | not scored on test | Validation candidate; n_test N/A; N/A |
| Monthly late-rate forecast | random_forest | validation MAE 0.083 | not scored on test | Validation candidate; n_test N/A; N/A |
| Monthly late-rate forecast | extra_trees | validation MAE 0.078 | test MAE 0.063 | Selected; n_test 21; shipment_count_weighted |
| Monthly late-rate forecast | arima | validation MAE 0.100 | not scored on test | Validation candidate; n_test N/A; N/A |
| Monthly volume forecast | naive_lag1 | validation MAE 1047653.361 | test MAE 1246209.857 | Test baseline; n_test 21; unweighted |
| Monthly volume forecast | mean_baseline | validation MAE 1229574.591 | test MAE 1153513.859 | Test baseline; n_test 21; unweighted |
| Monthly volume forecast | persistence_linear | validation MAE 896800.929 | not scored on test | Validation candidate; n_test N/A; N/A |
| Monthly volume forecast | gradient_boosting | validation MAE 831813.986 | not scored on test | Validation candidate; n_test N/A; N/A |
| Monthly volume forecast | random_forest | validation MAE 825823.217 | not scored on test | Validation candidate; n_test N/A; N/A |
| Monthly volume forecast | extra_trees | validation MAE 784540.118 | test MAE 890661.326 | Selected; n_test 21; unweighted |
| Monthly volume forecast | arima | validation MAE 792332.863 | not scored on test | Validation candidate; n_test N/A; N/A |
| Inventory stockout proxy | logistic_regression | val PR-AUC 0.572; F1 0.564 | test PR-AUC N/A; ROC-AUC N/A | Validation candidate; experimental, unverified source |
| Inventory stockout proxy | random_forest | val PR-AUC 0.646; F1 0.625 | test PR-AUC 0.695; ROC-AUC 0.773 | Selected; experimental, unverified source |
| Vendor segmentation | K-Means (k=4) | silhouette 0.268 | 28 clustered vendors; sizes {'0': 4, '1': 5, '2': 7, '3': 12} | Unsupervised; not a predictive accuracy score |
| Unusual shipment profile | Isolation Forest | N/A | 89 flags / 1550 (5.7%) | Unsupervised; no ground-truth anomaly labels |
| Retrospective anomaly | Isolation Forest | N/A | 85 flags / 1550 (5.5%) | Unsupervised; no ground-truth anomaly labels |
| Vendor KPI anomaly | Isolation Forest | N/A | 1 flags / 48 (2.1%) | Unsupervised; no ground-truth anomaly labels |
| RAG retrieval | dense embeddings + Okapi BM25 + cross-encoder reranking | N/A | MRR 1.000; Recall@3 1.000 | Wiring check only; 20 synthetic queries |
| Claim checker | verify_claims | 125 extracted corpus claims + 408 controlled corruptions | detection 1.000; false-positive rate 0.000 | Synthetic corpus and controlled corruption evaluation |

## Model vs baseline comparison

For MAE, lower is better; for AUC, PR-AUC, and F1, higher is better. Baselines and models use the same split when directly compared.

| Task | Selected model | Baseline | Model result | Comparison |
|---|---|---|---|---|
| Late delivery | random_forest | vendor history ROC-AUC 0.787; PR-AUC 0.255 | ROC-AUC 0.803; PR-AUC 0.296 | AUC delta 0.016 |
| Late delivery | random_forest | prevalence-only PR-AUC 0.118 | PR-AUC 0.296 | Above prevalence baseline |
| Delivery duration | schedule_formula | median baseline MAE 81.188 days | MAE 0.216 days; delta -80.972 days | Better on test; validation beats median |
| Monthly late rate | extra_trees | naive MAE 0.084; mean MAE 0.071 | model MAE 0.063 | beats naive: yes; beats mean: yes |
| Monthly volume | extra_trees | naive MAE 1246209.857; mean MAE 1153513.859 | model MAE 890661.326 | beats naive: yes; beats mean: yes |
| Inventory stockout proxy | random_forest | validation prevalence PR-AUC 0.338 | validation PR-AUC 0.646; test PR-AUC 0.695 vs test prevalence 0.379 | test AP delta 0.316; label is derived and source unverified |
| Vendor segmentation | K-Means | No labeled baseline | silhouette only | N/A: descriptive clusters, not prediction |
| Anomaly models | Isolation Forest | No labeled anomaly baseline | flag rates only | N/A: no ground truth labels |
| RAG retrieval | dense embeddings + Okapi BM25 + cross-encoder reranking | No representative relevance baseline | 20-query synthetic benchmark | N/A: not a quality benchmark |

## Important limitations

1. Inventory fields are **unverified augmented data**. The proxy classifier does not use the two fields that define its label; its scores are not operationally validated, and rule agreement is only a consistency check.
2. Synthetic RAG documents are **not official contracts/policies**.
3. Anomaly scores describe unusual shipment profiles and are not delay predictors; retrospective analysis is forensic only.
4. PostgreSQL is required. Start it with `docker compose up -d postgres` and set `SCOPE_DATABASE_URL=postgresql+psycopg://scope:scope@127.0.0.1:5432/scope`. The application fails startup if PostgreSQL is unavailable; it does not switch database backends.
5. RAG uses the active components recorded in `reports/models/rag_index/metadata.json`; dense embeddings and cross-encoder reranking are optional runtime capabilities, with BM25 as the lexical retriever.
6. RAG retrieval queries use a small synthetic corpus and are too limited to estimate production relevance.
7. Anomaly scores are investigative signals, not fraud probabilities or labeled accuracy.
8. Delivery duration uses the same prediction moment as late delivery (scheduled date known). Duration is exactly planned lead time (scheduled - PO sent) plus delay, so the schedule formula is the baseline to beat; the only uncertain part is the delay, which the late-delivery classifier models.
9. Late-delivery prevalence changes across train, validation, and test; rolling-origin CV shows substantial temporal variation.
10. 89.0% of duration-eligible shipments arrive exactly on their recorded scheduled date. If scheduled dates were revised after the fact, both the late-delivery label and the schedule-based duration estimate would be optimistic; the dataset does not record schedule revisions.

## Reproducibility

```bash
py -3.13 -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
pip install -e .
docker compose up -d postgres
$env:SCOPE_DATABASE_URL='postgresql+psycopg://scope:scope@127.0.0.1:5432/scope'
python -m scope.data.preprocessing
python scripts/run_all_phases.py
uvicorn scope.api.app:app --reload --port 8000
cd frontend && npm install && npm run dev
pytest -q
```

## Defence talking points

- Prediction moment is documented: scheduled delivery known, outcome unknown.
- Chronological splits reduce temporal leakage.
- Checker validates numeric claims and citation presence.
- Agents coordinate ML + RAG + evidence rather than free-form hallucination.
- Forecasts use monthly lag models selected against naive and mean baselines.

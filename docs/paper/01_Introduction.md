# 1. Introduction

HIV treatment programmes that ship antiretroviral (ARV) medicines and diagnostic kits depend on many vendors, freight modes, and destination countries. Production and shipping delays can leave goods unavailable for scheduled in-country distribution, and that shortfall can interrupt antiretroviral therapy when the clinic runs out of stock [1]. Country supply plans and logistics dashboards already describe orders and stock positions [1], [2]. What planners still need, before a missed date becomes a stockout, is an early view of which orders are at risk, which operational factors drive that risk, and which contractual or policy rules apply once a delay is likely.

Existing tools answer only parts of that question. Predictive models trained on public SCMS-style shipment histories can rank late-delivery risk from order, vendor, country, and mode fields [2], [3]. Feature-attribution methods such as SHAP can show which inputs moved a score [4], yet a probability and a feature list still leave the analyst without the clause, penalty, or escalation step that should follow. Large language model (LLM) assistants write fluent explanations over tables and documents, but generated text can contain numbers or citations that are not supported by any source [5]. Retrieval-augmented generation (RAG) conditions answers on retrieved passages [6], which helps, but retrieval alone does not check that every claim in a finished report still matches a stored model output or document chunk. In the literature survey carried out for this project, we found no open, low-cost system that joins leakage-aware delivery prediction, passage-cited document retrieval, and an explicit claim check before the report reaches a planner.

That gap is not only academic. If a report overstates delay risk, staff may escalate the wrong vendor or move buffer stock that was not needed. If it understates risk, a high-risk shipment can pass without attention until the clinic is short. In either case the decision (escalate, re-route, hold stock, or wait) rests on whether the claim can be traced to evidence.

This project aims to design and evaluate SCOPE (Supply Chain Operations and Predictive Evidence System), an evidence-grounded agentic pipeline that (i) predicts late-delivery risk and related operational signals on a time-ordered health-commodity shipment dataset, (ii) explains selected predictions with SHAP, (iii) retrieves policy and contract passages through hybrid RAG with passage-level citations, and (iv) stores evidence in a ledger and rejects report claims whose values or citations cannot be matched to those sources. Section II describes the methods. Section III reports the evaluation. Section IV outlines limitations and future work.

---

## References used in this Introduction

Renumber these to match your literature-survey bibliography if your teacher already fixed that list. Cite only papers you opened.

[1] C. Larson, R. Burn, A. Minnick-Sakal, M. O’Keefe Douglas, and J. Kuritsky, “Strategies to reduce risks in ARV supply chains in the developing world,” *Global Health: Science and Practice*, vol. 2, no. 4, pp. 395–402, 2014. DOI: 10.9745/GHSP-D-14-00105. PMC: PMC4307856.

[2] Replace with your survey source on HIV/ARV commodity visibility or SCMS dashboards (for example GHSC-PSM PPMR-HIV / Warehouse ADVISER material if that is what you reviewed). Keep the claim only if that source supports it.

[3] Replace with the late-delivery / SCMS machine-learning paper from your literature survey (the public PEPFAR/SCMS delivery-history dataset is the usual data source). Do not invent a title.

[4] S. M. Lundberg and S.-I. Lee, “A unified approach to interpreting model predictions,” in *Advances in Neural Information Processing Systems (NeurIPS)*, 2017.

[5] Z. Ji et al., “Survey of hallucination in natural language generation,” *ACM Computing Surveys*, vol. 55, no. 12, Art. no. 248, 2023. DOI: 10.1145/3571730.

[6] P. Lewis et al., “Retrieval-augmented generation for knowledge-intensive NLP tasks,” in *Advances in Neural Information Processing Systems (NeurIPS)*, 2020.

Optional extra if your survey already includes interpretability trade-offs:

[7] C. Rudin, “Stop explaining black box machine learning models for high stakes decisions and use interpretable models instead,” *Nature Machine Intelligence*, vol. 1, no. 5, pp. 206–215, 2019. DOI: 10.1038/s42256-019-0048-x.

---

## Structure check (teacher template)

| Para | Move | Content |
|---|---|---|
| 1 | Known | ARV multi-vendor logistics; delay → stockout; planners need risk + drivers + rules |
| 2 | Gap | ML score ≠ action; SHAP ≠ policy; LLM hallucination; RAG without claim check; survey found no open verified stack |
| 3 | Why it matters | Wrong escalate / buffer / missed clinic — decision depends on verified claims |
| 4 | Objective | Four aims SCOPE will answer in Methods |

## Honest note on plagiarism and “0 AI detection”

- Teacher rule that matters: keep plagiarism **≤10%** with proper references. Above 15% is zero marks.
- No tool can truthfully promise **0% AI detection**. Detectors are unreliable. What works: original wording, short cited facts, and a light personal edit after paste.
- Do **not** copy your old proposal PDF in large chunks into Turnitin; paraphrase.
- Swap [2] and [3] for the exact entries already in `SCOPE_Base_paper_review` so the introduction and literature survey cite the same papers.

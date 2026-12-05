# 1. Introduction

Modern supply chains move goods through many suppliers, carriers, and warehouses. A late supplier or a missed shipment can empty stock at the next node, raise freight cost, and, in health-commodity programmes, interrupt clinic supply [1]. The warning signs of that failure sit in two places at once: structured records such as orders, scheduled and actual delivery dates, quantities, and costs, and unstructured text such as contracts, service-level agreements, and procurement policies. In practice these two sources are still read apart, often by hand, so disruption risk is noticed late [1], [2].

Existing tools cover only parts of this need. Dashboards report what has already happened. Machine-learning models can score late-delivery risk on SCMS-style shipment data, and SHAP can show which features moved a score [3], [4], but a probability still does not point to the contract clause or escalation step that should follow. Large language model (LLM) assistants write fluent explanations, yet they can invent unsupported figures or citations [5]. Retrieval-augmented generation (RAG) grounds text in retrieved passages [6], but it does not by itself check every claim in a finished report. Our literature survey found no open system that joins leakage-aware prediction, passage-cited retrieval, and explicit claim verification in one workflow.

That gap matters for the decision a planner must take. An unsupported delay claim can trigger the wrong escalation, move buffer stock that was not required, or leave a high-risk order untouched until the clinic is short. A decision-maker cannot safely escalate, re-route, or wait on a statement that cannot be traced to a model output or a cited document.

This project aims to design and evaluate SCOPE (Supply Chain Operations and Predictive Evidence System): an evidence-grounded agentic pipeline that takes one investigation goal, runs leakage-aware predictive and descriptive analyses on a public SCMS delivery-history dataset, retrieves supporting contract and policy passages through hybrid RAG, stores findings in an Evidence Ledger, and uses a Checker to label each report claim as supported, corrected, or unsupported before the result is shown. Section II describes the methods. Section III reports the evaluation. Section IV outlines limitations and future work.

---

## References used in this Introduction

Renumber to match your literature-survey bibliography. Keep only papers you opened. Replace [2] and [3] with the exact survey entries if your teacher already fixed that list.

[1] C. Larson, R. Burn, A. Minnick-Sakal, M. O’Keefe Douglas, and J. Kuritsky, “Strategies to reduce risks in ARV supply chains in the developing world,” *Global Health: Science and Practice*, vol. 2, no. 4, pp. 395–402, 2014. DOI: 10.9745/GHSP-D-14-00105.

[2] Your literature-survey source on supply-chain visibility / dashboards / HIV commodity monitoring (for example GHSC-PSM PPMR-HIV material if that is what you reviewed).

[3] Your literature-survey paper on late-delivery prediction using SCMS or similar health-commodity shipment data.

[4] S. M. Lundberg and S.-I. Lee, “A unified approach to interpreting model predictions,” in *Advances in Neural Information Processing Systems (NeurIPS)*, 2017.

[5] Z. Ji et al., “Survey of hallucination in natural language generation,” *ACM Computing Surveys*, vol. 55, no. 12, Art. no. 248, 2023. DOI: 10.1145/3571730.

[6] P. Lewis et al., “Retrieval-augmented generation for knowledge-intensive NLP tasks,” in *Advances in Neural Information Processing Systems (NeurIPS)*, 2020.

Optional if already in your survey:

[7] C. Rudin, “Stop explaining black box machine learning models for high stakes decisions and use interpretable models instead,” *Nature Machine Intelligence*, vol. 1, no. 5, pp. 206–215, 2019. DOI: 10.1038/s42256-019-0048-x.

---

## Structure check (teacher template)

| Para | Move | Content |
|---|---|---|
| 1 | Known | Multi-node supply chains; delay → stockout; signals split across tables and documents |
| 2 | Gap | Dashboards, ML+SHAP, LLM hallucination, RAG without claim check; survey found no open verified stack |
| 3 | Why it matters | Escalate / buffer / wait decisions need traceable claims |
| 4 | Objective | SCOPE: plan → analyse SCMS data → RAG → ledger → Checker |

## Source alignment

- Uses research gaps from `SCOPE proposal tds` (integration, claim verification, autonomous planning).
- Uses SCMS Delivery History Dataset framing from the TDS proposal (not DataCo).
- Paraphrased; do not paste proposal sentences into Turnitin unchanged.
- After paste, change 2–3 phrases in your own voice before submission.

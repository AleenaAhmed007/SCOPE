#!/usr/bin/env python3
"""Regenerate frontend/public/sample-data fixtures from processed CSVs and reports."""

from __future__ import annotations

import csv
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parents[1] / "public" / "sample-data"


def num(v):
    if v is None or v == "":
        return None
    try:
        f = float(v)
        return int(f) if f.is_integer() else f
    except Exception:
        return v


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    shipments = list(csv.DictReader((ROOT / "data/processed/shipments.csv").open(encoding="utf-8")))
    anom = {
        r["ID"]: r
        for r in csv.DictReader(
            (ROOT / "data/processed/anomaly_scores_unusual_profile.csv").open(encoding="utf-8")
        )
    }
    vendors = list(csv.DictReader((ROOT / "data/processed/vendor_features.csv").open(encoding="utf-8")))
    segments = list(
        csv.DictReader((ROOT / "data/processed/vendor_segments.csv").open(encoding="utf-8"))
    )
    shap = json.loads((ROOT / "reports/metrics/shap_explainability.json").read_text(encoding="utf-8"))
    inv = json.loads((ROOT / "reports/investigations/investigation_1.json").read_text(encoding="utf-8"))

    late = [int(float(r["is_late"])) for r in shipments if r.get("is_late") not in ("", None)]
    dur = [
        float(r["delivery_duration_days"])
        for r in shipments
        if r.get("delivery_duration_days") not in ("", None)
    ]
    anomaly_count = sum(1 for r in anom.values() if str(r.get("is_anomaly")) in ("1", "True", "true"))

    dashboard = {
        "total_orders": len(shipments),
        "total_vendors": len({r["Vendor"] for r in shipments}),
        "late_delivery_pct": round(sum(late) / len(late) * 100, 4) if late else None,
        "avg_delivery_duration": round(sum(dur) / len(dur), 4) if dur else None,
        "unusual_profile_count": anomaly_count,
        "anomaly_count": anomaly_count,
        "recent_investigations": ["investigation_1.json"],
        "risk_distribution": {
            "on_time": int(sum(1 for x in late if x == 0)),
            "late": int(sum(1 for x in late if x == 1)),
        },
        "sample_data": True,
    }

    order_cols = [
        "ID",
        "Vendor",
        "Country",
        "Shipment_Mode",
        "Product_Group",
        "is_late",
        "delay_days",
        "Line_Item_Quantity",
        "delivery_duration_days",
        "vendor_hist_late_rate",
        "Inventory_Stockout_Flag",
        "split",
    ]

    def order_row(r, full=False):
        if full:
            return {
                k: num(v)
                if k
                not in (
                    "Vendor",
                    "Country",
                    "Shipment_Mode",
                    "Product_Group",
                    "Item_Description",
                    "Brand",
                    "split",
                )
                else v
                for k, v in r.items()
            }
        return {
            c: num(r[c]) if c not in ("Vendor", "Country", "Shipment_Mode", "Product_Group", "split") else r.get(c)
            for c in order_cols
            if c in r
        }

    late_ids = [r for r in shipments if str(r.get("is_late")) in ("1", "1.0")]
    on_time = [r for r in shipments if str(r.get("is_late")) in ("0", "0.0")]
    anom_rows = [
        r for r in shipments if r["ID"] in anom and str(anom[r["ID"]].get("is_anomaly")) in ("1", "True")
    ]
    picked, seen = [], set()
    for bucket in (anom_rows[:40], late_ids[:40], on_time[:80], shipments[:40]):
        for r in bucket:
            if r["ID"] in seen:
                continue
            seen.add(r["ID"])
            picked.append(r)
            if len(picked) >= 150:
                break
        if len(picked) >= 150:
            break

    orders_list = {"total": len(shipments), "items": [order_row(r) for r in picked[:50]], "sample_data": True}
    orders_by_id = {r["ID"]: order_row(r, full=True) for r in picked}
    anomalies_by_id = {}
    for r in picked:
        a = anom.get(r["ID"])
        if a:
            anomalies_by_id[r["ID"]] = {
                k: num(v) if k not in ("Vendor", "Country", "split", "signal_type") else v for k, v in a.items()
            }

    def clean_vendor(r):
        return {k: (v if k == "Vendor" else num(v)) for k, v in r.items()}

    passages = []
    for path in sorted((ROOT / "data/documents").rglob("*.md")):
        if path.name == "README.md":
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        parts = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
        buf = ""
        for p in parts:
            if len(buf) + len(p) < 700:
                buf = (buf + "\n\n" + p).strip()
            else:
                if buf:
                    passages.append({"doc": path.name, "path": str(path.relative_to(ROOT)), "text": buf[:1200]})
                buf = p
            if len(passages) > 80:
                break
        if buf and len(passages) <= 80:
            passages.append({"doc": path.name, "path": str(path.relative_to(ROOT)), "text": buf[:1200]})
        if len(passages) > 80:
            break

    shap["sample_data"] = True
    inv_template = {
        "status": "completed",
        "order_id": inv.get("order_id"),
        "plan": inv.get("plan"),
        "revision_history": inv.get("revision_history", []),
        "excluded_claims": inv.get("excluded_claims", []),
        "ml_findings": inv.get("predictions"),
        "document_findings": {
            "answer": inv.get("document_answer")
            or "Sample investigation uses historical shipment outcomes and policy fixtures.",
            "claims": [],
            "claim_verification": (inv.get("checker_result") or {}).get("claim_verification"),
            "citations": inv.get("citations") or [],
        },
        "evidence_ids": inv.get("evidence_ids"),
        "checker_result": inv.get("checker_result"),
        "report": inv,
        "sample_data": True,
    }

    evidence_items = []
    for i, r in enumerate(picked[:12]):
        oid = r["ID"]
        evidence_items.append(
            {
                "evidence_id": f"sample-ev-{i + 1:08d}-{oid}",
                "evidence_type": "ml_prediction",
                "source": "sample_fixture",
                "related_order_id": str(oid),
                "related_vendor": r["Vendor"],
                "document_page": None,
                "model_version": "sample_historical_proxy",
                "claim": (
                    f"Order {oid} ({r['Vendor']}) historical late flag is {r.get('is_late')}; "
                    f"vendor hist late rate {r.get('vendor_hist_late_rate')}."
                ),
                "payload": {
                    "is_late": num(r.get("is_late")),
                    "delay_days": num(r.get("delay_days")),
                    "vendor_hist_late_rate": num(r.get("vendor_hist_late_rate")),
                },
                "validation_status": "validated" if i % 4 else "needs_review",
                "validation_notes": "Sample fixture row for hosted app.",
                "created_at": "2026-12-05T08:29:42+00:00",
                "synthetic_source": True,
            }
        )

    (OUT / "dashboard.json").write_text(json.dumps(dashboard), encoding="utf-8")
    (OUT / "orders.json").write_text(json.dumps(orders_list), encoding="utf-8")
    (OUT / "orders_by_id.json").write_text(json.dumps(orders_by_id), encoding="utf-8")
    (OUT / "vendors.json").write_text(
        json.dumps({"items": [clean_vendor(v) for v in vendors[:100]], "sample_data": True}),
        encoding="utf-8",
    )
    (OUT / "vendor_segments.json").write_text(
        json.dumps({"items": [clean_vendor(v) for v in segments], "sample_data": True}),
        encoding="utf-8",
    )
    (OUT / "anomalies.json").write_text(json.dumps(anomalies_by_id), encoding="utf-8")
    (OUT / "shap.json").write_text(json.dumps(shap), encoding="utf-8")
    (OUT / "evidence.json").write_text(
        json.dumps({"items": evidence_items, "sample_data": True}), encoding="utf-8"
    )
    (OUT / "rag_passages.json").write_text(json.dumps(passages), encoding="utf-8")
    (OUT / "investigation_template.json").write_text(json.dumps(inv_template), encoding="utf-8")
    print(f"Wrote {len(list(OUT.iterdir()))} fixtures to {OUT}")


if __name__ == "__main__":
    main()

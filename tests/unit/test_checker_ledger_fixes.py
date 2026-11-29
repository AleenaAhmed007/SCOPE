"""Regression tests: checker must find its evidence in a large ledger, and an
investigation with no remaining document claims must not report 'validated'."""

from scope.agents import workflow
from scope.evidence import checker


class _NullSession:
    def add(self, _):
        pass

    def commit(self):
        pass

    def close(self):
        pass


def test_checker_finds_requested_evidence_beyond_first_page(monkeypatch) -> None:
    target = {"evidence_id": "new", "claim": "Order 1 late probability 0.200", "payload": {"p": 0.2},
              "evidence_type": "ml_prediction", "source": "model"}
    older = [{"evidence_id": f"old{i}", "claim": "", "payload": {}, "evidence_type": "ml_prediction",
              "source": "model"} for i in range(500)]

    def fake_list_evidence(limit=100, evidence_ids=None):
        # Mimics the database: a capped page holds only older rows.
        if evidence_ids is not None:
            return [e for e in older + [target] if e["evidence_id"] in evidence_ids]
        return older[:limit]

    monkeypatch.setattr(checker, "list_evidence", fake_list_evidence)
    monkeypatch.setattr(checker, "update_validation", lambda *a: None)
    monkeypatch.setattr(checker, "init_db", lambda: None)
    monkeypatch.setattr(checker, "get_session", _NullSession)

    result = checker.run_checker(["new"])
    assert result["checked"] == 1
    assert result["results"][0]["evidence_id"] == "new"


def _checker_stub(monkeypatch) -> None:
    monkeypatch.setattr(
        workflow,
        "run_checker",
        lambda evidence_ids: {"checked": 1, "validated": 1, "needs_review": 0,
                              "results": [{"evidence_id": "ml", "status": "validated", "notes": "ok"}]},
    )
    monkeypatch.setattr(workflow, "update_validation", lambda *a: None)


def test_no_remaining_document_claims_is_insufficient_evidence(monkeypatch) -> None:
    _checker_stub(monkeypatch)
    result = workflow.checker_node(
        {
            "needs_documents": True,
            "evidence_ids": ["ml"],
            "claim_evidence_ids": [],
            "document_findings": {"claims": [], "retrieved": []},
        }
    )
    assert result["status"] == "insufficient_evidence"
    assert workflow.route_after_checker(result) == "report"


def test_ml_only_investigation_can_still_validate(monkeypatch) -> None:
    _checker_stub(monkeypatch)
    result = workflow.checker_node({"needs_documents": False, "evidence_ids": ["ml"], "claim_evidence_ids": []})
    assert result["status"] == "validated"

from pathlib import Path

from corrosight.claims import validate_claims, verification_score, write_claims_template
from corrosight.ledger import ProvenanceLedger


def test_validate_claims_ok(tmp_path: Path) -> None:
    ledger = ProvenanceLedger(tmp_path / "ledger.jsonl")
    e = ledger.append_artifact(url="https://example.com", body=b"x")
    doc = {
        "report_title": "t",
        "claims": [{"claim_id": "c1", "text": "hello", "ledger_refs": [e.entry_id], "confidence": "high"}],
    }
    ok, issues = validate_claims(doc, ledger.index_by_id())
    assert ok
    assert issues == []
    assert verification_score(doc, ledger.index_by_id()) == 1.0


def test_validate_unknown_ref(tmp_path: Path) -> None:
    ledger = ProvenanceLedger(tmp_path / "ledger.jsonl")
    ledger.append_artifact(url="https://example.com", body=b"x")
    doc = {
        "report_title": "t",
        "claims": [{"claim_id": "c1", "text": "hello", "ledger_refs": ["missing"], "confidence": "high"}],
    }
    ok, issues = validate_claims(doc, ledger.index_by_id())
    assert not ok
    assert any("unknown ledger_ref" in i for i in issues)


def test_template_writes(tmp_path: Path) -> None:
    p = tmp_path / "t.json"
    write_claims_template(p)
    assert p.exists()

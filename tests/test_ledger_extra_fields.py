from pathlib import Path

from corrosight.ledger import ProvenanceLedger


def test_extra_fields_included_in_chain(tmp_path: Path) -> None:
    ledger = ProvenanceLedger(tmp_path / "ledger.jsonl")
    e1 = ledger.append_artifact(
        url="https://example.com/",
        body=b"a",
        extra_fields={"http_status": 200, "pentest": {"phase": "probe", "path": "/"}},
    )
    e2 = ledger.append_artifact(url="https://example.com/b", body=b"b", extra_fields={"http_status": 404})
    ok, msg = ledger.verify_chain()
    assert ok, msg
    assert e2.prev_hash == e1.entry_hash
    rows = ledger.entries()
    assert rows[0]["http_status"] == 200
    assert rows[1]["http_status"] == 404

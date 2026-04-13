from pathlib import Path

from corrosight.ledger import ProvenanceLedger


def test_chain_verifies(tmp_path: Path) -> None:
    ledger = ProvenanceLedger(tmp_path / "ledger.jsonl")
    a = ledger.append_artifact(url="https://example.com/a", body=b"hello")
    b = ledger.append_artifact(url="https://example.com/b", body=b"world")
    ok, msg = ledger.verify_chain()
    assert ok, msg
    assert a.entry_id != b.entry_id
    assert b.prev_hash == a.entry_hash


def test_tamper_detected(tmp_path: Path) -> None:
    ledger = ProvenanceLedger(tmp_path / "ledger.jsonl")
    ledger.append_artifact(url="https://example.com/a", body=b"hello")
    p = tmp_path / "ledger.jsonl"
    lines = p.read_text(encoding="utf-8").strip().splitlines()
    bad = lines[0].replace("example.com", "evil.com")
    p.write_text(bad + "\n", encoding="utf-8")
    ok, msg = ledger.verify_chain()
    assert not ok

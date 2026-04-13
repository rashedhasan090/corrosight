from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass
class ClaimRecord:
    claim_id: str
    text: str
    ledger_refs: list[str]
    confidence: str


def load_claims_file(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def validate_claims(doc: dict[str, Any], ledger_index: dict[str, dict[str, Any]]) -> tuple[bool, list[str]]:
    """Return (ok, issues). Each claim must cite >=1 ledger entry_id that exists."""
    issues: list[str] = []
    claims = doc.get("claims")
    if not isinstance(claims, list):
        return False, ["top-level 'claims' must be a list"]

    for i, c in enumerate(claims):
        if not isinstance(c, dict):
            issues.append(f"claim[{i}] must be an object")
            continue
        cid = c.get("claim_id", f"idx-{i}")
        text = c.get("text")
        refs = c.get("ledger_refs", [])
        if not isinstance(text, str) or not text.strip():
            issues.append(f"{cid}: text required")
        if not isinstance(refs, list) or not refs:
            issues.append(f"{cid}: ledger_refs must be a non-empty list")
            continue
        for ref in refs:
            if ref not in ledger_index:
                issues.append(f"{cid}: unknown ledger_ref {ref}")

    return (len(issues) == 0), issues


def verification_score(doc: dict[str, Any], ledger_index: dict[str, dict[str, Any]]) -> float:
    ok, _ = validate_claims(doc, ledger_index)
    if not ok:
        return 0.0
    claims = doc.get("claims", [])
    if not claims:
        return 1.0
    backed = 0
    for c in claims:
        if not isinstance(c, dict):
            continue
        refs = c.get("ledger_refs", [])
        if isinstance(refs, list) and all(r in ledger_index for r in refs):
            backed += 1
    return backed / max(len(claims), 1)


def write_claims_template(path: Path) -> None:
    tpl = {
        "report_title": "Example OSINT memo",
        "claims": [
            {
                "claim_id": "c-001",
                "text": "Replace with a factual claim you can support from a fetched page.",
                "ledger_refs": ["PASTE_LEDGER_ENTRY_ID_HERE"],
                "confidence": "medium",
            }
        ],
    }
    path.write_text(json.dumps(tpl, indent=2) + "\n", encoding="utf-8")

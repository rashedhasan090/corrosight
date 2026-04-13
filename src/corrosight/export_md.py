from __future__ import annotations

from pathlib import Path
from typing import Any


def export_markdown(
    *,
    out_path: Path,
    doc: dict[str, Any],
    ledger_rows: list[dict[str, Any]],
    chain_ok: bool,
    chain_msg: str,
    score: float,
) -> None:
    lines: list[str] = []
    lines.append(f"# {doc.get('report_title', 'OSINT report')}")
    lines.append("")
    lines.append("## Provenance")
    lines.append(f"- Ledger chain verification: **{'PASS' if chain_ok else 'FAIL'}** ({chain_msg})")
    lines.append(f"- Claim verification score: **{score:.2f}** (1.0 means every claim cites only real ledger rows)")
    lines.append("")
    lines.append("## Claims")
    for c in doc.get("claims", []):
        if not isinstance(c, dict):
            continue
        cid = c.get("claim_id", "?")
        lines.append(f"### {cid}")
        lines.append(c.get("text", ""))
        lines.append("")
        lines.append("Ledger refs:")
        for r in c.get("ledger_refs", []) or []:
            lines.append(f"- `{r}`")
        lines.append("")
    lines.append("## Ledger (append-only)")
    lines.append("")
    lines.append("| entry_id | url | content_sha256 |")
    lines.append("|---|---|---|")
    for row in ledger_rows:
        lines.append(
            f"| `{row.get('entry_id','')}` | {row.get('url','')} | `{row.get('content_sha256','')}` |"
        )
    lines.append("")
    out_path.write_text("\n".join(lines), encoding="utf-8")

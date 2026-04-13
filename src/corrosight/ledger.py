from __future__ import annotations

import hashlib
import json
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any


def _sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _canonical_dumps(obj: dict[str, Any]) -> bytes:
    return json.dumps(obj, sort_keys=True, separators=(",", ":")).encode("utf-8")


@dataclass(frozen=True)
class LedgerEntry:
    entry_id: str
    prev_hash: str
    url: str
    fetched_at: str
    content_sha256: str
    content_length: int
    entry_hash: str


class ProvenanceLedger:
    """Append-only ledger where each row hashes the previous row (tamper-evident chain)."""

    def __init__(self, ledger_path: Path) -> None:
        self.path = ledger_path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if not self.path.exists():
            self.path.write_text("", encoding="utf-8")

    def _last_prev_hash(self) -> str:
        if self.path.stat().st_size == 0:
            return "genesis"
        last_line = ""
        with self.path.open(encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    last_line = line
        if not last_line:
            return "genesis"
        row = json.loads(last_line)
        return row["entry_hash"]

    def append_artifact(
        self,
        *,
        url: str,
        body: bytes,
        max_store_bytes: int = 512_000,
        extra_fields: dict[str, Any] | None = None,
    ) -> LedgerEntry:
        """Record a fetched artifact. Stores truncated body sidecar for audit (optional)."""
        entry_id = str(uuid.uuid4())
        prev_hash = self._last_prev_hash()
        fetched_at = datetime.now(UTC).isoformat()
        content_sha256 = _sha256_hex(body)
        content_length = len(body)

        body_record_path = self.path.parent / "artifacts" / f"{content_sha256}.bin"
        body_record_path.parent.mkdir(parents=True, exist_ok=True)
        body_record_path.write_bytes(body[:max_store_bytes])

        payload: dict[str, Any] = {
            "entry_id": entry_id,
            "prev_hash": prev_hash,
            "url": url,
            "fetched_at": fetched_at,
            "content_sha256": content_sha256,
            "content_length": content_length,
            "stored_bytes": min(len(body), max_store_bytes),
            "artifact_path": str(body_record_path.as_posix()),
        }
        if extra_fields:
            for k, v in extra_fields.items():
                if k in payload:
                    msg = f"extra_fields key '{k}' collides with reserved ledger field"
                    raise ValueError(msg)
                payload[k] = v
        entry_hash = _sha256_hex(_canonical_dumps(payload) + prev_hash.encode("utf-8"))
        row = {**payload, "entry_hash": entry_hash}

        with self.path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(row, sort_keys=True) + "\n")

        return LedgerEntry(
            entry_id=entry_id,
            prev_hash=prev_hash,
            url=url,
            fetched_at=fetched_at,
            content_sha256=content_sha256,
            content_length=content_length,
            entry_hash=entry_hash,
        )

    def entries(self) -> list[dict[str, Any]]:
        rows: list[dict[str, Any]] = []
        with self.path.open(encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                rows.append(json.loads(line))
        return rows

    def verify_chain(self) -> tuple[bool, str]:
        rows = self.entries()
        if not rows:
            return True, "empty ledger (valid)"
        prev = "genesis"
        for row in rows:
            payload = {k: v for k, v in row.items() if k != "entry_hash"}
            expected = _sha256_hex(_canonical_dumps(payload) + prev.encode("utf-8"))
            if row.get("prev_hash") != prev:
                return False, f"prev_hash mismatch at entry_id={row.get('entry_id')}"
            if row.get("entry_hash") != expected:
                return False, f"entry_hash mismatch at entry_id={row.get('entry_id')}"
            prev = row["entry_hash"]
        return True, f"ok ({len(rows)} entries)"

    def index_by_id(self) -> dict[str, dict[str, Any]]:
        return {row["entry_id"]: row for row in self.entries() if "entry_id" in row}

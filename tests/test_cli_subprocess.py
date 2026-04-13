from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path


def _corrosight() -> list[str]:
    return [sys.executable, "-m", "corrosight"]


def test_cli_init_ingest_verify_export(tmp_path: Path) -> None:
    repo_readme = Path(__file__).resolve().parents[1] / "README.md"
    assert repo_readme.exists()

    def run(args: list[str]) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            _corrosight() + args,
            cwd=tmp_path,
            capture_output=True,
            text=True,
            check=False,
            env={"NO_COLOR": "1"},
        )

    assert run(["init"]).returncode == 0
    p = run(["ingest", "--file", str(repo_readme), "--url", "file://README.md"])
    assert p.returncode == 0, p.stdout + p.stderr
    assert run(["status"]).returncode == 0

    subprocess.run(_corrosight() + ["template", "--out", "claims.json"], cwd=tmp_path, check=True)
    row = json.loads((tmp_path / ".corrosight/ledger.jsonl").read_text(encoding="utf-8").splitlines()[0])
    doc = json.loads((tmp_path / "claims.json").read_text(encoding="utf-8"))
    doc["claims"][0]["ledger_refs"] = [row["entry_id"]]
    doc["claims"][0]["text"] = "README exists and contains the project name."
    (tmp_path / "claims.json").write_text(json.dumps(doc, indent=2) + "\n", encoding="utf-8")

    v = run(["verify", "claims.json"])
    assert v.returncode == 0, v.stdout + v.stderr

    e = run(["export", "claims.json", "--out", "report.md"])
    assert e.returncode == 0, e.stdout + e.stderr
    report = (tmp_path / "report.md").read_text(encoding="utf-8")
    assert "Provenance" in report
    assert row["entry_id"] in report

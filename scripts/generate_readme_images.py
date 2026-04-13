#!/usr/bin/env python3
"""Generate PNG terminal-style screenshots for README (requires Pillow)."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path


def _run(cwd: Path, corrosight: Path, args: list[str]) -> tuple[int, str]:
    p = subprocess.run(
        [str(corrosight), *args],
        cwd=cwd,
        capture_output=True,
        text=True,
        env={"NO_COLOR": "1", **dict(__import__("os").environ)},
    )
    return p.returncode, (p.stdout + p.stderr).rstrip() + "\n"


def _png(text: str, out: Path, *, title: str) -> None:
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError as e:  # pragma: no cover
        raise SystemExit("Install Pillow: pip install pillow") from e

    out_lines = [title, ""] + text.strip().splitlines()
    pad = 18
    line_h = 22
    w = min(max((len(s) + 2) * 8 for s in out_lines), 1100)
    h = pad * 2 + line_h * len(out_lines) + 24
    img = Image.new("RGB", (w, h), (18, 18, 18))
    draw = ImageDraw.Draw(img)
    try:
        font = ImageFont.truetype("Menlo.ttc", 14)
    except OSError:
        font = ImageFont.load_default()

    y = pad
    draw.text((pad, y), out_lines[0], fill=(160, 255, 160), font=font)
    y += int(line_h * 1.35)
    for line in out_lines[2:]:
        draw.text((pad, y), line, fill=(230, 230, 230), font=font)
        y += line_h
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out, format="PNG")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo-root", type=Path, required=True)
    ap.add_argument("--out-dir", type=Path, default=Path("docs/images"))
    args = ap.parse_args()

    repo = args.repo_root.resolve()
    out_dir = args.out_dir if args.out_dir.is_absolute() else (repo / args.out_dir)

    with tempfile.TemporaryDirectory() as td:
        cwd = Path(td)
        subprocess.run([sys.executable, "-m", "venv", str(cwd / ".venv")], check=True)
        py = cwd / ".venv/bin/python"
        if not py.exists():
            py = cwd / ".venv/Scripts/python.exe"
        subprocess.run([str(py), "-m", "pip", "-q", "install", "-e", str(repo)], check=True)
        cs = cwd / ".venv/bin/corrosight"
        if not cs.exists():
            cs = cwd / ".venv/Scripts/corrosight.exe"

        steps: list[tuple[str, str, list[str]]] = []

        code, out = _run(cwd, cs, ["init"])
        assert code == 0, out
        steps.append(("01-init.png", "$ corrosight init", out))

        code, out = _run(
            cwd,
            cs,
            ["ingest", "--file", str(repo / "README.md"), "--url", "file://README.md"],
        )
        assert code == 0, out
        steps.append(("02-ingest.png", "$ corrosight ingest --file README.md --url file://README.md", out))

        code, out = _run(cwd, cs, ["status"])
        assert code == 0, out
        steps.append(("03-status.png", "$ corrosight status", out))

        subprocess.run([str(cs), "template", "--out", "claims.json"], cwd=cwd, check=True)
        row = json.loads((cwd / ".corrosight/ledger.jsonl").read_text(encoding="utf-8").splitlines()[0])
        claims = json.loads((cwd / "claims.json").read_text(encoding="utf-8"))
        claims["claims"][0]["ledger_refs"] = [row["entry_id"]]
        claims["claims"][0]["text"] = "README states CorroSight is an evidence-first OSINT CLI."
        (cwd / "claims.json").write_text(json.dumps(claims, indent=2) + "\n", encoding="utf-8")

        code, out = _run(cwd, cs, ["verify", "claims.json"])
        assert code == 0, out
        steps.append(("04-verify.png", "$ corrosight verify claims.json", out))

        code, out = _run(cwd, cs, ["export", "claims.json", "--out", "report.md"])
        assert code == 0, out
        steps.append(("05-export.png", "$ corrosight export claims.json --out report.md", out))

        for fname, title, text in steps:
            _png(text, out_dir / fname, title=title)

    print(f"Wrote images to {out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

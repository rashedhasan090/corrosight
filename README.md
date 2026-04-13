# CorroSight

**Author:** [Md Rashedul Hasan](https://www.mdrashedulhasan.me) · **Repository:** [github.com/rashedhasan090/corrosight](https://github.com/rashedhasan090/corrosight)

CorroSight is an **evidence-first penetration testing assistant**. It helps you run **authorized** web reconnaissance and **content discovery** while automatically building a **tamper-evident Provenance Ledger**: every HTTP response you record is hash-chained, so your notes and exports can be tied back to **primary artifacts** (response bodies, hashes, and metadata).

CorroSight is designed to make your testing workflow **more defensible and more repeatable**, not to replace human judgment, exploit development, or full-scope engagements.

---

## Table of contents

- [What CorroSight does well](#what-corrosight-does-well)
- [What CorroSight is not](#what-corrosight-is-not)
- [Installation](#installation)
- [Quick start: penetration test workflow](#quick-start-penetration-test-workflow)
- [Command reference](#command-reference)
- [Evidence model (ledger + exports)](#evidence-model-ledger--exports)
- [Optional: OpenAI-assisted drafting](#optional-openai-assisted-drafting)
- [HTTPS / TLS notes (macOS)](#https--tls-notes-macos)
- [Legal and ethics](#legal-and-ethics)
- [Screenshots](#screenshots)
- [Development and tests](#development-and-tests)
- [License](#license)

---

## What CorroSight does well

- **Content discovery with receipts**: probe common paths and store each response in the ledger with **HTTP status**, **selected headers**, and **content hashes**.
- **Triage reporting**: generate a Markdown report that maps interesting statuses/paths to **ledger entry IDs** (useful for client deliverables and internal QA).
- **Chain-of-custody**: verify the ledger hash chain with `corrosight status` before you ship a report.
- **Optional LLM drafting** for narrative claims, still gated by `verify` + `export` discipline.

---

## What CorroSight is not

- Not a fully autonomous “AI hacker” framework.
- Not a replacement for professional methodology, threat modeling, authenticated testing, or manual validation.
- Not an exploitation engine (no built-in payload library, no automated exploitation chain).

---

## Installation

**Requirements:** Python **3.11+**

```bash
git clone https://github.com/rashedhasan090/corrosight.git
cd corrosight
python3 -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -U pip
pip install -e .
corrosight --version
```

Optional OpenAI support:

```bash
pip install -e ".[openai]"
```

Developer install (tests + screenshot generator):

```bash
pip install -e ".[dev]"
```

---

## Quick start: penetration test workflow

**Only use this against systems you are authorized to test.**

```bash
corrosight init
corrosight pentest scope --url https://your-authorized-target.example
corrosight pentest paths --delay 0.2 --max-paths 30
corrosight pentest report --out pentest_report.md
corrosight status
```

Notes:

- `--delay` helps avoid hammering targets (and looks more professional in real engagements).
- `--max-paths` caps work for quick scans; remove the cap when you intend full discovery.
- `--wordlist /path/to/paths.txt` uses your own newline-delimited paths (defaults to a **small bundled** list).

### Offline / lab workflows (artifacts without HTTPS)

If TLS is broken on your workstation, you can still use the ledger discipline for **local** evidence:

```bash
corrosight ingest --file ./response.html --url "file://response.html"
```

---

## Command reference

### Core

| Command | Purpose |
|--------|---------|
| `corrosight init` | Create `./.corrosight/` and an empty `ledger.jsonl`. |
| `corrosight fetch URL` | `GET` a URL and append a ledger row (stores truncated body + metadata). |
| `corrosight ingest --file PATH [--url URI]` | Hash and store a local file as a ledger artifact. |
| `corrosight status` | Show recent ledger rows and verify the hash chain. |

### Penetration testing helpers

| Command | Purpose |
|--------|---------|
| `corrosight pentest scope --url BASE` | Save authorized scope (`pentest_scope.json`). |
| `corrosight pentest paths ...` | Probe paths and record each response in the ledger. |
| `corrosight pentest report --out FILE` | Generate a Markdown triage report from pentest ledger rows. |

### Reporting / LLM (optional)

| Command | Purpose |
|--------|---------|
| `corrosight template` | Write a starter `claims.json` for narrative reporting. |
| `corrosight verify claims.json` | Ensure every claim cites real ledger IDs. |
| `corrosight export claims.json` | Export verified narrative report to Markdown. |
| `corrosight draft --instruction "..."` | Optional OpenAI draft of `claims.json` (review + verify). |

---

## Evidence model (ledger + exports)

1. **Append-only ledger** (`./.corrosight/ledger.jsonl`): each ingestion hashes the previous row.
2. **Artifacts** (`./.corrosight/artifacts/`): truncated bytes for audit and reproducibility.
3. **Pentest rows** include structured metadata under `pentest` plus `http_status` and redacted `response_headers`.
4. **Narrative exports** (`verify`/`export`) require explicit `ledger_refs` so prose cannot drift from evidence.

---

## Optional: OpenAI-assisted drafting

```bash
export OPENAI_API_KEY="..."
corrosight draft --instruction "Write conservative claims supported only by the provided snippets."
```

Always review output, run `verify`, then `export`.

---

## HTTPS / TLS notes (macOS)

`fetch` uses Mozilla CA certificates via `certifi`. If you still see `CERTIFICATE_VERIFY_FAILED` on some macOS Python.org installs, run the **“Install Certificates.command”** for that Python, or rely on `ingest` for local artifacts.

---

## Legal and ethics

- Use CorroSight **only on systems you are authorized** to test, with written permission when required.
- Respect scope, rate limits, safe harbor rules, and local law.
- Do not commit `.corrosight/` to git (it can contain sensitive response material).

---

## Screenshots

The images below were generated from a clean local demo workflow (`init` → `ingest` → `status` → `verify` → `export`). Regenerate with:

```bash
pip install -e ".[dev]"
python scripts/generate_readme_images.py --repo-root .
```

![corrosight init](docs/images/01-init.png)

![corrosight ingest](docs/images/02-ingest.png)

![corrosight status](docs/images/03-status.png)

![corrosight verify](docs/images/04-verify.png)

![corrosight export](docs/images/05-export.png)

---

## Development and tests

```bash
pip install -e ".[dev]"
pytest -q
```

---

## License

Apache-2.0. See `LICENSE` and `NOTICE`.

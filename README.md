# CorroSight

**Author:** [Md Rashedul Hasan](https://www.mdrashedulhasan.me) · **Repository:** [github.com/rashedhasan090/corrosight](https://github.com/rashedhasan090/corrosight)

CorroSight is a small **evidence-first OSINT CLI**. It keeps a local, append-only **Provenance Ledger** where each row is **hash-chained** to the previous row, so you can detect tampering and force downstream “claims” to cite **real** ledger entries before you export a report.

This is **not** an autonomous penetration-testing agent.

---

## Table of contents

- [Why CorroSight (vs. Strix-style agents)](#why-corrosight-vs-strix-style-agents)
- [What is novel](#what-is-novel)
- [Installation](#installation)
- [5-minute tutorial (offline-safe)](#5-minute-tutorial-offline-safe)
- [Command reference](#command-reference)
- [Workflow diagram](#workflow-diagram)
- [Screenshots](#screenshots)
- [Optional: OpenAI-assisted drafting](#optional-openai-assisted-drafting)
- [HTTPS fetching notes (macOS / TLS)](#https-fetching-notes-macos--tls)
- [Ethics and data handling](#ethics-and-data-handling)
- [Development and tests](#development-and-tests)
- [Regenerating README images](#regenerating-readme-images)
- [License](#license)

---

## Why CorroSight (vs. Strix-style agents)

Tools like **[Strix](https://github.com/usestrix/strix)** focus on **autonomous offensive security testing**: dynamic validation, multi-agent collaboration, sandboxes, and exploitation-oriented workflows.

CorroSight targets a different problem:

| Topic | Strix-style agents | **CorroSight** |
|------|--------------------|----------------|
| Primary goal | Find and validate vulnerabilities | **Bind analysis to fetched evidence** |
| Core artifact | PoC / vuln report | **Provenance Ledger + verified claims** |
| Trust model | Runtime validation | **Hash chain + mandatory `ledger_refs`** |
| LLM role | Drives hacking tasks | **Optional drafting**; verification still required |

If you want “AI hackers breaking apps,” use Strix. If you want **receipts for OSINT**, use CorroSight.

CorroSight is **not affiliated** with Strix and does **not** reuse Strix code.

---

## What is novel

1. **Hash-chained ledger**  
   Each ingestion event hashes the prior row. Run `corrosight status` to verify the chain.

2. **Ledger-linked claims**  
   `claims.json` must reference **existing** `entry_id` values. Otherwise `verify` fails.

3. **Export gate**  
   `export` **refuses** to write `report.md` unless `verify` passes. Polished prose cannot bypass missing provenance.

4. **`ingest` for offline / lab workflows**  
   Hash and record a **local file** (great for training, air-gapped analysis, or when TLS is misconfigured).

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

## 5-minute tutorial (offline-safe)

From any empty working directory:

```bash
corrosight init
corrosight ingest --file ./README.md --url file://README.md
corrosight status
corrosight template --out claims.json
```

Edit `claims.json`: set `ledger_refs` to an `entry_id` you see in `status`, and write a claim that is **actually supported** by that file.

```bash
corrosight verify claims.json
corrosight export claims.json --out report.md
```

Your project stores state under `./.corrosight/` (ledger + truncated artifact bytes). **Do not commit** `.corrosight/` to git.

---

## Command reference

| Command | Purpose |
|--------|---------|
| `corrosight init` | Create `./.corrosight/` and an empty `ledger.jsonl`. |
| `corrosight ingest --file PATH [--url URI]` | Add a **local file** to the ledger (offline friendly). |
| `corrosight fetch URL` | Fetch a remote URL over HTTPS (uses Mozilla CA bundle via `certifi`). |
| `corrosight status` | Print recent rows and **verify** the hash chain. |
| `corrosight template [--out FILE]` | Write a starter `claims.json`. |
| `corrosight verify claims.json` | Ensure every claim cites real ledger IDs. |
| `corrosight export claims.json [--out FILE]` | Write Markdown **only if** verification passes. |
| `corrosight draft --instruction "..."` | Optional: ask OpenAI to draft `claims.json` (review + `verify`!). |

Global flags: `corrosight --version`

---

## Workflow diagram

```mermaid
flowchart LR
  A[init] --> B[ingest or fetch]
  B --> L[Provenance Ledger]
  L --> C[edit claims.json]
  C --> V[verify]
  V -->|pass| X[export report.md]
  V -->|fail| C
```

---

## Screenshots

Captured from a clean run using **`ingest`** (no network required). Regenerate anytime with `scripts/generate_readme_images.py` (see below).

### `corrosight init`

![corrosight init](docs/images/01-init.png)

### `corrosight ingest` (local file into ledger)

![corrosight ingest](docs/images/02-ingest.png)

### `corrosight status` (table + chain check)

![corrosight status](docs/images/03-status.png)

### `corrosight verify`

![corrosight verify](docs/images/04-verify.png)

### `corrosight export`

![corrosight export](docs/images/05-export.png)

---

## Optional: OpenAI-assisted drafting

```bash
export OPENAI_API_KEY="..."
# optional: export CORROSIGHT_MODEL="gpt-4o-mini"
corrosight draft --instruction "Propose only claims directly supported by the snippets; omit uncertainty."
```

You **must** manually review the draft, run `verify`, then `export`.

---

## HTTPS fetching notes (macOS / TLS)

`fetch` uses `certifi` for CA certificates. If you still see `CERTIFICATE_VERIFY_FAILED` on macOS Python.org builds, run the **“Install Certificates.command”** that ships with that Python, **or** use `ingest` for local artifacts.

---

## Ethics and data handling

- Only `fetch` / `ingest` data you are **authorized** to collect and respect site policies and applicable law.
- Truncated copies of fetched bytes are stored under `.corrosight/artifacts/` for audit and reproducibility.
- Do not paste sensitive case material into third-party LLM APIs unless your policy allows it.

---

## Development and tests

```bash
pip install -e ".[dev]"
pytest -q
```

CI runs on pushes and PRs (GitHub Actions).

---

## Regenerating README images

Requires Pillow (included in `.[dev]`):

```bash
pip install -e ".[dev]"
python scripts/generate_readme_images.py --repo-root .
```

Outputs PNGs under `docs/images/`.

---

## License

Apache-2.0. See `LICENSE` and `NOTICE`.

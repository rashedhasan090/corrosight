# CorroSight

**Lead author:** [Md Rashedul Hasan](https://www.mdrashedulhasan.me)

CorroSight is a small, **evidence-first OSINT CLI** built around a novel **Provenance Ledger**: an append-only, **hash-chained** record of what you actually fetched, so downstream notes and LLM drafts cannot “float free” of primary artifacts.

This is **not** an autonomous penetration-testing agent.

## Why CorroSight exists (vs. tools like Strix)

Projects such as **[Strix](https://github.com/usestrix/strix)** focus on **autonomous offensive security testing** (dynamic validation, multi-agent hacking workflows, rich runtime sandboxes).

CorroSight targets a different problem:

- **Integrity of open-source intelligence**, not exploitation.
- **Mandatory provenance**: every exported “claim” must cite **real ledger entry IDs** created by `fetch`.
- **Tamper evidence**: the ledger is a **hash chain** over ingestion events (lightweight, local, auditable).
- **Optional LLM assist**: `draft` can propose `claims.json`, but your workflow should still pass `verify` before `export`.

If you want “AI hackers breaking apps,” use Strix. If you want “**receipts for OSINT**,” use CorroSight.

## Novelty / differentiator (summary)

1. **Ledger-linked claims graph**: claims are invalid unless they reference fetched artifacts recorded in the ledger.
2. **Hash-chained append-only ledger** with offline verification (`corrosight status`).
3. **Export gate**: Markdown export is **refused** unless verification passes (prevents polished reports with smuggled assertions).

## Quick start

```bash
cd corrosight
python -m venv .venv
source .venv/bin/activate
pip install -e .

corrosight init
corrosight fetch "https://example.com"
corrosight status
corrosight template --out claims.json
# edit claims.json: replace ledger_refs with real entry_id values from status
corrosight verify claims.json
corrosight export claims.json --out report.md
```

### Optional OpenAI drafting

```bash
pip install -e ".[openai]"
export OPENAI_API_KEY="..."
corrosight draft --instruction "Summarize only what is supported by snippets; be conservative."
```

Then review `claims.draft.json`, run `verify`, and `export`.

## Ethics / scope

- Only fetch targets you are **authorized** to access and respect site policies/rate limits.
- CorroSight stores a **truncated copy** of fetched bytes under `.corrosight/artifacts/` for local audit; do not commit `.corrosight/` to git.

## License

Apache-2.0 (see `LICENSE`).

## Acknowledgement

Strix is an independent open-source project and a trademark of its owners. CorroSight is **not affiliated** with Strix and does **not** reuse Strix code.

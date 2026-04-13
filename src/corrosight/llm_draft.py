from __future__ import annotations

import json
import os
from typing import Any


SYSTEM_PROMPT = """You are assisting an OSINT analyst. Output ONLY valid JSON with this shape:
{
  "report_title": string,
  "claims": [
    {
      "claim_id": string,
      "text": string,
      "ledger_refs": [string],
      "confidence": "low"|"medium"|"high"
    }
  ]
}

Rules:
- Every claim MUST include one or more ledger_refs that are EXACTLY from the provided allowed list.
- Never invent ledger_refs.
- If you cannot support a claim with allowed ledger_refs, omit that claim.
- Keep claims short and factual.
"""


def draft_claims_json(
    *,
    instruction: str,
    allowed_entry_ids: list[str],
    snippets: dict[str, str],
    model: str | None = None,
) -> dict[str, Any]:
    """Call OpenAI if OPENAI_API_KEY is set and openai package installed; else raise RuntimeError."""
    try:
        from openai import OpenAI
    except ImportError as e:  # pragma: no cover - optional dependency
        raise RuntimeError(
            "Optional dependency missing. Install with: pip install 'corrosight[openai]'"
        ) from e

    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError("OPENAI_API_KEY is not set")

    client = OpenAI(api_key=api_key)
    use_model = model or os.environ.get("CORROSIGHT_MODEL", "gpt-4o-mini")

    context = {
        "allowed_ledger_entry_ids": allowed_entry_ids,
        "snippets_by_entry_id": snippets,
        "instruction": instruction,
    }
    user = json.dumps(context, indent=2)

    resp = client.chat.completions.create(
        model=use_model,
        temperature=0.2,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user},
        ],
        response_format={"type": "json_object"},
    )
    content = resp.choices[0].message.content or "{}"
    return json.loads(content)

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from rich.console import Console
from rich.table import Table

from corrosight import __version__
from corrosight.claims import (
    load_claims_file,
    validate_claims,
    verification_score,
    write_claims_template,
)
from corrosight.export_md import export_markdown
from corrosight.fetch import fetch_url
from corrosight.ledger import ProvenanceLedger
from corrosight.pentest import (
    build_pentest_markdown,
    default_wordlist_lines,
    load_scope,
    probe_paths,
    save_scope,
)


def _project_dir() -> Path:
    return Path.cwd() / ".corrosight"


def cmd_init(_: argparse.Namespace) -> int:
    d = _project_dir()
    d.mkdir(parents=True, exist_ok=True)
    (d / "ledger.jsonl").write_text("", encoding="utf-8")
    Console().print(f"[green]Initialized[/green] {d}")
    return 0


def cmd_ingest(args: argparse.Namespace) -> int:
    """Record a local file as a ledger artifact (offline / air-gapped friendly)."""
    console = Console()
    base = Path(args.project) if args.project else _project_dir()
    ledger = ProvenanceLedger(base / "ledger.jsonl")
    src = Path(args.file).expanduser().resolve()
    body = src.read_bytes()
    if len(body) > args.max_bytes:
        body = body[: args.max_bytes]
    url = args.url or src.as_uri()
    entry = ledger.append_artifact(url=url, body=body, max_store_bytes=args.max_store_bytes)
    console.print("[bold]Ingested file into ledger[/bold]")
    console.print_json(
        data={
            "entry_id": entry.entry_id,
            "url": entry.url,
            "content_sha256": entry.content_sha256,
            "content_length": entry.content_length,
            "source_path": str(src),
        }
    )
    return 0


def cmd_fetch(args: argparse.Namespace) -> int:
    console = Console()
    base = Path(args.project) if args.project else _project_dir()
    ledger = ProvenanceLedger(base / "ledger.jsonl")
    res = fetch_url(args.url, timeout=args.timeout, max_bytes=args.max_bytes)
    if res.error and not res.body:
        console.print(f"[red]Fetch failed:[/red] {res.error}")
        return 2
    extra: dict[str, object] = {}
    if res.status_code is not None:
        extra["http_status"] = res.status_code
    if res.headers:
        extra["response_headers"] = res.headers
    if res.error:
        extra["fetch_error"] = res.error
    entry = ledger.append_artifact(url=res.url, body=res.body, extra_fields=extra or None)
    console.print("[bold]Recorded ledger entry[/bold]")
    console.print_json(
        data={
            "entry_id": entry.entry_id,
            "url": entry.url,
            "content_sha256": entry.content_sha256,
            "content_length": entry.content_length,
            "http_status": res.status_code,
            "fetch_error": res.error,
        }
    )
    return 0


def cmd_status(args: argparse.Namespace) -> int:
    base = Path(args.project) if args.project else _project_dir()
    ledger = ProvenanceLedger(base / "ledger.jsonl")
    ok, msg = ledger.verify_chain()
    rows = ledger.entries()
    console = Console()
    t = Table(title=f"CorroSight ledger ({len(rows)} rows)")
    t.add_column("entry_id", overflow="fold")
    t.add_column("url", overflow="fold")
    t.add_column("sha256", overflow="fold")
    for r in rows[-20:]:
        t.add_row(r.get("entry_id", ""), r.get("url", ""), r.get("content_sha256", ""))
    console.print(t)
    console.print(f"Chain: [bold]{'OK' if ok else 'BROKEN'}[/bold] — {msg}")
    return 0 if ok else 1


def cmd_verify(args: argparse.Namespace) -> int:
    base = Path(args.project) if args.project else _project_dir()
    ledger = ProvenanceLedger(base / "ledger.jsonl")
    idx = ledger.index_by_id()
    doc = load_claims_file(Path(args.claims))
    ok, issues = validate_claims(doc, idx)
    score = verification_score(doc, idx)
    console = Console()
    console.print(f"Verification score: [bold]{score:.2f}[/bold]")
    if ok:
        console.print("[green]All claims are ledger-backed.[/green]")
        return 0
    console.print("[red]Issues:[/red]")
    for i in issues:
        console.print(f"- {i}")
    return 1


def cmd_template(args: argparse.Namespace) -> int:
    p = Path(args.out)
    write_claims_template(p)
    Console().print(f"[green]Wrote[/green] {p}")
    return 0


def cmd_export(args: argparse.Namespace) -> int:
    base = Path(args.project) if args.project else _project_dir()
    ledger = ProvenanceLedger(base / "ledger.jsonl")
    chain_ok, chain_msg = ledger.verify_chain()
    doc = load_claims_file(Path(args.claims))
    ok, issues = validate_claims(doc, ledger.index_by_id())
    if not ok:
        Console().print("[red]Refusing export; fix claims first:[/red]")
        for i in issues:
            Console().print(f"- {i}")
        return 1
    score = verification_score(doc, ledger.index_by_id())
    outp = Path(args.out)
    export_markdown(
        out_path=outp,
        doc=doc,
        ledger_rows=ledger.entries(),
        chain_ok=chain_ok,
        chain_msg=chain_msg,
        score=score,
    )
    Console().print(f"[green]Wrote[/green] {outp}")
    return 0


def cmd_pentest_scope(args: argparse.Namespace) -> int:
    base = Path(args.project) if args.project else _project_dir()
    doc = save_scope(base, args.url)
    Console().print("[green]Saved pentest scope[/green]")
    Console().print_json(data=doc)
    return 0


def cmd_pentest_paths(args: argparse.Namespace) -> int:
    console = Console()
    base = Path(args.project) if args.project else _project_dir()
    ledger = ProvenanceLedger(base / "ledger.jsonl")
    sc = load_scope(base)
    base_url = str(sc["base_url"])
    if args.wordlist:
        paths = [
            ln.strip()
            for ln in Path(args.wordlist).read_text(encoding="utf-8").splitlines()
            if ln.strip() and not ln.strip().startswith("#")
        ]
        paths = [p if p.startswith("/") else "/" + p for p in paths]
    else:
        paths = default_wordlist_lines()

    if args.max_paths > 0:
        paths = paths[: args.max_paths]

    console.print(f"[bold]Probing[/bold] {len(paths)} paths against {base_url}")
    summaries = probe_paths(
        project_dir=base,
        ledger=ledger,
        base_url=base_url,
        paths=paths,
        timeout=args.timeout,
        max_bytes=args.max_bytes,
        delay_s=args.delay,
    )
    t = Table(title="Recorded probes")
    t.add_column("path")
    t.add_column("status")
    t.add_column("entry_id", overflow="fold")
    for s in summaries:
        t.add_row(s.get("path", ""), str(s.get("http_status", "")), s.get("entry_id", ""))
    console.print(t)
    console.print("[dim]Run `corrosight pentest report` to generate Markdown.[/dim]")
    return 0


def cmd_pentest_report(args: argparse.Namespace) -> int:
    base = Path(args.project) if args.project else _project_dir()
    ledger = ProvenanceLedger(base / "ledger.jsonl")
    md = build_pentest_markdown(project_dir=base, ledger_rows=ledger.entries())
    outp = Path(args.out)
    outp.write_text(md, encoding="utf-8")
    Console().print(f"[green]Wrote[/green] {outp}")
    return 0


def cmd_draft(args: argparse.Namespace) -> int:
    from corrosight.llm_draft import draft_claims_json

    base = Path(args.project) if args.project else _project_dir()
    ledger = ProvenanceLedger(base / "ledger.jsonl")
    rows = ledger.entries()
    if not rows:
        Console().print("[red]Ledger empty. Run corrosight fetch / ingest / pentest paths first.[/red]")
        return 2

    allowed = [r["entry_id"] for r in rows if "entry_id" in r]
    snippets: dict[str, str] = {}
    for r in rows[-args.max_snippets :]:
        eid = r["entry_id"]
        ap = Path(r["artifact_path"])
        raw = ap.read_bytes() if ap.exists() else b""
        text = raw.decode("utf-8", errors="replace")
        snippets[eid] = text[: args.snippet_chars]

    doc = draft_claims_json(
        instruction=args.instruction,
        allowed_entry_ids=allowed,
        snippets=snippets,
        model=args.model,
    )
    outp = Path(args.out)
    outp.write_text(json.dumps(doc, indent=2) + "\n", encoding="utf-8")
    Console().print(f"[green]Drafted[/green] {outp} (review + run corrosight verify)")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="corrosight",
        description="Evidence-first penetration testing assistant with a hash-chained Provenance Ledger.",
    )
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")

    sub = p.add_subparsers(dest="cmd", required=True)

    sp = sub.add_parser("init", help="Create .corrosight/ ledger in the current directory")
    sp.set_defaults(func=cmd_init)

    sp = sub.add_parser(
        "ingest",
        help="Record a local file as a ledger artifact (offline demo; no TLS required)",
    )
    sp.add_argument("--file", required=True, help="Path to a local file to hash and store")
    sp.add_argument(
        "--url",
        default="",
        help="Logical source URL/URI to store (defaults to file:// absolute URI)",
    )
    sp.add_argument("--max-bytes", type=int, default=1_000_000)
    sp.add_argument("--max-store-bytes", type=int, default=512_000)
    sp.add_argument("--project", type=str, default="")
    sp.set_defaults(func=cmd_ingest)

    sp = sub.add_parser("fetch", help="Fetch a URL and append a tamper-evident ledger row")
    sp.add_argument("url")
    sp.add_argument("--timeout", type=float, default=20.0)
    sp.add_argument("--max-bytes", type=int, default=1_000_000)
    sp.add_argument("--project", type=str, default="", help="Override project dir (default: ./.corrosight)")
    sp.set_defaults(func=cmd_fetch)

    sp = sub.add_parser("status", help="Show recent ledger rows and verify the hash chain")
    sp.add_argument("--project", type=str, default="")
    sp.set_defaults(func=cmd_status)

    sp = sub.add_parser("verify", help="Verify claims.json references only real ledger entry IDs")
    sp.add_argument("claims", help="Path to claims JSON")
    sp.add_argument("--project", type=str, default="")
    sp.set_defaults(func=cmd_verify)

    sp = sub.add_parser("template", help="Write a claims JSON template")
    sp.add_argument("--out", default="claims.template.json")
    sp.set_defaults(func=cmd_template)

    sp = sub.add_parser("export", help="Export verified claims + ledger table to Markdown")
    sp.add_argument("claims", help="Path to claims JSON")
    sp.add_argument("--out", default="report.md")
    sp.add_argument("--project", type=str, default="")
    sp.set_defaults(func=cmd_export)

    sp = sub.add_parser("draft", help="Optional: use OpenAI to draft claims JSON (requires OPENAI_API_KEY)")
    sp.add_argument("--instruction", required=True)
    sp.add_argument("--out", default="claims.draft.json")
    sp.add_argument("--model", default="")
    sp.add_argument("--snippet-chars", type=int, default=6000)
    sp.add_argument("--max-snippets", type=int, default=8)
    sp.add_argument("--project", type=str, default="")
    sp.set_defaults(func=cmd_draft)

    pt = sub.add_parser(
        "pentest",
        help="Authorized web recon + content discovery (every response is ledgered)",
    )
    pt_sub = pt.add_subparsers(dest="pentest_cmd", required=True)

    ps = pt_sub.add_parser("scope", help="Save an authorized target base URL for probing")
    ps.add_argument("--url", required=True, help="Example: https://sub.example.com")
    ps.add_argument("--project", type=str, default="")
    ps.set_defaults(func=cmd_pentest_scope)

    pp = pt_sub.add_parser("paths", help="GET common paths and record responses in the ledger")
    pp.add_argument(
        "--wordlist",
        default="",
        help="Path to newline-delimited paths (defaults to bundled list)",
    )
    pp.add_argument("--timeout", type=float, default=15.0)
    pp.add_argument("--max-bytes", type=int, default=750_000)
    pp.add_argument("--delay", type=float, default=0.0, help="Delay between requests (seconds)")
    pp.add_argument("--max-paths", type=int, default=0, help="Cap number of paths (0 = no cap)")
    pp.add_argument("--project", type=str, default="")
    pp.set_defaults(func=cmd_pentest_paths)

    pr = pt_sub.add_parser("report", help="Generate a Markdown triage report from pentest ledger rows")
    pr.add_argument("--out", default="pentest_report.md")
    pr.add_argument("--project", type=str, default="")
    pr.set_defaults(func=cmd_pentest_report)

    return p


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    raise SystemExit(args.func(args))


if __name__ == "__main__":  # pragma: no cover
    main()

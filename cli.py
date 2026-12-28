#!/usr/bin/env python3
"""MCPGuard v2.2 CLI & CI Gate (Local scan, GitHub repo scan, SARIF 2.1.0, Markdown export, Offline License)."""
import argparse
import json
import os
import sys

from license import LicenseStore
from scanner import MCPGuardDB, run_full_scan, scan_github_repo, scan_text, to_sarif

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
_ENV_DATA_DIR = os.environ.get("MCPGUARD_DATA_DIR", "").strip()
DEFAULT_DB = (
    os.path.join(_ENV_DATA_DIR, "mcpguard.db")
    if _ENV_DATA_DIR
    else os.path.join(os.path.expanduser("~"), ".mcpguard", "mcpguard.db")
)


def export_markdown(rep, out_path):
    s = rep["summary"]
    lines = [
        f"# MCPGuard Audit Report ({rep['scanned_at'][:19]})",
        "",
        f"- **Targets**: {s['targets_count']} | **Security Risks**: {s['security_findings']} | **Capabilities**: {s['capability_notes']} | **MCP Token Tax**: {s['mcp_schema_token_tax']:,} tok/turn",
        "",
        "| Target | Grade | Safety | Token Tax | Security Findings | Capabilities |",
        "|---|---|---:|---:|---|---|",
    ]
    for t in rep["targets"]:
        sec = "; ".join(f"[{f['severity']}] L{f['line']} {f['rule']}" for f in t["security_findings"]) or "Clean"
        cap = "; ".join(f"L{f['line']} {f['rule']}" for f in t["capability_notes"]) or "—"
        lines.append(f"| `{t['id']}` | {t['grade']} | {t['safety_score']}/100 | {t['token_tax']:,} | {sec} | {cap} |")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


def main(argv=None):
    p = argparse.ArgumentParser(description="MCPGuard v2.4 CLI: 3-Layer MCP & AI Skill Auditor (100% local, zero upload).")
    p.add_argument("--db", default=os.environ.get("MCPGUARD_DB", DEFAULT_DB), help="SQLite DB path")
    sub = p.add_subparsers(dest="cmd")

    ps = sub.add_parser("scan", help="Scan local MCP servers, configs, and skills")
    ps.add_argument("--fail-score", type=int, default=101, help="Exit 2 if max risk_score >= threshold")
    ps.add_argument("--json", action="store_true")
    ps.add_argument("--sarif", default=None, help="Write SARIF 2.1.0 output")
    ps.add_argument("--export-md", default=None, help="Write full line-by-line Markdown report")

    pr = sub.add_parser("scan-repo", help="Audit any public GitHub MCP/Skill repo")
    pr.add_argument("repo")
    pr.add_argument("--fail-score", type=int, default=50)

    pf = sub.add_parser("check-file", help="Audit a candidate MCP JSON/SKILL.md")
    pf.add_argument("file")
    pf.add_argument("--fail-score", type=int, default=50)

    pl = sub.add_parser("license", help="Activate or inspect offline Pro/Team license")
    pl.add_argument("--activate", default=None)

    raw_args = sys.argv[1:] if argv is None else list(argv)
    if not raw_args:
        raw_args = ["scan"]
    args = p.parse_args(raw_args)
    if not args.cmd:
        args.cmd = "scan"
        args.fail_score = 101
        args.json = False
        args.sarif = None
        args.export_md = None
    if args.cmd == "scan":
        rep = run_full_scan(args.db)
        if args.sarif:
            with open(args.sarif, "w", encoding="utf-8") as f:
                json.dump(to_sarif(rep), f, ensure_ascii=False, indent=2)
            print(f"SARIF written -> {args.sarif}")
        if args.export_md:
            export_markdown(rep, args.export_md)
            print(f"Markdown report exported -> {args.export_md}")
        if args.json:
            print(json.dumps(rep, ensure_ascii=False, indent=2))
        else:
            s = rep["summary"]
            print(f"# MCPGuard v2.4 Local Audit ({rep['rules_count']} rules | {rep['scanned_at'][:19]} | 100% local, zero upload)")
            print(f"- Targets: {s['targets_count']} | Security: {s['security_findings']} | Capabilities: {s['capability_notes']} | MCP Token Tax: {s['mcp_schema_token_tax']:,} tok/turn")
        if rep["summary"]["max_risk_score"] >= args.fail_score:
            sys.exit(2)

    elif args.cmd == "scan-repo":
        res = scan_github_repo(args.repo, db=MCPGuardDB(args.db))
        print(json.dumps(res, ensure_ascii=False, indent=2))
        if res.get("error") or res.get("risk_score", 0) >= args.fail_score:
            sys.exit(2)

    elif args.cmd == "check-file":
        with open(args.file, "r", encoding="utf-8") as f:
            txt = f.read()
        res = scan_text(os.path.basename(args.file), "Candidate File", args.file, txt)
        print(json.dumps(res, ensure_ascii=False, indent=2))
        if res["risk_score"] >= args.fail_score:
            sys.exit(2)

    elif args.cmd == "license":
        store = LicenseStore(args.db)
        if args.activate:
            res = store.activate(args.activate, provider="cli")
            print(json.dumps(res, ensure_ascii=False, indent=2))
            if not res.get("valid"):
                sys.exit(2)
        else:
            print(json.dumps(store.current_status(), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

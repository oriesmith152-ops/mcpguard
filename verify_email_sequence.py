#!/usr/bin/env python3
"""Trigger MCPGuard 3-email sequence self-test (Report, +48h, Day5) via Brevo HTTPS API.

Never pollutes real analytics (is_test=1, skips email_leads/utm_events) and never prints secrets.

Modes:
  1) Production Railway mode (recommended — uses Railway's BREVO_API_KEY via fail-closed admin endpoint):
     MCPGUARD_ADMIN_TOKEN="<your-railway-admin-token>" python3 verify_email_sequence.py --remote

  2) Direct local Brevo API mode (if BREVO_API_KEY is exported locally):
     BREVO_API_KEY="<your-brevo-key>" python3 verify_email_sequence.py --local
"""
from __future__ import annotations
import argparse
import json
import os
import sys
import tempfile
import urllib.error
import urllib.request

from mailer import EmailSequenceManager

DEFAULT_BASE = "https://mcpguard-production-1e3e7264.up.railway.app"
DEFAULT_SUPPORT_EMAIL = "oriesmith152@gmail.com"


def run_remote(base_url: str, admin_token: str, to_email: str, lang: str) -> dict:
    if not admin_token:
        raise RuntimeError("MCPGUARD_ADMIN_TOKEN is required for --remote (fail-closed)")
    payload = json.dumps({"to": to_email, "lang": lang}).encode("utf-8")
    req = urllib.request.Request(
        base_url.rstrip("/") + "/api/admin/test-email-sequence",
        data=payload,
        headers={
            "Authorization": f"Bearer {admin_token}",
            "Content-Type": "application/json",
            "User-Agent": "MCPGuard-EmailVerify/1.0",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return {"http_status": r.status, "response": json.loads(r.read().decode("utf-8"))}
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="ignore")
        return {"http_status": e.code, "error": body}


def run_local(to_email: str, lang: str) -> dict:
    if not os.environ.get("BREVO_API_KEY", "").strip():
        raise RuntimeError("BREVO_API_KEY is not set locally; use --remote with MCPGUARD_ADMIN_TOKEN on Railway")
    with tempfile.TemporaryDirectory(prefix="mcpguard_mail_verify_") as tmp:
        mgr = EmailSequenceManager(os.path.join(tmp, "mail_verify.db"))
        return mgr.send_sequence_self_test(to_email=to_email, lang=lang)


def main(argv=None):
    p = argparse.ArgumentParser(description="Verify MCPGuard 3-email sequence delivery via Brevo HTTPS API (zero real data pollution).")
    mode = p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--remote", action="store_true", help="Call Railway /api/admin/test-email-sequence with MCPGUARD_ADMIN_TOKEN")
    mode.add_argument("--local", action="store_true", help="Run locally using BREVO_API_KEY env var")
    p.add_argument("--base-url", default=DEFAULT_BASE)
    p.add_argument("--to", default=DEFAULT_SUPPORT_EMAIL)
    p.add_argument("--lang", choices=["zh", "en"], default="zh")
    args = p.parse_args(argv)

    if args.remote:
        tok = os.environ.get("MCPGUARD_ADMIN_TOKEN", "").strip()
        res = run_remote(args.base_url, tok, args.to, args.lang)
        ok = res.get("http_status") == 200 and bool((res.get("response") or {}).get("ok"))
    else:
        res = run_local(args.to, args.lang)
        ok = bool(res.get("ok"))
    print(json.dumps(res, ensure_ascii=False, indent=2))
    sys.exit(0 if ok else 2)


if __name__ == "__main__":
    main()

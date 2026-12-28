#!/usr/bin/env python3
"""Dodo Payments Live 5-Minute Cutover & Self-Check Tool for MCPGuard (+ optional ChronosMind).

Safely validates and synchronizes the 3 Dodo Live parameters without ever printing
or writing webhook secrets into any repository file or log:
  1. DODO_PRO_PRODUCT_ID       (Railway env var, format: pdt_...)
  2. DODO_PAYMENTS_WEBHOOK_KEY (Railway env var, format: whsec_...)
  3. pro_checkout_url          (checkout_config.json + optional Railway MCPGUARD_PRO_CHECKOUT_URL)

Usage:
  # 1) Dry-run validation (reads LIVE_* env vars or interactive hidden prompt):
  LIVE_PRO_CHECKOUT_URL="https://checkout.dodopayments.com/buy/pdt_..." \
  LIVE_DODO_PRODUCT_ID="pdt_..." \
  LIVE_DODO_WEBHOOK_SECRET="whsec_..." \
  python3 dodo_live_switch.py --dry-run

  # 2) Apply checkout URL update to checkout_config.json (never writes webhook secret to disk):
  python3 dodo_live_switch.py --apply

  # 3) Verify live Railway deployment after updating the 2 Railway env vars & pushing main:
  python3 dodo_live_switch.py --verify-live
"""
from __future__ import annotations
import argparse
import getpass
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.request

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_CONFIG_PATH = os.path.join(BASE_DIR, "checkout_config.json")
DEFAULT_LIVE_BASE = "https://mcpguard-production-1e3e7264.up.railway.app"


def mask_secret(val: str) -> str:
    s = (val or "").strip()
    if len(s) <= 10:
        return "***"
    return f"{s[:6]}***{s[-4:]}"


def validate_live_params(checkout_url: str, product_id: str, webhook_secret: str) -> list[str]:
    """Validate all 3 Dodo Live parameters and reject test-mode / placeholder values."""
    errors = []
    cu = (checkout_url or "").strip()
    pid = (product_id or "").strip()
    wh = (webhook_secret or "").strip()

    if not cu.startswith("https://"):
        errors.append("pro_checkout_url must start with https://")
    elif "test.checkout.dodopayments.com" in cu.lower() or "sandbox" in cu.lower():
        errors.append("pro_checkout_url points to Dodo TEST/sandbox checkout, not LIVE checkout")
    elif "[CHECKOUT_URL]" in cu or "[PRO_CHECKOUT_URL]" in cu:
        errors.append("pro_checkout_url is still a placeholder")

    if not pid or not re.match(r"^pdt_[A-Za-z0-9_-]{6,}$", pid):
        errors.append("DODO_PRO_PRODUCT_ID must match live Dodo product format (pdt_...)")

    if not wh or not wh.startswith("whsec_") or len(wh) < 16:
        errors.append("DODO_PAYMENTS_WEBHOOK_KEY must start with whsec_ and be at least 16 chars")

    return errors


def apply_checkout_url(config_path: str, pro_checkout_url: str, dry_run: bool = True) -> dict:
    with open(config_path, "r", encoding="utf-8") as f:
        cfg = json.load(f)
    old_url = cfg.get("pro_checkout_url", "")
    cfg["pro_checkout_url"] = pro_checkout_url.strip()
    if not dry_run:
        with open(config_path, "w", encoding="utf-8") as f:
            json.dump(cfg, f, ensure_ascii=False, indent=2)
            f.write("\n")
    return {"config_path": config_path, "old_url": old_url, "new_url": cfg["pro_checkout_url"], "dry_run": dry_run}


def verify_live_deployment(base_url: str = DEFAULT_LIVE_BASE, run_local_tests: bool = True) -> dict:
    """Self-check live Railway deployment + fail-closed Dodo webhook auth + checkout reachability."""
    base = base_url.rstrip("/")
    checks = {}
    ua = {"User-Agent": "MCPGuard-DodoLiveSwitch/1.0"}

    # 1. /api/health
    with urllib.request.urlopen(urllib.request.Request(f"{base}/api/health", headers=ua), timeout=15) as r:
        health = json.loads(r.read().decode("utf-8"))
        checks["health_ok"] = (r.status == 200 and bool(health.get("ok")))

    # 2. /api/config live checkout URL check
    with urllib.request.urlopen(urllib.request.Request(f"{base}/api/config", headers=ua), timeout=15) as r:
        cfg = json.loads(r.read().decode("utf-8"))
        pro_url = (cfg.get("pro_checkout_url") or "").strip()
        checks["pro_checkout_is_live_https"] = (
            pro_url.startswith("https://")
            and "test.checkout.dodopayments.com" not in pro_url.lower()
            and "[CHECKOUT_URL]" not in pro_url
        )
        checks["pro_checkout_url"] = pro_url

    # 3. Checkout URL reachable (if live URL configured)
    if checks["pro_checkout_is_live_https"]:
        try:
            with urllib.request.urlopen(urllib.request.Request(checks["pro_checkout_url"], headers=ua), timeout=15) as r:
                checks["checkout_http_status"] = r.status
        except urllib.error.HTTPError as e:
            checks["checkout_http_status"] = e.code
        except Exception as e:
            checks["checkout_http_status"] = f"ERR:{type(e).__name__}"
    else:
        checks["checkout_http_status"] = "SKIPPED_NOT_LIVE_YET"

    # 4. Unsigned POST /api/webhook/dodo MUST return 401 (proving DODO_PAYMENTS_WEBHOOK_KEY is set & fail-closed, NOT 503)
    req = urllib.request.Request(
        f"{base}/api/webhook/dodo",
        data=b"{}",
        headers={"Content-Type": "application/json", **ua},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            wh_code = r.status
    except urllib.error.HTTPError as e:
        wh_code = e.code
    checks["webhook_unsigned_status"] = wh_code
    checks["webhook_key_configured_fail_closed"] = (wh_code == 401)

    # 5. Optional local unit tests
    if run_local_tests:
        tp = os.path.join(BASE_DIR, "test_mcpguard.py")
        proc = subprocess.run([sys.executable, tp], capture_output=True, text=True)
        checks["unit_tests_passed"] = (proc.returncode == 0)

    checks["all_passed"] = (
        checks["health_ok"]
        and checks["pro_checkout_is_live_https"]
        and checks["webhook_key_configured_fail_closed"]
        and (checks.get("unit_tests_passed", True))
    )
    return checks


def main(argv=None):
    p = argparse.ArgumentParser(description="Dodo Payments Live 5-Minute Cutover & Self-Check Tool (zero secret logging).")
    p.add_argument("--config", default=DEFAULT_CONFIG_PATH, help="Path to checkout_config.json")
    p.add_argument("--apply", action="store_true", help="Write live pro_checkout_url to checkout_config.json (default is dry-run)")
    p.add_argument("--verify-live", action="store_true", help="Run live Railway self-check after Railway env vars & deploy are updated")
    p.add_argument("--base-url", default=DEFAULT_LIVE_BASE, help="Public Railway base URL for --verify-live")
    p.add_argument("--skip-tests", action="store_true", help="Skip local unit tests during --verify-live")
    args = p.parse_args(argv)

    if args.verify_live:
        res = verify_live_deployment(base_url=args.base_url, run_local_tests=not args.skip_tests)
        print(json.dumps(res, ensure_ascii=False, indent=2))
        sys.exit(0 if res["all_passed"] else 2)

    checkout_url = os.environ.get("LIVE_PRO_CHECKOUT_URL", "").strip()
    product_id = os.environ.get("LIVE_DODO_PRODUCT_ID", "").strip()
    webhook_secret = os.environ.get("LIVE_DODO_WEBHOOK_SECRET", "").strip()

    if not checkout_url and sys.stdin.isatty():
        checkout_url = input("1/3 Enter LIVE Dodo Pro Checkout URL (https://checkout.dodopayments.com/...): ").strip()
    if not product_id and sys.stdin.isatty():
        product_id = input("2/3 Enter LIVE Dodo Product ID (pdt_...): ").strip()
    if not webhook_secret and sys.stdin.isatty():
        webhook_secret = getpass.getpass("3/3 Enter LIVE Dodo Webhook Key (whsec_..., hidden): ").strip()

    errs = validate_live_params(checkout_url, product_id, webhook_secret)
    if errs:
        print(json.dumps({"ok": False, "errors": errs}, ensure_ascii=False, indent=2))
        sys.exit(2)

    upd = apply_checkout_url(args.config, checkout_url, dry_run=not args.apply)
    summary = {
        "ok": True,
        "mode": "APPLIED" if args.apply else "DRY_RUN",
        "checkout_config_update": upd,
        "railway_variables_to_update": {
            "DODO_PRO_PRODUCT_ID": product_id,
            "DODO_PAYMENTS_WEBHOOK_KEY": mask_secret(webhook_secret) + " (paste full secret directly in Railway Variables UI; NEVER commit)",
            "MCPGUARD_PRO_CHECKOUT_URL": checkout_url,
        },
        "next_steps": [
            "1. In Railway -> mcpguard -> Variables, update DODO_PRO_PRODUCT_ID, DODO_PAYMENTS_WEBHOOK_KEY, and MCPGUARD_PRO_CHECKOUT_URL.",
            "2. Run `python3 test_mcpguard.py` and push checkout_config.json to main.",
            "3. Run `python3 dodo_live_switch.py --verify-live` to confirm HTTP 200 /api/config + HTTP 401 fail-closed webhook.",
            "4. Complete 1 real small-amount/live order and verify Ed25519 license email via Brevo + offline `mcpguard license --activate`.",
        ],
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

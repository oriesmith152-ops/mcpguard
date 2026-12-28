#!/usr/bin/env python3
"""Dual-Site Production Health Monitor & Brevo HTTPS Email Alerting.

Checks both production endpoints:
  - MCPGuard:    https://mcpguard-production-1e3e7264.up.railway.app/api/health
  - ChronosMind: https://chronosmind-production.up.railway.app/api/health

Alerting behavior:
- Retries once after a brief backoff to filter transient single-packet blips.
- Deduplicates alerts via local JSON state file (alerts on UP -> DOWN, repeats only after
  cooldown minutes, and sends a RECOVERY email on DOWN -> UP).
- Sends alert emails via Brevo HTTPS API (`BREVO_API_KEY` env var) to `ALERT_EMAIL`
  (default: `oriesmith152@gmail.com`). NEVER prints or logs secrets.
"""
from __future__ import annotations
import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone

from mailer import DEFAULT_SENDER_EMAIL, _sanitize_err, _send_via_brevo_api

DEFAULT_TARGETS = [
    {"name": "MCPGuard", "url": "https://mcpguard-production-1e3e7264.up.railway.app/api/health"},
    {"name": "ChronosMind", "url": "https://chronosmind-production.up.railway.app/api/health"},
]


def check_endpoint(name: str, url: str, timeout: int = 12, retries: int = 1, retry_delay: float = 2.0) -> dict:
    last_err = ""
    http_code = 0
    for attempt in range(retries + 1):
        t0 = time.perf_counter()
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "MCPGuard-HealthMonitor/1.0"})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                http_code = int(getattr(r, "status", 200))
                body = r.read().decode("utf-8", errors="ignore")
                latency_ms = round((time.perf_counter() - t0) * 1000.0, 1)
                data = json.loads(body) if body.strip() else {}
                if http_code == 200 and data.get("ok") is True:
                    return {"name": name, "url": url, "ok": True, "http_status": http_code, "latency_ms": latency_ms, "error": ""}
                last_err = f"Unexpected health payload: status={http_code}, ok={data.get('ok')}"
        except urllib.error.HTTPError as e:
            http_code = e.code
            last_err = f"HTTPError:{e.code}"
        except Exception as e:
            last_err = _sanitize_err(e)
        if attempt < retries and retry_delay > 0:
            time.sleep(retry_delay)
    return {"name": name, "url": url, "ok": False, "http_status": http_code, "latency_ms": 0.0, "error": last_err}


def _load_state(path: str | None) -> dict:
    if not path or not os.path.isfile(path):
        return {}
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def _save_state(path: str | None, state: dict):
    if not path:
        return
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)


def run_health_check(
    targets: list[dict] | None = None,
    state_path: str | None = None,
    alert_email: str | None = None,
    cooldown_minutes: int = 60,
    dry_run: bool = False,
    simulate_down: str | None = None,
    retries: int = 1,
    retry_delay: float = 2.0,
) -> dict:
    targets = targets or DEFAULT_TARGETS
    to_email = (alert_email or os.environ.get("ALERT_EMAIL") or DEFAULT_SENDER_EMAIL).strip()
    sender_email = (os.environ.get("SMTP_FROM") or DEFAULT_SENDER_EMAIL).strip()
    brevo_key = os.environ.get("BREVO_API_KEY", "").strip()
    now_ts = int(time.time())
    now_iso = datetime.now(timezone.utc).isoformat()[:19] + "Z"

    state = _load_state(state_path)
    results = []
    alerts_to_send = []
    recoveries_to_send = []

    for tgt in targets:
        if simulate_down and simulate_down.lower() in (tgt["name"].lower(), "all"):
            res = {"name": tgt["name"], "url": tgt["url"], "ok": False, "http_status": 503, "latency_ms": 0.0, "error": "Simulated downtime"}
        else:
            res = check_endpoint(tgt["name"], tgt["url"], retries=retries, retry_delay=retry_delay)
        results.append(res)

        prev = state.get(tgt["name"], {"status": "up", "last_alert_ts": 0})
        if not res["ok"]:
            should_alert = (prev.get("status") != "down") or ((now_ts - int(prev.get("last_alert_ts", 0))) >= cooldown_minutes * 60)
            if should_alert:
                alerts_to_send.append(res)
                prev["last_alert_ts"] = now_ts
            prev["status"] = "down"
            prev["last_error"] = res["error"]
        else:
            if prev.get("status") == "down":
                recoveries_to_send.append(res)
            prev["status"] = "up"
            prev["last_error"] = ""
        prev["checked_at"] = now_iso
        state[tgt["name"]] = prev

    _save_state(state_path, state)

    notifications = []
    for kind, items in (("ALERT", alerts_to_send), ("RECOVERY", recoveries_to_send)):
        if not items:
            continue
        names = ", ".join(x["name"] for x in items)
        if kind == "ALERT":
            subject = f"[ALERT] Service Health Check Failed: {names}"
            body_lines = [
                f"Health check alert detected at {now_iso}:",
                "",
                *[f"- {x['name']} ({x['url']}): DOWN | status={x['http_status']} | error={x['error']}" for x in items],
                "",
                "Please inspect Railway service logs and recent deployments.",
            ]
        else:
            subject = f"[RECOVERY] Service Restored: {names}"
            body_lines = [
                f"Service recovery confirmed at {now_iso}:",
                "",
                *[f"- {x['name']} ({x['url']}): UP | HTTP {x['http_status']} | {x['latency_ms']} ms" for x in items],
            ]
        body = "\n".join(body_lines)
        if dry_run or not brevo_key:
            notifications.append({"kind": kind, "to": to_email, "subject": subject, "sent": False, "channel": "dry_run" if dry_run else "no_brevo_key"})
        else:
            try:
                code = _send_via_brevo_api(brevo_key, sender_email, to_email, subject, body)
                notifications.append({"kind": kind, "to": to_email, "subject": subject, "sent": True, "channel": "brevo_api", "http_status": code})
            except Exception as e:
                notifications.append({"kind": kind, "to": to_email, "subject": subject, "sent": False, "channel": "brevo_api", "error": _sanitize_err(e)})

    all_ok = all(r["ok"] for r in results)
    return {
        "checked_at": now_iso,
        "all_ok": all_ok,
        "results": results,
        "notifications": notifications,
    }


def main(argv=None):
    p = argparse.ArgumentParser(description="Check MCPGuard + ChronosMind /api/health and send Brevo email alerts on downtime.")
    p.add_argument("--state", default=None, help="Optional JSON state path for alert deduplication/cooldown")
    p.add_argument("--alert-email", default=None)
    p.add_argument("--cooldown-minutes", type=int, default=60)
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--simulate-down", default=None, help="Simulate downtime for a target name (e.g. ChronosMind or all)")
    args = p.parse_args(argv)

    rep = run_health_check(
        state_path=args.state,
        alert_email=args.alert_email,
        cooldown_minutes=args.cooldown_minutes,
        dry_run=args.dry_run,
        simulate_down=args.simulate_down,
    )
    print(json.dumps(rep, ensure_ascii=False, indent=2))
    sys.exit(0 if rep["all_ok"] else 2)


if __name__ == "__main__":
    main()

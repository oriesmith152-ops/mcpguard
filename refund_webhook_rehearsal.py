#!/usr/bin/env python3
"""MCPGuard Refund Webhook End-to-End Rehearsal (Test Mode, Isolated Temp DB, Zero Real Data Pollution).

Exercises the full Dodo Payments Standard Webhooks lifecycle against a live local HTTP server:
  1. Signed test `payment.succeeded` -> HTTP 200, order status='paid', Ed25519 license issued & activates cleanly.
  2. Signed test `refund.succeeded`  -> HTTP 200, order status='refunded', refund_id recorded, License revoked
     in LicenseStore, active license deactivated, and re-activation rejected with `revoked=True`.
  3. Idempotent replay of the exact same `refund.succeeded` webhook -> HTTP 200 `duplicate=True`, refund count unchanged.
  4. Real analytics isolation -> `utm_daily_dashboard(include_test=False)` has 0 orders and 0 refunds,
     while `include_test=True` shows 1 test paid order and 1 test refund.
"""
from __future__ import annotations
import base64
import hashlib
import hmac
import json
import os
import secrets
import tempfile
import threading
import time
import urllib.request
from http.server import ThreadingHTTPServer

from dodo_webhook import DodoWebhookStore
from license import LicenseStore, ed25519_public_key
from scanner import MCPGuardDB
import server


def _sign_standard_webhook(secret_str: str, webhook_id: str, ts_str: str, raw_body: bytes) -> str:
    raw_key = secret_str[len("whsec_"):] if secret_str.startswith("whsec_") else secret_str
    pad = "=" * (-len(raw_key) % 4)
    key_bytes = base64.b64decode(raw_key + pad)
    msg = f"{webhook_id}.{ts_str}.".encode("utf-8") + raw_body
    sig = base64.b64encode(hmac.new(key_bytes, msg, hashlib.sha256).digest()).decode("ascii")
    return f"v1,{sig}"


def run_refund_rehearsal() -> dict:
    # Ephemeral test-only cryptographic material (never production keys)
    test_seed = secrets.token_bytes(32)
    test_sk_hex = test_seed.hex()
    test_pk_hex = ed25519_public_key(test_seed).hex()
    test_wh_secret = "whsec_" + base64.b64encode(secrets.token_bytes(24)).decode("ascii")
    test_pid = "pdt_rehearsal_pro_test"
    payment_id = f"pay_test_rehearsal_{secrets.token_hex(4)}"
    refund_id = f"ref_test_rehearsal_{secrets.token_hex(4)}"

    with tempfile.TemporaryDirectory(prefix="mcpguard_refund_rehearsal_") as tmp:
        dbp = os.path.join(tmp, "rehearsal.db")
        orig_db = server.DB_PATH
        orig_err = server.ERROR_LOG_PATH
        orig_env = {k: os.environ.get(k) for k in ("MCPGUARD_LICENSE_PRIVATE_KEY", "DODO_PAYMENTS_WEBHOOK_KEY", "DODO_PRO_PRODUCT_ID", "BREVO_API_KEY", "SMTP_ENABLED")}

        os.environ["MCPGUARD_LICENSE_PRIVATE_KEY"] = test_sk_hex
        os.environ["DODO_PAYMENTS_WEBHOOK_KEY"] = test_wh_secret
        os.environ["DODO_PRO_PRODUCT_ID"] = test_pid
        os.environ.pop("BREVO_API_KEY", None)
        os.environ.pop("SMTP_ENABLED", None)

        server.DB_PATH = dbp
        server.ERROR_LOG_PATH = os.path.join(tmp, "errors.log")
        httpd = ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
        port = httpd.server_address[1]
        t = threading.Thread(target=httpd.serve_forever, daemon=True)
        t.start()
        try:
            url = f"http://127.0.0.1:{port}/api/webhook/dodo"

            def send_signed(wh_id: str, event_obj: dict):
                raw = json.dumps(event_obj, separators=(",", ":")).encode("utf-8")
                ts_str = str(int(time.time()))
                sig = _sign_standard_webhook(test_wh_secret, wh_id, ts_str, raw)
                req = urllib.request.Request(
                    url,
                    data=raw,
                    headers={
                        "Content-Type": "application/json",
                        "webhook-id": wh_id,
                        "webhook-timestamp": ts_str,
                        "webhook-signature": sig,
                    },
                    method="POST",
                )
                with urllib.request.urlopen(req, timeout=10) as r:
                    return r.status, json.loads(r.read().decode("utf-8"))

            # 1. Signed test payment.succeeded
            pay_code, pay_resp = send_signed(
                "msg_rehearsal_pay_1",
                {
                    "type": "payment.succeeded",
                    "data": {
                        "payment_id": payment_id,
                        "status": "succeeded",
                        "currency": "USD",
                        "total_amount": 2900,
                        "test_mode": True,
                        "customer": {"email": "rehearsal-buyer@example.com"},
                        "product_cart": [{"product_id": test_pid, "quantity": 1}],
                        "metadata": {"utm_source": "hn", "is_test": "1"},
                    },
                },
            )
            order_after_pay = DodoWebhookStore(dbp).get_order(payment_id)
            lic_key = order_after_pay["license_key"]

            # Activate issued Ed25519 license locally using ephemeral test pubkey
            lstore = LicenseStore(dbp)
            act_before = lstore.activate(lic_key, provider="dodo_test", public_key_hex=test_pk_hex)
            status_before = lstore.current_status(public_key_hex=test_pk_hex)

            # 2. Signed test refund.succeeded
            ref_code, ref_resp = send_signed(
                "msg_rehearsal_ref_1",
                {
                    "type": "refund.succeeded",
                    "data": {
                        "payment_id": payment_id,
                        "refund_id": refund_id,
                        "test_mode": True,
                        "metadata": {"utm_source": "hn", "is_test": "1"},
                    },
                },
            )
            order_after_ref = DodoWebhookStore(dbp).get_order(payment_id)
            rev_state = lstore.is_revoked(lic_key, public_key_hex=test_pk_hex)
            status_after = lstore.current_status(public_key_hex=test_pk_hex)
            reactivate_attempt = lstore.activate(lic_key, provider="retry_after_refund", public_key_hex=test_pk_hex)

            # 3. Duplicate replay of same refund webhook
            dup_code, dup_resp = send_signed(
                "msg_rehearsal_ref_1",
                {
                    "type": "refund.succeeded",
                    "data": {
                        "payment_id": payment_id,
                        "refund_id": refund_id,
                        "test_mode": True,
                        "metadata": {"utm_source": "hn", "is_test": "1"},
                    },
                },
            )

            # 4. Verify zero pollution of real stats
            db = MCPGuardDB(dbp)
            real_dash = db.utm_daily_dashboard(include_test=False)
            test_dash = db.utm_daily_dashboard(include_test=True)

            checks = {
                "payment_http_200": pay_code == 200 and pay_resp.get("ok") is True,
                "order_status_paid_before_refund": order_after_pay["status"] == "paid",
                "license_active_before_refund": act_before.get("valid") is True and status_before.get("active") is True,
                "refund_http_200": ref_code == 200 and ref_resp.get("refunded") is True and ref_resp.get("license_revoked") is True,
                "order_status_refunded": order_after_ref["status"] == "refunded" and order_after_ref["refund_id"] == refund_id,
                "license_revoked_in_store": rev_state.get("revoked") is True and rev_state.get("refund_id") == refund_id,
                "active_license_deactivated": status_after.get("active") is False,
                "reactivation_blocked": reactivate_attempt.get("valid") is False and reactivate_attempt.get("revoked") is True,
                "duplicate_refund_idempotent": dup_code == 200 and dup_resp.get("duplicate") is True,
                "real_analytics_zero_pollution": real_dash["totals"]["paid_orders"] == 0 and real_dash["totals"]["refunds"] == 0,
                "test_analytics_recorded_once": test_dash["totals"]["paid_orders"] == 1 and test_dash["totals"]["refunds"] == 1,
            }
            return {
                "ok": all(checks.values()),
                "mode": "test_rehearsal_isolated_db",
                "payment_id": payment_id,
                "refund_id": refund_id,
                "checks": checks,
            }
        finally:
            httpd.shutdown()
            httpd.server_close()
            server.DB_PATH = orig_db
            server.ERROR_LOG_PATH = orig_err
            for k, v in orig_env.items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v


if __name__ == "__main__":
    res = run_refund_rehearsal()
    print(json.dumps(res, ensure_ascii=False, indent=2))
    raise SystemExit(0 if res["ok"] else 2)

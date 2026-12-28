#!/usr/bin/env python3
"""Dodo Payments Standard Webhooks Verifier & Idempotent Fulfillment/Refund Processor (stdlib-only).

Follows Dodo Payments / Standard Webhooks specification:
- Headers: `webhook-id`, `webhook-timestamp`, `webhook-signature`
- Signing key env var: `DODO_PAYMENTS_WEBHOOK_KEY` (whsec_<base64>)
- Signed message: `<webhook-id>.<webhook-timestamp>.<raw_body>`
- Signature format: space-separated `v1,<base64(HMAC-SHA256(key, msg))>`
- Replay protection: ±300s timestamp tolerance
- Handles `payment.succeeded` (idempotent, verifies product/amount/currency, issues Ed25519 MCPG-PRO key, queues delivery email)
  and `refund.succeeded` (idempotent, records refund & revokes order license).
"""
import base64
import hashlib
import hmac
import json
import os
import sqlite3
import time
from datetime import datetime, timezone

from license import LicenseStore, issue_license_key
from mailer import EmailSequenceManager
from scanner import MCPGuardDB

REPLAY_TOLERANCE_SECONDS = 300


def _decode_webhook_key(secret: str) -> bytes:
    s = (secret or "").strip()
    if not s:
        raise RuntimeError("DODO_PAYMENTS_WEBHOOK_KEY is not configured (fail-closed)")
    if s.startswith("whsec_"):
        s = s[len("whsec_"):]
    pad = "=" * (-len(s) % 4)
    return base64.b64decode(s + pad)


def verify_standard_webhook(raw_body: bytes, headers: dict, secret: str = None, now_ts: int = None) -> dict:
    """Verify Dodo Payments Standard Webhooks signature on raw request bytes."""
    key_str = secret if secret is not None else os.environ.get("DODO_PAYMENTS_WEBHOOK_KEY", "")
    key_bytes = _decode_webhook_key(key_str)

    # Case-insensitive header lookup
    hdr = {k.lower(): v.strip() for k, v in headers.items()}
    wh_id = hdr.get("webhook-id", "")
    wh_ts = hdr.get("webhook-timestamp", "")
    wh_sig = hdr.get("webhook-signature", "")
    if not wh_id or not wh_ts or not wh_sig:
        raise ValueError("Missing required Standard Webhooks headers (webhook-id/timestamp/signature)")

    try:
        ts_int = int(wh_ts)
    except ValueError as e:
        raise ValueError("Invalid webhook-timestamp") from e

    cur_ts = int(now_ts if now_ts is not None else time.time())
    if abs(cur_ts - ts_int) > REPLAY_TOLERANCE_SECONDS:
        raise ValueError("Webhook timestamp outside replay tolerance window")

    body_str = raw_body.decode("utf-8")
    signed_content = f"{wh_id}.{wh_ts}.{body_str}".encode("utf-8")
    expected_b64 = base64.b64encode(hmac.new(key_bytes, signed_content, hashlib.sha256).digest()).decode("ascii")

    matched = False
    for token in wh_sig.split():
        if "," not in token:
            continue
        ver, sig_val = token.split(",", 1)
        if ver == "v1" and hmac.compare_digest(sig_val, expected_b64):
            matched = True
            break
    if not matched:
        raise ValueError("Webhook signature mismatch")

    return {"webhook_id": wh_id, "timestamp": ts_int, "event": json.loads(body_str)}


def sign_standard_webhook(raw_body: bytes, webhook_id: str, timestamp: int, secret: str) -> dict:
    """Helper used in tests to produce spec-compliant Standard Webhooks headers."""
    key_bytes = _decode_webhook_key(secret)
    signed_content = f"{webhook_id}.{timestamp}.{raw_body.decode('utf-8')}".encode("utf-8")
    sig_b64 = base64.b64encode(hmac.new(key_bytes, signed_content, hashlib.sha256).digest()).decode("ascii")
    return {
        "webhook-id": webhook_id,
        "webhook-timestamp": str(timestamp),
        "webhook-signature": f"v1,{sig_b64}",
    }


class DodoWebhookStore:
    def __init__(self, db_path: str):
        os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)
        self.db_path = db_path
        with sqlite3.connect(self.db_path) as c:
            c.execute("""
                CREATE TABLE IF NOT EXISTS dodo_webhook_events (
                    webhook_id TEXT PRIMARY KEY,
                    event_type TEXT NOT NULL,
                    payment_id TEXT DEFAULT '',
                    outcome TEXT NOT NULL,
                    processed_at TEXT NOT NULL
                )
            """)
            c.execute("""
                CREATE TABLE IF NOT EXISTS dodo_orders (
                    payment_id TEXT PRIMARY KEY,
                    webhook_id TEXT NOT NULL,
                    customer_email TEXT NOT NULL,
                    product_id TEXT NOT NULL,
                    tier TEXT NOT NULL,
                    total_amount_minor INTEGER NOT NULL,
                    currency TEXT NOT NULL,
                    license_key TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'paid',
                    refund_id TEXT DEFAULT '',
                    refunded_at TEXT DEFAULT '',
                    created_at TEXT NOT NULL
                )
            """)

    def already_processed(self, webhook_id: str) -> bool:
        with sqlite3.connect(self.db_path) as c:
            return c.execute("SELECT 1 FROM dodo_webhook_events WHERE webhook_id=?", (webhook_id,)).fetchone() is not None

    def record_event(self, webhook_id: str, event_type: str, payment_id: str, outcome: str):
        now = datetime.now(timezone.utc).isoformat()
        with sqlite3.connect(self.db_path) as c:
            c.execute(
                "INSERT OR IGNORE INTO dodo_webhook_events (webhook_id, event_type, payment_id, outcome, processed_at) VALUES (?, ?, ?, ?, ?)",
                (webhook_id, event_type, payment_id or "", outcome, now),
            )

    def get_order(self, payment_id: str):
        with sqlite3.connect(self.db_path) as c:
            row = c.execute(
                "SELECT payment_id, customer_email, product_id, tier, total_amount_minor, currency, license_key, status, refund_id FROM dodo_orders WHERE payment_id=?",
                (payment_id,),
            ).fetchone()
        if not row:
            return None
        return {
            "payment_id": row[0], "customer_email": row[1], "product_id": row[2], "tier": row[3],
            "total_amount_minor": row[4], "currency": row[5], "license_key": row[6], "status": row[7], "refund_id": row[8],
        }

    def save_order(self, payment_id, webhook_id, email, product_id, tier, amount_minor, currency, license_key):
        now = datetime.now(timezone.utc).isoformat()
        with sqlite3.connect(self.db_path) as c:
            c.execute(
                """INSERT OR IGNORE INTO dodo_orders
                   (payment_id, webhook_id, customer_email, product_id, tier, total_amount_minor, currency, license_key, status, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'paid', ?)""",
                (payment_id, webhook_id, email, product_id, tier, int(amount_minor), currency, license_key, now),
            )

    def mark_refunded(self, payment_id: str, refund_id: str = ""):
        now = datetime.now(timezone.utc).isoformat()
        with sqlite3.connect(self.db_path) as c:
            c.execute(
                "UPDATE dodo_orders SET status='refunded', refund_id=?, refunded_at=? WHERE payment_id=?",
                (refund_id or "", now, payment_id),
            )


def process_dodo_event(db_path: str, webhook_id: str, event: dict, support_email: str = "oriesmith152@gmail.com") -> tuple:
    """Idempotently handle Dodo Payments `payment.succeeded` and `refund.succeeded` events."""
    store = DodoWebhookStore(db_path)
    ev_type = (event.get("type") or "").strip()
    data = event.get("data") or {}
    payment_id = (data.get("payment_id") or "").strip()

    if store.already_processed(webhook_id):
        return 200, {"ok": True, "duplicate": True, "webhook_id": webhook_id}

    if ev_type == "payment.succeeded":
        if not payment_id:
            return 400, {"error": "Missing data.payment_id"}
        existing = store.get_order(payment_id)
        if existing:
            store.record_event(webhook_id, ev_type, payment_id, "duplicate_payment_id")
            return 200, {"ok": True, "duplicate": True, "payment_id": payment_id}

        status = (data.get("status") or "succeeded").lower()
        if status != "succeeded":
            return 422, {"error": f"Unexpected payment status: {status}"}

        currency = (data.get("currency") or "").upper()
        allowed_currencies = {c.strip().upper() for c in os.environ.get("DODO_ALLOWED_CURRENCIES", "USD").split(",") if c.strip()}
        if currency not in allowed_currencies:
            return 422, {"error": f"Unsupported currency: {currency}"}

        total_amount = int(data.get("total_amount") or 0)
        min_cents = int(os.environ.get("DODO_PRO_MIN_AMOUNT_CENTS", "2900"))
        if total_amount < min_cents:
            return 422, {"error": f"Amount {total_amount} below minimum {min_cents} ({currency})"}

        cart = data.get("product_cart") or []
        product_ids = [item.get("product_id", "") for item in cart if isinstance(item, dict) and item.get("product_id")]
        expected_pro_pid = os.environ.get("DODO_PRO_PRODUCT_ID", "").strip()
        expected_team_pid = os.environ.get("DODO_TEAM_PRODUCT_ID", "").strip()

        tier = "PRO"
        matched_pid = product_ids[0] if product_ids else "unspecified"
        if expected_pro_pid or expected_team_pid:
            if expected_team_pid and expected_team_pid in product_ids:
                tier = "TEAM"
                matched_pid = expected_team_pid
            elif expected_pro_pid and expected_pro_pid in product_ids:
                tier = "PRO"
                matched_pid = expected_pro_pid
            else:
                return 422, {"error": f"Product ID mismatch: got {product_ids}"}

        customer = data.get("customer") or {}
        billing = data.get("billing") or {}
        email = (customer.get("email") or billing.get("email") or data.get("customer_email") or "").strip().lower()
        if not email:
            return 400, {"error": "Missing customer email in payment payload"}

        metadata = data.get("metadata") or {}
        utm_source = str(metadata.get("utm_source") or "direct")
        is_test = bool(data.get("test_mode") or metadata.get("is_test") in (True, "true", "1"))

        # Issue Ed25519 asymmetric offline license key (zero PII in token, fail-closed if private key missing)
        license_key = issue_license_key(tier)
        store.save_order(payment_id, webhook_id, email, matched_pid, tier, total_amount, currency, license_key)
        store.record_event(webhook_id, ev_type, payment_id, "fulfilled")

        # Cancel pending unpaid follow-up emails and queue Pro delivery email (failure stays observable & retryable)
        mailer = EmailSequenceManager(db_path)
        mailer.mark_paid(email, tier=tier, is_test=is_test)
        delivery = mailer.enqueue_license_delivery(email, tier, license_key, support_email=support_email, is_test=is_test)

        # Log UTM payment conversion
        usd_val = round(total_amount / 100.0, 2) if currency == "USD" else 0.0
        cny_val = round(total_amount / 100.0, 2) if currency == "CNY" else 0.0
        MCPGuardDB(db_path).log_utm_event(
            "payment", utm_source, f"dodo:{tier}:{payment_id}",
            user_key=email, amount_usd=usd_val, amount_cny=cny_val, is_test=is_test,
        )
        return 200, {"ok": True, "event": ev_type, "payment_id": payment_id, "tier": tier, "email_dispatch": delivery["dispatch"]}

    if ev_type in ("refund.succeeded", "payment.refunded"):
        refund_id = str(data.get("refund_id") or "")
        metadata = data.get("metadata") or {}
        is_test = bool(data.get("test_mode") or metadata.get("is_test") in (True, "true", "1"))
        order = store.get_order(payment_id) if payment_id else None
        license_revoked = False
        if order:
            store.mark_refunded(payment_id, refund_id=refund_id)
            rev = LicenseStore(db_path).revoke(order["license_key"], reason="refund", refund_id=refund_id)
            license_revoked = bool(rev.get("revoked"))
            MCPGuardDB(db_path).log_utm_event(
                "refund",
                str(metadata.get("utm_source") or "direct"),
                f"dodo:{payment_id}:{refund_id}",
                user_key=order["customer_email"],
                is_test=is_test,
            )
        store.record_event(webhook_id, ev_type, payment_id, "refund_recorded" if order else "refund_no_local_order")
        return 200, {
            "ok": True,
            "event": ev_type,
            "payment_id": payment_id,
            "refund_id": refund_id,
            "refunded": bool(order),
            "license_revoked": license_revoked,
            "is_test": is_test,
        }

    # Acknowledge unhandled Dodo events gracefully (200 OK per Standard Webhooks best practices)
    store.record_event(webhook_id, ev_type or "unknown", payment_id, "ignored")
    return 200, {"ok": True, "ignored": True, "event": ev_type}

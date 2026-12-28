#!/usr/bin/env python3
"""MCPGuard Commercial License Engine (HMAC-SHA256 signed offline/online keys + LemonSqueezy/Creem webhook)."""
import base64
import hashlib
import hmac
import json
import os
import secrets
import sqlite3
from datetime import datetime, timezone

_DATA_DIR = os.environ.get("MCPGUARD_DATA_DIR", os.path.join(os.path.dirname(os.path.abspath(__file__)), "data"))
_DEV_SECRET_FILE = os.path.join(_DATA_DIR, ".local_dev_secret")


def get_signing_secret() -> str:
    env_val = os.environ.get("MCPGUARD_LICENSE_SECRET", "").strip()
    if env_val:
        return env_val
    os.makedirs(os.path.dirname(_DEV_SECRET_FILE), exist_ok=True)
    if os.path.isfile(_DEV_SECRET_FILE):
        with open(_DEV_SECRET_FILE, "r", encoding="utf-8") as f:
            return f.read().strip()
    generated = secrets.token_hex(32)
    fd = os.open(_DEV_SECRET_FILE, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(generated)
    return generated


def _b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).decode("ascii").rstrip("=")


def _unb64(s: str) -> bytes:
    pad = "=" * (-len(s) % 4)
    return base64.urlsafe_b64decode(s + pad)


def issue_license_key(tier: str, email: str, expires: str = "lifetime", secret: str = None) -> str:
    secret = secret or get_signing_secret()
    tier = tier.upper()
    assert tier in ("PRO", "TEAM"), "tier must be PRO or TEAM"
    payload = json.dumps({"t": tier, "e": email.strip().lower(), "x": expires}, separators=(",", ":")).encode("utf-8")
    sig = hmac.new(secret.encode("utf-8"), payload, hashlib.sha256).digest()[:12]
    return f"MCPG-{tier}-{_b64(payload)}.{_b64(sig)}"


def verify_license_key(key: str, secret: str = None) -> dict:
    try:
        secret = secret or get_signing_secret()
        key = (key or "").strip()
        if not key.startswith("MCPG-") or "." not in key:
            return {"valid": False, "error": "Invalid key format"}
        prefix, sig_b64 = key.rsplit(".", 1)
        parts = prefix.split("-", 2)
        if len(parts) != 3:
            return {"valid": False, "error": "Malformed key prefix"}
        payload = _unb64(parts[2])
        expected_sig = hmac.new(secret.encode("utf-8"), payload, hashlib.sha256).digest()[:12]
        if not hmac.compare_digest(_b64(expected_sig), sig_b64):
            return {"valid": False, "error": "Signature verification failed"}
        data = json.loads(payload.decode("utf-8"))
        exp = data.get("x", "lifetime")
        if exp != "lifetime":
            if datetime.now(timezone.utc).strftime("%Y-%m-%d") > exp:
                return {"valid": False, "error": f"License expired on {exp}"}
        return {"valid": True, "tier": data["t"], "email": data["e"], "expires": exp}
    except Exception as e:
        return {"valid": False, "error": str(e)}


class LicenseStore:
    def __init__(self, db_path: str):
        os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)
        self.db_path = db_path
        with sqlite3.connect(self.db_path) as c:
            c.execute("""
                CREATE TABLE IF NOT EXISTS licenses (
                    license_key TEXT PRIMARY KEY,
                    tier TEXT NOT NULL,
                    email TEXT NOT NULL,
                    expires TEXT NOT NULL,
                    provider TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
            """)
            c.execute("""
                CREATE TABLE IF NOT EXISTS settings (
                    k TEXT PRIMARY KEY,
                    v TEXT NOT NULL
                )
            """)

    def activate(self, key: str, provider: str = "manual") -> dict:
        v = verify_license_key(key)
        if not v.get("valid"):
            return v
        now = datetime.now(timezone.utc).isoformat()
        with sqlite3.connect(self.db_path) as c:
            c.execute(
                "INSERT OR REPLACE INTO licenses (license_key, tier, email, expires, provider, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                (key, v["tier"], v["email"], v["expires"], provider, now),
            )
            c.execute("INSERT OR REPLACE INTO settings (k, v) VALUES ('active_license', ?)", (key,))
        return v

    def current_status(self) -> dict:
        with sqlite3.connect(self.db_path) as c:
            row = c.execute("SELECT v FROM settings WHERE k = 'active_license'").fetchone()
        if not row:
            return {"active": False, "tier": "FREE"}
        v = verify_license_key(row[0])
        if not v.get("valid"):
            return {"active": False, "tier": "FREE", "error": v.get("error")}
        return {"active": True, "tier": v["tier"], "email": v["email"], "expires": v["expires"]}


if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser(description="MCPGuard Admin License Key Generator")
    p.add_argument("--tier", choices=["PRO", "TEAM"], default="PRO")
    p.add_argument("--email", required=True)
    p.add_argument("--expires", default="lifetime", help="YYYY-MM-DD or lifetime")
    args = p.parse_args()
    k = issue_license_key(args.tier, args.email, args.expires)
    print(k)

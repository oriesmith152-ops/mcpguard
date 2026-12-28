#!/usr/bin/env python3
"""MCPGuard Commercial License Engine — Pure-Python RFC 8032 Ed25519 Asymmetric Offline Signing.

Security model:
- Private key (32-byte hex seed) is read ONLY from MCPGUARD_LICENSE_PRIVATE_KEY env var (fail-closed).
- Public key (32-byte hex) is embedded in the open-source CLI for true offline verification.
- Signed payload contains ZERO personal data (no user email / PII).
"""
import base64
import hashlib
import json
import os
import secrets
import sqlite3
from datetime import datetime, timezone

# ---------------------------------------------------------------------------
# Pure-Python RFC 8032 Ed25519 (zero external dependencies)
# ---------------------------------------------------------------------------
_P = (1 << 255) - 19
_L = (1 << 252) + 27742317777372353535851937790883648493
_D = (-121665 * pow(121666, _P - 2, _P)) % _P
_I = pow(2, (_P - 1) // 4, _P)


def _sha512(data: bytes) -> bytes:
    return hashlib.sha512(data).digest()


def _xrecover(y: int) -> int:
    xx = (y * y - 1) * pow(_D * y * y + 1, _P - 2, _P) % _P
    x = pow(xx, (_P + 3) // 8, _P)
    if (x * x - xx) % _P != 0:
        x = (x * _I) % _P
    if x % 2 != 0:
        x = _P - x
    return x


_BY = (4 * pow(5, _P - 2, _P)) % _P
_BX = _xrecover(_BY)
_B = (_BX % _P, _BY % _P, 1, (_BX * _BY) % _P)
_ID = (0, 1, 1, 0)


def _point_add(P, Q):
    X1, Y1, Z1, T1 = P
    X2, Y2, Z2, T2 = Q
    A = ((Y1 - X1) * (Y2 - X2)) % _P
    B = ((Y1 + X1) * (Y2 + X2)) % _P
    C = (2 * _D * T1 * T2) % _P
    D = (2 * Z1 * Z2) % _P
    E = (B - A) % _P
    F = (D - C) % _P
    G = (D + C) % _P
    H = (B + A) % _P
    return ((E * F) % _P, (G * H) % _P, (F * G) % _P, (E * H) % _P)


def _point_mul(s: int, P):
    Q = _ID
    R = P
    while s > 0:
        if s & 1:
            Q = _point_add(Q, R)
        R = _point_add(R, R)
        s >>= 1
    return Q


def _point_compress(P) -> bytes:
    X, Y, Z, _ = P
    zi = pow(Z, _P - 2, _P)
    x = (X * zi) % _P
    y = (Y * zi) % _P
    y |= (x & 1) << 255
    return y.to_bytes(32, "little")


def _point_decompress(b: bytes):
    if len(b) != 32:
        return None
    y = int.from_bytes(b, "little")
    sign = y >> 255
    y &= (1 << 255) - 1
    if y >= _P:
        return None
    u = (y * y - 1) % _P
    v = (_D * y * y + 1) % _P
    v3 = pow(v, 3, _P)
    v7 = pow(v, 7, _P)
    x = (u * v3 * pow((u * v7) % _P, (_P - 5) // 8, _P)) % _P
    vx2 = (v * x * x) % _P
    if vx2 == (-u) % _P:
        x = (x * _I) % _P
    elif vx2 != u:
        return None
    if x == 0 and sign == 1:
        return None
    if (x & 1) != sign:
        x = _P - x
    return (x, y, 1, (x * y) % _P)


def _secret_expand(seed: bytes):
    if len(seed) != 32:
        raise ValueError("Ed25519 private key seed must be exactly 32 bytes")
    h = _sha512(seed)
    a = int.from_bytes(h[:32], "little")
    a &= (1 << 254) - 8
    a |= 1 << 254
    return a, h[32:]


def ed25519_public_key(seed: bytes) -> bytes:
    a, _ = _secret_expand(seed)
    return _point_compress(_point_mul(a, _B))


def ed25519_sign(seed: bytes, msg: bytes) -> bytes:
    a, prefix = _secret_expand(seed)
    A = _point_compress(_point_mul(a, _B))
    r = int.from_bytes(_sha512(prefix + msg), "little") % _L
    R = _point_compress(_point_mul(r, _B))
    k = int.from_bytes(_sha512(R + A + msg), "little") % _L
    S = (r + k * a) % _L
    return R + S.to_bytes(32, "little")


def ed25519_verify(pubkey: bytes, msg: bytes, sig: bytes) -> bool:
    if len(pubkey) != 32 or len(sig) != 64:
        return False
    A = _point_decompress(pubkey)
    R = _point_decompress(sig[:32])
    if A is None or R is None:
        return False
    S = int.from_bytes(sig[32:], "little")
    if S >= _L:
        return False
    k = int.from_bytes(_sha512(sig[:32] + pubkey + msg), "little") % _L
    lhs = _point_mul(S, _B)
    rhs = _point_add(R, _point_mul(k, A))
    # Compare projective points: X1*Z2 == X2*Z1 and Y1*Z2 == Y2*Z1
    return (lhs[0] * rhs[2] - rhs[0] * lhs[2]) % _P == 0 and (lhs[1] * rhs[2] - rhs[1] * lhs[2]) % _P == 0


# ---------------------------------------------------------------------------
# MCPGuard License Engine (Ed25519 Offline Verification, Zero PII in Token)
# ---------------------------------------------------------------------------
# Official production Ed25519 public key (32-byte hex). Populated at release generation.
OFFICIAL_PUBLIC_KEY_HEX = "a76ab0e09d62ae8c9851d8d4d5e3f347d85a83e0c7346e6f6e7956b850fe49f4"


def _parse_hex_32(val: str, label: str) -> bytes:
    val = (val or "").strip()
    if len(val) != 64:
        raise ValueError(f"{label} must be 64 hex characters (32 bytes)")
    try:
        raw = bytes.fromhex(val)
    except ValueError as e:
        raise ValueError(f"{label} is not valid hex") from e
    if len(raw) != 32:
        raise ValueError(f"{label} must decode to 32 bytes")
    return raw


def get_private_key_bytes() -> bytes:
    """Strict fail-closed loader: ONLY reads MCPGUARD_LICENSE_PRIVATE_KEY from environment."""
    raw_env = os.environ.get("MCPGUARD_LICENSE_PRIVATE_KEY", "").strip()
    if not raw_env:
        raise RuntimeError("MCPGUARD_LICENSE_PRIVATE_KEY is missing (fail-closed)")
    return _parse_hex_32(raw_env, "MCPGUARD_LICENSE_PRIVATE_KEY")


def public_key_fingerprint(pubkey_hex: str = None) -> str:
    pk = _parse_hex_32(pubkey_hex or OFFICIAL_PUBLIC_KEY_HEX, "Ed25519 public key")
    return "SHA256:" + hashlib.sha256(pk).hexdigest()


def _b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).decode("ascii").rstrip("=")


def _unb64(s: str) -> bytes:
    pad = "=" * (-len(s) % 4)
    return base64.urlsafe_b64decode(s + pad)


def issue_license_key(tier: str, expires: str = "lifetime", private_key_hex: str = None, license_id: str = None) -> str:
    """Issue a signed MCPG-<TIER>-<payload>.<ed25519_sig> license containing ZERO PII."""
    tier = (tier or "").upper()
    if tier not in ("PRO", "TEAM"):
        raise ValueError("tier must be PRO or TEAM")
    seed = _parse_hex_32(private_key_hex, "private_key_hex") if private_key_hex is not None else get_private_key_bytes()
    lid = license_id or secrets.token_hex(8)
    iat = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    payload_obj = {"v": 2, "t": tier, "id": lid, "iat": iat, "x": expires}
    payload_bytes = json.dumps(payload_obj, separators=(",", ":"), sort_keys=True).encode("utf-8")
    sig = ed25519_sign(seed, payload_bytes)
    return f"MCPG-{tier}-{_b64(payload_bytes)}.{_b64(sig)}"


def verify_license_key(key: str, public_key_hex: str = None) -> dict:
    """Offline Ed25519 verification using embedded public key. Rejects old HMAC keys and malformed tokens."""
    try:
        key = (key or "").strip()
        if not key.startswith("MCPG-") or "." not in key:
            return {"valid": False, "error": "Invalid license format"}
        prefix, sig_b64 = key.rsplit(".", 1)
        parts = prefix.split("-", 2)
        if len(parts) != 3 or parts[0] != "MCPG" or parts[1] not in ("PRO", "TEAM"):
            return {"valid": False, "error": "Malformed license prefix"}
        tier_prefix = parts[1]
        payload_bytes = _unb64(parts[2])
        sig_bytes = _unb64(sig_b64)
        if len(sig_bytes) != 64:
            return {"valid": False, "error": "Invalid Ed25519 signature length"}
        pk_hex = public_key_hex if public_key_hex is not None else OFFICIAL_PUBLIC_KEY_HEX
        pubkey = _parse_hex_32(pk_hex, "Ed25519 public key")
        if not ed25519_verify(pubkey, payload_bytes, sig_bytes):
            return {"valid": False, "error": "Ed25519 signature verification failed"}
        data = json.loads(payload_bytes.decode("utf-8"))
        if data.get("v") != 2 or data.get("t") != tier_prefix or not data.get("id"):
            return {"valid": False, "error": "Invalid license payload schema"}
        if "e" in data or "email" in data:
            return {"valid": False, "error": "Unexpected PII field in license payload"}
        exp = data.get("x", "lifetime")
        if exp != "lifetime":
            if datetime.now(timezone.utc).strftime("%Y-%m-%d") > exp:
                return {"valid": False, "error": f"License expired on {exp}"}
        return {"valid": True, "tier": data["t"], "id": data["id"], "iat": data.get("iat", ""), "expires": exp}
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
                    license_id TEXT NOT NULL DEFAULT '',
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
            c.execute("""
                CREATE TABLE IF NOT EXISTS revoked_licenses (
                    license_key TEXT PRIMARY KEY,
                    license_id TEXT NOT NULL DEFAULT '',
                    reason TEXT NOT NULL DEFAULT 'refund',
                    refund_id TEXT NOT NULL DEFAULT '',
                    revoked_at TEXT NOT NULL
                )
            """)
            try:
                c.execute("ALTER TABLE licenses ADD COLUMN license_id TEXT NOT NULL DEFAULT ''")
            except Exception:
                pass

    def is_revoked(self, key: str, public_key_hex: str = None) -> dict:
        k = (key or "").strip()
        if not k:
            return {"revoked": False}
        v = verify_license_key(k, public_key_hex=public_key_hex)
        lid = v.get("id", "") if v.get("valid") else ""
        with sqlite3.connect(self.db_path) as c:
            if lid:
                row = c.execute(
                    "SELECT license_id, reason, refund_id, revoked_at FROM revoked_licenses WHERE license_key=? OR license_id=?",
                    (k, lid),
                ).fetchone()
            else:
                row = c.execute(
                    "SELECT license_id, reason, refund_id, revoked_at FROM revoked_licenses WHERE license_key=?",
                    (k,),
                ).fetchone()
        if not row:
            return {"revoked": False}
        return {"revoked": True, "license_id": row[0], "reason": row[1], "refund_id": row[2], "revoked_at": row[3]}

    def revoke(self, key: str, reason: str = "refund", refund_id: str = "", public_key_hex: str = None) -> dict:
        k = (key or "").strip()
        if not k:
            return {"revoked": False, "error": "Empty license key"}
        v = verify_license_key(k, public_key_hex=public_key_hex)
        lid = v.get("id", "") if v.get("valid") else ""
        now = datetime.now(timezone.utc).isoformat()
        with sqlite3.connect(self.db_path) as c:
            c.execute(
                "INSERT OR REPLACE INTO revoked_licenses (license_key, license_id, reason, refund_id, revoked_at) VALUES (?, ?, ?, ?, ?)",
                (k, lid, reason or "refund", refund_id or "", now),
            )
            cur_row = c.execute("SELECT v FROM settings WHERE k = 'active_license'").fetchone()
            deactivated = False
            if cur_row and cur_row[0].strip() == k:
                c.execute("DELETE FROM settings WHERE k = 'active_license'")
                deactivated = True
        return {"revoked": True, "license_id": lid, "reason": reason, "refund_id": refund_id, "deactivated_active": deactivated, "revoked_at": now}

    def activate(self, key: str, provider: str = "manual", public_key_hex: str = None) -> dict:
        v = verify_license_key(key, public_key_hex=public_key_hex)
        if not v.get("valid"):
            return v
        rev = self.is_revoked(key, public_key_hex=public_key_hex)
        if rev.get("revoked"):
            return {"valid": False, "revoked": True, "error": f"License revoked ({rev.get('reason', 'refund')})", "refund_id": rev.get("refund_id", "")}
        now = datetime.now(timezone.utc).isoformat()
        with sqlite3.connect(self.db_path) as c:
            c.execute(
                "INSERT OR REPLACE INTO licenses (license_key, tier, license_id, expires, provider, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                (key, v["tier"], v["id"], v["expires"], provider, now),
            )
            c.execute("INSERT OR REPLACE INTO settings (k, v) VALUES ('active_license', ?)", (key,))
        return v

    def current_status(self, public_key_hex: str = None) -> dict:
        with sqlite3.connect(self.db_path) as c:
            row = c.execute("SELECT v FROM settings WHERE k = 'active_license'").fetchone()
        if not row:
            return {"active": False, "tier": "FREE"}
        rev = self.is_revoked(row[0], public_key_hex=public_key_hex)
        if rev.get("revoked"):
            return {"active": False, "tier": "FREE", "revoked": True, "error": f"License revoked ({rev.get('reason', 'refund')})"}
        v = verify_license_key(row[0], public_key_hex=public_key_hex)
        if not v.get("valid"):
            return {"active": False, "tier": "FREE", "error": v.get("error")}
        return {"active": True, "tier": v["tier"], "id": v["id"], "expires": v["expires"]}


if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser(description="MCPGuard Admin Ed25519 License Key Generator (reads MCPGUARD_LICENSE_PRIVATE_KEY)")
    p.add_argument("--tier", choices=["PRO", "TEAM"], default="PRO")
    p.add_argument("--expires", default="lifetime", help="YYYY-MM-DD or lifetime")
    args = p.parse_args()
    print(issue_license_key(args.tier, expires=args.expires))

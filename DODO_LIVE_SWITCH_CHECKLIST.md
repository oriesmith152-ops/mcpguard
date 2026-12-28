# Dodo Payments Live 5-Minute Cutover Checklist

> Goal: Switch MCPGuard from Dodo Test Mode to Dodo **Live Mode** in under 5 minutes with zero secret exposure and automated self-verification.

## The 3 Variables to Switch Together

| # | Variable | Where It Lives | Live Format Check |
|---|---|---|---|
| 1 | `DODO_PRO_PRODUCT_ID` | Railway → `mcpguard` → Variables | `pdt_...` (from Dodo **Live** Products) |
| 2 | `DODO_PAYMENTS_WEBHOOK_KEY` | Railway → `mcpguard` → Variables | `whsec_...` (from Dodo **Live** Webhooks pointing to `https://mcpguard-production-1e3e7264.up.railway.app/api/webhook/dodo`) |
| 3 | `pro_checkout_url` / `MCPGUARD_PRO_CHECKOUT_URL` | `checkout_config.json` + Railway Variables | `https://checkout.dodopayments.com/...` (must **NOT** be `test.checkout.dodopayments.com`) |

> Keep `BREVO_API_KEY`, `MCPGUARD_LICENSE_PRIVATE_KEY` (Ed25519), `MCPGUARD_ADMIN_TOKEN`, `DODO_ALLOWED_CURRENCIES=USD`, and `DODO_PRO_MIN_AMOUNT_CENTS=2900` unchanged.

## 5-Minute Execution Steps

### Minute 1 — Validate & Apply Live Checkout URL Locally (Zero Secret Logging)
```bash
LIVE_PRO_CHECKOUT_URL="https://checkout.dodopayments.com/buy/pdt_..." \
LIVE_DODO_PRODUCT_ID="pdt_..." \
LIVE_DODO_WEBHOOK_SECRET="whsec_..." \
python3 dodo_live_switch.py --dry-run

# If dry-run returns ok=true, apply to checkout_config.json (webhook secret is NEVER written to disk):
LIVE_PRO_CHECKOUT_URL="https://checkout.dodopayments.com/buy/pdt_..." \
LIVE_DODO_PRODUCT_ID="pdt_..." \
LIVE_DODO_WEBHOOK_SECRET="whsec_..." \
python3 dodo_live_switch.py --apply
```

### Minute 2 — Update the 3 Variables in Railway
In Railway → `mcpguard` → **Variables**:
1. Update `DODO_PRO_PRODUCT_ID` to the **Live** Product ID.
2. Update `DODO_PAYMENTS_WEBHOOK_KEY` to the **Live** Webhook signing key (`whsec_...`).
3. Set `MCPGUARD_PRO_CHECKOUT_URL` to the **Live** Checkout URL (takes effect immediately on restart).

### Minute 3 — Test, Secret-Scan & Push `checkout_config.json`
```bash
python3 test_mcpguard.py
git add checkout_config.json
git commit -m "chore(billing): switch Dodo Pro checkout URL to Live mode"
git push origin main
```

### Minute 4 — Run Automated Live Self-Check
```bash
python3 dodo_live_switch.py --verify-live
```
Confirm all checks return `true`:
- `health_ok: true`
- `pro_checkout_is_live_https: true` (non-placeholder, non-test domain)
- `checkout_http_status: 200` (or `302`)
- `webhook_unsigned_status: 401` (`webhook_key_configured_fail_closed: true` — proves Live key is active, not `503`)
- `unit_tests_passed: true`

### Minute 5 — Live Order & Refund Smoke Verification
1. Place 1 real Live Pro checkout order (or creator verification order) and confirm `payment.succeeded` returns HTTP `200` in Dodo Webhook Logs.
2. Confirm Ed25519 `MCPG-PRO-...` license email arrives via Brevo HTTPS API and activates offline with `mcpguard license --activate <KEY>`.
3. Verify `GET /api/utm-stats` (with `Authorization: Bearer <MCPGUARD_ADMIN_TOKEN>`) records the Live USD order separately from `is_test=1` rows.

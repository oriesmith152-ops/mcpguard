# 🛡️ MCPGuard v2.0

**Stop Malicious MCP Servers & Silent Token Bloat Before You Install.**

- **Live Online Scanner**: https://mcpguard-production-1e3e7264.up.railway.app
- **Known Limitations**: [KNOWN_LIMITATIONS.md](./KNOWN_LIMITATIONS.md)

MCPGuard is a zero-dependency, local-first security firewall and token-tax auditor for **Model Context Protocol (MCP)** servers and **AI Agent Skills** (Antigravity, Claude Code, Cursor, Codex, Cline).

## Why MCPGuard?
- **20+ Attack Vector Rules**: Detects MIOU-style `curl | sh` startup stealers, GitLost indirect prompt injections, `<IMPORTANT>` tool poisoning, SSH/AWS/Keychain credential exfiltration, zero-width Unicode stego, clipboard hijackers, and unpinned `npx -y` supply-chain risks.
- **Rug-Pull Schema Drift Fingerprinting**: Persists SHA-256 baselines in SQLite and flags silent post-install tampering.
- **Per-Turn Token Tax Audit**: Quantifies exact context tokens each MCP server injects on every turn — before it drains your monthly API bill.
- **Public GitHub Repo Scanner & README Badges**: Paste any `owner/repo` URL, get a 0–100 Safety Score + embeddable SVG badge.
- **GitHub Actions CI Gate (`action.yml` + SARIF 2.1.0)**: Block risky MCP configs in Pull Requests automatically.

## Quick Start (Zero-Clone One-Liner · 100% Local, Zero Upload)

All local scans run entirely on your machine — **zero code, secrets, or local configs are ever uploaded**.

```bash
# Option 1 (Recommended — Node/npx, zero clone):
npx github:oriesmith152-ops/mcpguard scan

# Option 2 (Python/uvx, zero clone):
uvx --from git+https://github.com/oriesmith152-ops/mcpguard mcpguard scan
```

### Alternative: Clone & Run Locally
```bash
git clone https://github.com/oriesmith152-ops/mcpguard.git && cd mcpguard

# Scan your local machine (Antigravity / Claude Code / Cursor / Codex)
python3 cli.py scan

# Audit any public GitHub MCP repo before installing
python3 cli.py scan-repo modelcontextprotocol/servers

# Launch Web Dashboard & Public Scanner (http://127.0.0.1:8787)
python3 server.py
```

## Deploy to Production (Fly.io / Railway / Render / Docker)
```bash
docker build -t mcpguard .
docker run -p 8787:8787 \
  -e MCPGUARD_DATA_DIR=/app/data \
  -e MCPGUARD_LICENSE_PRIVATE_KEY="<32-byte-ed25519-hex-seed>" \
  -e MCPGUARD_ADMIN_TOKEN="<admin-token>" \
  -e MCPGUARD_WEBHOOK_SECRET="<webhook-secret>" \
  mcpguard
```

## Pricing
- **Open CLI & Web Scanner**: `$0` (MIT)
- **Indie Pro**: `$29 Early Bird / $39 Lifetime` (Cross-Agent Batch Scan, Local SQLite Rug-Pull Baseline, Full Export, Offline Ed25519 License Key)
- **Team CI Gate**: `$99 / repo / month` or `$15 / user / month` (GitHub Actions PR Gate, SARIF 2.1.0, Cloud Rules, Team Allowlists & Audit Logs)

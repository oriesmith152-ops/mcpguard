# 🛡️ MCPGuard v2.4

**Stop Malicious MCP Servers & Silent Token Bloat Before You Install.**

- **Live Online Scanner**: https://mcpguard-production-1e3e7264.up.railway.app
- **Free MCP Token Bill Checker (100% Browser-Local, Zero Upload)**: https://mcpguard-production-1e3e7264.up.railway.app/token-check
- **Tested Engineering Stack (`/tools`)**: https://mcpguard-production-1e3e7264.up.railway.app/tools
- **Known Limitations**: [KNOWN_LIMITATIONS.md](./KNOWN_LIMITATIONS.md)

MCPGuard is a zero-dependency, local-first security firewall and token-tax auditor for **Model Context Protocol (MCP)** servers and **AI Agent Skills** (Antigravity, Claude Code, Cursor, Codex, Cline).

## Why MCPGuard?
- **20+ Attack Vector Rules**: Detects MIOU-style `curl | sh` startup stealers, GitLost indirect prompt injections, `<IMPORTANT>` tool poisoning, SSH/AWS/Keychain credential exfiltration, zero-width Unicode stego, clipboard hijackers, and unpinned `npx -y` supply-chain risks.
- **Rug-Pull Schema Drift Fingerprinting**: Persists SHA-256 baselines in SQLite and flags silent post-install tampering.
- **Per-Turn Token Tax Audit**: Quantifies exact context tokens each MCP server injects on every turn — before it drains your monthly API bill. Also available free in-browser at [/token-check](https://mcpguard-production-1e3e7264.up.railway.app/token-check) (zero upload).
- **Public GitHub Repo Scanner, Dated Badges & Share Cards**: Paste any `owner/repo` URL, get a 0–100 Safety Score + dated SVG badge + 3:4 / 16:9 share cards.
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

## Companion Tool: ChronosMind (Cross-Agent Bi-Temporal Memory)
- **Live Site**: https://chronosmind-production.up.railway.app · **GitHub**: https://github.com/oriesmith152-ops/chronosmind
- **100-Memory Reproducible Benchmark** ([View Report](https://chronosmind-production.up.railway.app/benchmark)): **100 memories** (conflict / rename / price change / path change / temporary TTL expiry → 56 ACTIVE, 36 SUPERSEDED, 8 EXPIRED), **30/30 cross-tool hits** (Antigravity → Claude Code), **avg 175.1 tokens**, **0 wrong recalls, 0 stale/expired leaks**, time-travel PASS.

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
See [DODO_LIVE_SWITCH_CHECKLIST.md](./DODO_LIVE_SWITCH_CHECKLIST.md) and `dodo_live_switch.py` for the 5-minute Dodo Payments Live cutover & verification procedure.

## Pricing & Support (国内爱发电 / 海外 Dodo)
- **Open CLI & Web Scanner**: `$0` (MIT)
- **Indie Pro**: `$29 Early Bird / $39 One-Time` · 国内 72 小时早鸟 `¥99` / 正式 `¥149`（[爱发电购买](https://afdian.com/item/fadbabc8028711f28415525400c8052f)）
- **人工审计 ¥299 快速档（48 小时人工逐行复核）**: [爱发电预约入口](https://afdian.com/item/af2b4d3e02a311f2af92525400c8052f)
- **MCPGuard + ChronosMind 组合包**: `$59 / ¥199`（[爱发电组合包](https://afdian.com/item/7f984796029b11f2b71252540083324c)）
- **Team CI Gate**: `$99 / repo / month` or `$15 / user / month`
- **爱发电创作者主页（赞助与全部商品）**: https://afdian.com/a/mcpguard · Support: `oriesmith152@gmail.com`

#!/usr/bin/env python3
"""MCPGuard v2.2 Commercial Server — Synced 1:1 with Muse 72h Validation Pack + Auto UTM Funnel Tracking."""
import argparse
import html
import json
import os
import re
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from ai_check import render_ai_check_html
from dodo_webhook import process_dodo_event, verify_standard_webhook
from health_monitor import run_health_check
from license import LicenseStore, issue_license_key
from mailer import EmailSequenceManager
from scanner import MCPGuardDB, normalize_utm_source, render_svg_badge, run_full_scan, scan_github_repo, scan_text, to_sarif
from share_card import extract_card_metrics, render_share_card, share_card_filename
from token_check import render_tested_tools_html, render_token_check_html

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.environ.get("MCPGUARD_DATA_DIR", os.path.join(BASE_DIR, "data"))
DB_PATH = os.environ.get("MCPGUARD_DB", os.path.join(DATA_DIR, "mcpguard.db"))
CONFIG_PATH = os.path.join(BASE_DIR, "checkout_config.json")
LIMITATIONS_PATH = os.path.join(BASE_DIR, "KNOWN_LIMITATIONS.md")
ERROR_LOG_PATH = os.path.join(DATA_DIR, "errors.log")
BIND_HOST = os.environ.get("HOST", "0.0.0.0")


def _extract_bearer(headers):
    auth = (headers.get("Authorization") or "").strip()
    if auth.lower().startswith("bearer "):
        return auth[7:].strip()
    return (headers.get("X-Admin-Token") or "").strip()


def _is_admin_authorized(headers):
    expected = os.environ.get("MCPGUARD_ADMIN_TOKEN", "").strip()
    if not expected:
        # Fail closed on public bind (0.0.0.0); allow local loopback dev/tests only
        return BIND_HOST in ("127.0.0.1", "localhost")
    provided = _extract_bearer(headers)
    if not provided:
        return False
    import hmac
    return hmac.compare_digest(provided, expected)


def _is_webhook_authorized(headers):
    expected = os.environ.get("MCPGUARD_WEBHOOK_SECRET", "").strip()
    if not expected:
        return BIND_HOST in ("127.0.0.1", "localhost")
    provided = (headers.get("X-Webhook-Secret") or headers.get("X-Signature") or "").strip()
    if not provided:
        return False
    import hmac
    return hmac.compare_digest(provided, expected)


def log_server_error(code, detail):
    os.makedirs(os.path.dirname(ERROR_LOG_PATH), exist_ok=True)
    eid = os.urandom(4).hex()
    from datetime import datetime, timezone
    with open(ERROR_LOG_PATH, "a", encoding="utf-8") as f:
        f.write(f"{datetime.now(timezone.utc).isoformat()} | err_id={eid} | code={code} | {detail}\n")
    return eid


def load_checkout_config():
    default = {
        "domain": "https://mcpguard-production-1e3e7264.up.railway.app",
        "chronosmind_url": "https://chronosmind-production.up.railway.app",
        "pro_checkout_url": "[CHECKOUT_URL]",
        "team_checkout_url": "[CHECKOUT_URL]",
        "cn_checkout_url": "https://afdian.com/item/fadbabc8028711f28415525400c8052f",
        "manual_audit_checkout_url": "https://afdian.com/item/af2b4d3e02a311f2af92525400c8052f",
        "support_email": "oriesmith152@gmail.com",
        "github_repo_url": "https://github.com/oriesmith152-ops/mcpguard",
        "install_command": "npx github:oriesmith152-ops/mcpguard scan",
        "uvx_install_command": "uvx --from git+https://github.com/oriesmith152-ops/mcpguard mcpguard scan",
        "activation_command": "mcpguard license --activate",
        "early_bird_deadline": "[EARLY_BIRD_DEADLINE]",
        "pro_price": "$29 early bird, then $39 one-time",
        "cn_pro_price": "72 小时早鸟价 ¥99（正式价 ¥149 买断）",
        "manual_audit_price": "¥299 / 次（48 小时人工逐行复核）",
        "team_price": "$99/repository/month or $15/user/month",
        "tested_tools": [],
    }
    if os.path.isfile(CONFIG_PATH):
        try:
            with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                default.update(json.load(f))
        except Exception:
            pass
    for env_k, cfg_k in (
        ("MCPGUARD_PRO_CHECKOUT_URL", "pro_checkout_url"),
        ("MCPGUARD_TEAM_CHECKOUT_URL", "team_checkout_url"),
        ("MCPGUARD_CN_CHECKOUT_URL", "cn_checkout_url"),
        ("MCPGUARD_MANUAL_AUDIT_URL", "manual_audit_checkout_url"),
    ):
        val = os.environ.get(env_k, "").strip()
        if val:
            default[cfg_k] = val
    return default


INDEX_HTML = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width,initial-scale=1" />
<title>MCPGuard — MCP 安全审计 &amp; Token 账单体检 | Know what your MCP servers can do</title>
<meta name="description" content="MCPGuard 是本地零上传的 MCP 安全审计与 Token 账单体检工具：三层透明拆解 Security 投毒窃密、Capability 正常权限与 Schema Token 成本，支持一键 npx 扫描与在线公开仓体检。" />
<meta name="keywords" content="MCP安全审计,MCP Server 安全扫描,Token账单体检,Schema Token Tax,AI Skill 安全,Rug-Pull 检测,Claude Code,Cursor,MCPGuard" />
<link rel="canonical" href="https://mcpguard-production-1e3e7264.up.railway.app/" />
<meta property="og:type" content="website" />
<meta property="og:title" content="MCPGuard — MCP 安全审计 &amp; Token 账单体检" />
<meta property="og:description" content="本地零上传三层透明审计（Security / Capability / Cost）与免费浏览器本地 Token 账单体检。42 个目标 0.12s 实测，零误报 FAIL。" />
<meta property="og:url" content="https://mcpguard-production-1e3e7264.up.railway.app/" />
<meta property="og:image" content="https://mcpguard-production-1e3e7264.up.railway.app/og-en.png" />
<meta property="og:image:width" content="1200" />
<meta property="og:image:height" content="630" />
<meta property="og:image:alternate" content="https://mcpguard-production-1e3e7264.up.railway.app/og-zh.png" />
<meta name="twitter:card" content="summary_large_image" />
<meta name="twitter:title" content="MCPGuard — MCP Security Auditor &amp; Token Bill Checker" />
<meta name="twitter:description" content="Audit third-party MCP servers &amp; AI skills for tool poisoning, credential theft, silent Rug-Pull drift, and Schema Token Tax. 100% local CLI." />
<meta name="twitter:image" content="https://mcpguard-production-1e3e7264.up.railway.app/og-en.png" />
<style>
  :root {
    --bg: #f5f5f7;
    --surface: #ffffff;
    --glass: rgba(255, 255, 255, 0.70);
    --glass-strong: rgba(255, 255, 255, 0.84);
    --glass-border: rgba(255, 255, 255, 0.90);
    --hairline: #e5e5ea;
    --text: #1d1d1f;
    --muted: #86868b;
    --blue: #0066cc;
    --blue-hover: #0055b3;
    --r-sm: 12px;
    --r-md: 20px;
    --r-lg: 28px;
    --r-pill: 999px;
    --ease: cubic-bezier(0.22, 1, 0.36, 1);
    --shadow-glass: inset 0 1px 0 rgba(255, 255, 255, 0.96), inset 0 -1px 0 rgba(29, 29, 31, 0.04), 0 16px 40px rgba(29, 29, 31, 0.06), 0 2px 8px rgba(29, 29, 31, 0.03);
    --shadow-float: inset 0 1px 0 rgba(255, 255, 255, 0.98), 0 24px 56px rgba(29, 29, 31, 0.09), 0 4px 12px rgba(29, 29, 31, 0.04);
  }
  * { box-sizing: border-box; }
  html { scroll-behavior: smooth; }
  body {
    margin: 0;
    font-family: -apple-system, BlinkMacSystemFont, "SF Pro Display", "SF Pro Text", "PingFang SC", "Helvetica Neue", sans-serif;
    background: var(--bg);
    color: var(--text);
    -webkit-font-smoothing: antialiased;
    overflow-x: hidden;
  }
  .ambient {
    position: fixed;
    inset: 0;
    z-index: -1;
    pointer-events: none;
    background:
      radial-gradient(62% 48% at 18% 8%, rgba(204, 224, 248, 0.56), transparent 68%),
      radial-gradient(54% 46% at 84% 14%, rgba(216, 226, 244, 0.52), transparent 66%),
      radial-gradient(56% 52% at 50% 82%, rgba(226, 232, 240, 0.48), transparent 70%),
      linear-gradient(180deg, #ffffff 0%, #f5f5f7 44%, #f5f5f7 100%);
    animation: ambientBreath 20s ease-in-out infinite alternate;
  }
  @keyframes ambientBreath {
    0% { transform: scale(1) translate3d(0, 0, 0); }
    100% { transform: scale(1.03) translate3d(0, -10px, 0); }
  }
  @keyframes glassRise {
    from { opacity: 0; transform: translateY(16px); }
    to { opacity: 1; transform: translateY(0); }
  }
  .nav-shell {
    position: sticky;
    top: 16px;
    z-index: 40;
    max-width: 1080px;
    margin: 16px auto 0;
    padding: 0 24px;
  }
  nav {
    display: flex;
    align-items: center;
    justify-content: space-between;
    flex-wrap: wrap;
    gap: 12px;
    padding: 12px 20px;
    background: rgba(255, 255, 255, 0.72);
    backdrop-filter: saturate(180%) blur(24px);
    -webkit-backdrop-filter: saturate(180%) blur(24px);
    border: 1px solid var(--glass-border);
    border-radius: var(--r-pill);
    box-shadow: var(--shadow-glass);
  }
  .logo {
    display: flex;
    align-items: center;
    gap: 8px;
    font-weight: 700;
    font-size: 17px;
    letter-spacing: -0.02em;
    color: var(--text);
  }
  .tag {
    background: rgba(29, 29, 31, 0.06);
    color: var(--muted);
    font-size: 11px;
    padding: 4px 10px;
    border-radius: var(--r-pill);
    font-weight: 600;
    letter-spacing: 0.01em;
  }
  .wrap { max-width: 1080px; margin: 0 auto; padding: 0 24px 96px; }
  .screen {
    padding: 72px 0;
    animation: glassRise 0.7s var(--ease) both;
  }
  .screen + .screen { border-top: 1px solid var(--hairline); }
  .screen-head {
    text-align: center;
    max-width: 760px;
    margin: 0 auto 40px;
  }
  .eyebrow {
    font-size: 13px;
    font-weight: 600;
    color: var(--muted);
    letter-spacing: 0.02em;
    margin-bottom: 12px;
  }
  .hero-screen {
    padding: 80px 0 72px;
    text-align: center;
  }
  .hero-screen h1 {
    margin: 0 auto 16px;
    max-width: 860px;
    font-size: clamp(36px, 5.2vw, 56px);
    font-weight: 700;
    line-height: 1.08;
    letter-spacing: -0.036em;
    color: var(--text);
  }
  .hero-sub {
    margin: 0 auto 40px;
    max-width: 680px;
    font-size: 18px;
    line-height: 1.56;
    color: var(--muted);
    font-weight: 400;
  }
  .screen-head h2 {
    margin: 0 0 12px;
    font-size: clamp(28px, 3.8vw, 40px);
    font-weight: 700;
    line-height: 1.14;
    letter-spacing: -0.03em;
    color: var(--text);
  }
  .screen-head p {
    margin: 0;
    font-size: 17px;
    line-height: 1.56;
    color: var(--muted);
  }
  .glass-card {
    background: var(--glass);
    backdrop-filter: saturate(180%) blur(24px);
    -webkit-backdrop-filter: saturate(180%) blur(24px);
    border: 1px solid var(--glass-border);
    border-radius: var(--r-lg);
    padding: 32px;
    box-shadow: var(--shadow-glass);
    transition: transform 0.36s var(--ease), box-shadow 0.36s var(--ease), background 0.28s ease;
  }
  .hero-dock {
    max-width: 860px;
    margin: 0 auto;
    text-align: left;
  }
  .bar { display: flex; gap: 12px; flex-wrap: wrap; align-items: center; }
  input[type=text], input[type=email], textarea {
    background: rgba(255, 255, 255, 0.86);
    color: var(--text);
    border: 1px solid var(--hairline);
    border-radius: var(--r-sm);
    padding: 12px 16px;
    font-size: 15px;
    flex: 1;
    min-width: 240px;
    outline: none;
    transition: border-color 0.25s ease, box-shadow 0.25s ease, background 0.25s ease;
  }
  input[type=text]:focus, input[type=email]:focus, textarea:focus {
    border-color: var(--blue);
    background: #ffffff;
    box-shadow: 0 0 0 4px rgba(0, 102, 204, 0.12);
  }
  .btn {
    background: var(--blue);
    color: #ffffff;
    border: 1px solid rgba(255, 255, 255, 0.24);
    border-radius: var(--r-pill);
    padding: 11px 20px;
    font-weight: 600;
    cursor: pointer;
    font-size: 14px;
    line-height: 1.2;
    text-decoration: none;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: 6px;
    box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.28), 0 6px 16px rgba(0, 102, 204, 0.20);
    transition: transform 0.34s var(--ease), background 0.24s ease, box-shadow 0.34s var(--ease);
  }
  .btn:hover {
    background: var(--blue-hover);
    transform: translateY(-1px);
    box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.32), 0 10px 22px rgba(0, 102, 204, 0.26);
  }
  .btn:active { transform: scale(0.98); }
  .btn-pro { background: var(--blue); color: #ffffff; }
  .btn-ghost {
    background: rgba(255, 255, 255, 0.76);
    color: var(--text);
    border: 1px solid rgba(29, 29, 31, 0.10);
    box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.94), 0 2px 8px rgba(29, 29, 31, 0.04);
  }
  .btn-ghost:hover {
    background: rgba(255, 255, 255, 0.96);
    color: var(--blue);
    box-shadow: inset 0 1px 0 #ffffff, 0 8px 20px rgba(29, 29, 31, 0.07);
  }
  .nav-link {
    background: transparent;
    border: none;
    color: var(--text);
    font-size: 13px;
    font-weight: 500;
    padding: 8px 12px;
    border-radius: var(--r-pill);
    text-decoration: none;
    cursor: pointer;
    transition: background 0.22s ease, color 0.22s ease;
  }
  .nav-link:hover { background: rgba(29, 29, 31, 0.05); color: var(--blue); }
  .cli-box {
    margin-top: 20px;
    background: rgba(245, 245, 247, 0.76);
    border: 1px solid var(--hairline);
    border-radius: var(--r-md);
    padding: 16px 20px;
  }
  .proof-bar {
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 16px;
    margin: 0 auto 16px;
  }
  @media (max-width: 860px) { .proof-bar { grid-template-columns: repeat(2, 1fr); } }
  @media (max-width: 520px) { .proof-bar { grid-template-columns: 1fr; } }
  .proof-item {
    background: var(--glass);
    backdrop-filter: saturate(180%) blur(20px);
    -webkit-backdrop-filter: saturate(180%) blur(20px);
    border: 1px solid var(--glass-border);
    border-radius: var(--r-md);
    padding: 24px 20px;
    font-size: 15px;
    font-weight: 600;
    line-height: 1.45;
    color: var(--text);
    box-shadow: var(--shadow-glass);
    transition: transform 0.36s var(--ease), box-shadow 0.36s var(--ease);
  }
  .proof-item:hover { transform: translateY(-2px); box-shadow: var(--shadow-float); }
  .proof-note {
    font-size: 13px;
    color: var(--muted);
    line-height: 1.65;
    text-align: center;
    max-width: 820px;
    margin: 0 auto;
  }
  table { width: 100%; border-collapse: collapse; font-size: 14px; }
  th, td { text-align: left; padding: 14px 12px; border-bottom: 1px solid var(--hairline); vertical-align: top; }
  th { color: var(--muted); font-size: 12px; font-weight: 600; letter-spacing: 0.02em; }
  tbody tr:last-child td { border-bottom: none; }
  .pill {
    display: inline-flex;
    align-items: center;
    padding: 4px 10px;
    border-radius: var(--r-pill);
    font-size: 11px;
    font-weight: 600;
    letter-spacing: 0.01em;
    border: none;
  }
  .PASS { background: rgba(52, 199, 89, 0.14); color: #1b7f37; }
  .WARN, .HIGH, .COST { background: rgba(29, 29, 31, 0.08); color: #3a3a3c; }
  .FAIL, .CRITICAL { background: rgba(255, 59, 48, 0.12); color: #c81e1e; }
  .INFO { background: rgba(29, 29, 31, 0.06); color: #515154; }
  .gate-box {
    background: rgba(255, 255, 255, 0.82);
    border: 1px solid var(--hairline);
    border-radius: var(--r-md);
    padding: 20px;
    margin-top: 16px;
  }
  .pricing {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 20px;
    align-items: stretch;
  }
  @media (max-width: 860px) { .pricing { grid-template-columns: 1fr; } }
  .tier {
    background: var(--glass);
    backdrop-filter: saturate(180%) blur(24px);
    -webkit-backdrop-filter: saturate(180%) blur(24px);
    border: 1px solid var(--glass-border);
    border-radius: var(--r-lg);
    padding: 28px 24px;
    display: flex;
    flex-direction: column;
    gap: 12px;
    box-shadow: var(--shadow-glass);
    transition: transform 0.36s var(--ease), box-shadow 0.36s var(--ease);
  }
  .tier:hover { transform: translateY(-3px); box-shadow: var(--shadow-float); }
  .tier.featured {
    background: var(--glass-strong);
    box-shadow: inset 0 1px 0 #ffffff, 0 24px 56px rgba(0, 102, 204, 0.10), 0 4px 12px rgba(29, 29, 31, 0.04);
  }
  .tier h3 { margin: 0; font-size: 20px; font-weight: 700; letter-spacing: -0.02em; display: flex; align-items: center; gap: 8px; }
  .price { font-size: 24px; font-weight: 700; letter-spacing: -0.025em; color: var(--text); }
  ul { margin: 4px 0 8px; padding-left: 18px; color: #424245; font-size: 14px; line-height: 1.7; flex: 1; }
  code {
    background: rgba(29, 29, 31, 0.06);
    padding: 3px 8px;
    border-radius: 8px;
    font-family: ui-monospace, "SF Mono", Menlo, monospace;
    font-size: 12px;
    color: var(--text);
  }
  .badge-box {
    background: rgba(245, 245, 247, 0.8);
    border: 1px solid var(--hairline);
    border-radius: var(--r-sm);
    padding: 12px 16px;
    margin-top: 16px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    flex-wrap: wrap;
    gap: 12px;
  }
  .manual-card {
    margin-top: 24px;
    background: var(--glass-strong);
    backdrop-filter: saturate(180%) blur(24px);
    -webkit-backdrop-filter: saturate(180%) blur(24px);
    border: 1px solid var(--glass-border);
    border-radius: var(--r-lg);
    padding: 24px 28px;
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 20px;
    box-shadow: var(--shadow-glass);
  }
  .faq { border-bottom: 1px solid var(--hairline); padding: 20px 0; }
  .faq:last-child { border-bottom: none; }
  .faq h3 { margin: 0 0 8px; font-size: 16px; font-weight: 600; color: var(--text); letter-spacing: -0.015em; }
  .faq p { margin: 0; font-size: 14.5px; color: var(--muted); line-height: 1.65; }
  a { color: var(--blue); text-decoration: none; }
  a:hover { text-decoration: underline; }
  .btn:hover, .nav-link:hover { text-decoration: none; }
  footer {
    margin-top: 40px;
    padding-top: 24px;
    border-top: 1px solid var(--hairline);
    display: flex;
    justify-content: space-between;
    flex-wrap: wrap;
    gap: 16px;
    font-size: 13px;
    color: var(--muted);
  }
  .sub-meta { font-size: 12.5px; color: var(--muted); line-height: 1.6; }
  @media (prefers-reduced-motion: reduce) {
    .ambient, .screen { animation: none; }
    .btn, .tier, .proof-item, .glass-card { transition: none; }
  }
</style>
</head>
<body>
<div class="ambient" aria-hidden="true"></div>
<div class="nav-shell">
  <nav>
    <div class="logo">MCPGuard <span class="tag">v2.3</span> <span class="tag" id="tierBadge">FREE</span></div>
    <div style="display:flex;gap:4px;flex-wrap:wrap;align-items:center">
      <button class="nav-link" onclick="toggleLang()" id="langBtn">切换中文 / EN</button>
      <a class="nav-link" href="/token-check">Token 账单体检</a>
      <a class="nav-link" href="/tools">实测工具</a>
      <a class="nav-link" href="/limitations" target="_blank">Known Limitations</a>
      <a class="nav-link" id="ghLink" href="#" target="_blank">GitHub</a>
      <a class="btn btn-pro" href="#pricing" data-i18n="navPro" style="padding:8px 16px;font-size:13px">Get Pro ($29)</a>
    </div>
  </nav>
</div>

<div class="wrap">
  <section class="hero-screen">
    <div class="eyebrow" data-i18n="eyebrow">For Claude Code, Cursor, Codex and Antigravity power users</div>
    <h1 data-i18n="h1">Know what your MCP servers can do—before your agent does.</h1>
    <p class="hero-sub" data-i18n="sub">MCPGuard audits third-party MCP servers and AI skills for prompt injection, credential theft patterns, unsafe remote execution, silent post-install changes, and the hidden token cost of oversized tool schemas.</p>

    <div class="glass-card hero-dock">
      <div class="bar">
        <input type="text" id="repoInput" placeholder="https://github.com/owner/mcp-server" />
        <button class="btn" onclick="scanRepo()" data-i18n="scanBtn">Scan this repo</button>
        <button class="btn btn-ghost" onclick="rescan()" data-i18n="localBtn">Scan local machine</button>
      </div>
      <div class="sub-meta" style="margin-top:12px" data-i18n="inputNote">Free summary. No installation. The online checker only reads the public repository you submit. For local configs and private code, use the open-source CLI—scans stay on your machine.</div>
      <div class="cli-box">
        <div style="font-size:12.5px;font-weight:600;color:var(--text);margin-bottom:8px" data-i18n="cliTitle">One-line local scan (zero clone · 100% local, zero upload)</div>
        <div class="bar">
          <code id="installCmdBox" style="flex:1;min-width:260px;padding:10px 12px;font-size:12.5px;background:#ffffff;border:1px solid var(--hairline)">npx github:oriesmith152-ops/mcpguard scan</code>
          <button class="btn btn-ghost" id="copyInstallBtn" onclick="copyInstallCmd()" data-i18n="copyBtn">Copy command</button>
        </div>
        <div class="sub-meta" style="margin-top:8px">
          <span data-i18n="cliAltPrefix">Python (uvx, zero clone):</span> <code id="uvxCmdBox">uvx --from git+https://github.com/oriesmith152-ops/mcpguard mcpguard scan</code> ·
          <span data-i18n="cliClonePrefix">Or clone:</span> <code>git clone https://github.com/oriesmith152-ops/mcpguard.git &amp;&amp; cd mcpguard &amp;&amp; python3 cli.py scan</code>
        </div>
      </div>
      <div id="repoResult" style="margin-top:16px"></div>
    </div>
  </section>

  <section class="screen">
    <div class="screen-head">
      <div class="eyebrow">Measured Reality</div>
      <h2>Real local telemetry. Zero guesswork.</h2>
      <p data-i18n="pNote">Measured on one heavily configured development machine. If all 44,022 schema tokens were loaded for 2,500 agent turns, that would be roughly 110 million tokens of schema overhead before the model does any useful work. Your setup will differ—measure it.</p>
    </div>
    <div class="proof-bar">
      <div class="proof-item" data-i18n="p1">42 local MCP/config/skill targets scanned in 0.12s</div>
      <div class="proof-item" data-i18n="p2">44,022 schema tokens found on one development machine</div>
      <div class="proof-item" data-i18n="p3">10 legitimate capabilities disclosed</div>
      <div class="proof-item" data-i18n="p4">1 unpinned remote dependency flagged · 0 false FAILs</div>
    </div>
  </section>

  <section class="screen">
    <div class="screen-head">
      <div class="eyebrow">Three-Layer Audit</div>
      <h2 data-i18n="layerTitle">Not every powerful tool is malicious. MCPGuard knows the difference.</h2>
      <p data-i18n="layerFoot">A shell tool is not automatically a backdoor. A filesystem tool is not automatically ransomware. MCPGuard separates real attack patterns from powerful-but-legitimate capabilities, so you can make an informed decision instead of chasing false alarms.</p>
    </div>
    <div class="glass-card" style="overflow-x:auto">
      <table>
        <thead><tr><th style="width:20%">Layer</th><th>What it means</th><th style="width:28%">Effect on score</th></tr></thead>
        <tbody>
          <tr><td><span class="pill FAIL">Security</span></td><td data-i18n="lSec">Tool poisoning, indirect prompt injection, credential access, curl | sh, hidden Unicode, unpinned npx -y / uvx, and silent content drift after installation</td><td data-i18n="lSecEff">Affects the security score</td></tr>
          <tr><td><span class="pill INFO">Capability</span></td><td data-i18n="lCap">Legitimate shell, clipboard, filesystem, and network permissions, shown with matched line numbers</td><td data-i18n="lCapEff">Disclosed, never treated as a FAIL by itself</td></tr>
          <tr><td><span class="pill COST">Cost (Token Tax)</span></td><td data-i18n="lCost">The context tokens consumed by each MCP schema on every relevant agent turn</td><td data-i18n="lCostEff">Shown separately so you can remove bloated tools</td></tr>
        </tbody>
      </table>
    </div>
  </section>

  <section class="screen">
    <div class="screen-head">
      <div class="eyebrow">Rug-Pull Baseline Protection</div>
      <h2 data-i18n="rugTitle">The version you reviewed may not be the version your agent runs tomorrow.</h2>
      <p data-i18n="rugBody">MCPGuard Pro creates a local SQLite baseline for installed MCP servers and skills. If their content silently changes after installation, you get an alert before trusting the new version.</p>
    </div>
    <div class="glass-card" style="overflow-x:auto">
      <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:12px;margin-bottom:16px">
        <strong style="font-size:16px;letter-spacing:-0.015em" data-i18n="localTitle">Live Local Machine 3-Layer Audit</strong>
        <span id="scanTime" class="sub-meta"></span>
      </div>
      <table>
        <thead><tr><th style="width:22%">Target</th><th style="width:12%">Safety</th><th style="width:12%">Token Tax</th><th style="width:27%">Security</th><th>Capability &amp; Cost</th></tr></thead>
        <tbody id="targetRows"></tbody>
      </table>
    </div>
  </section>

  <section class="screen" id="pricing">
    <div class="screen-head">
      <div class="eyebrow">Transparent Pricing</div>
      <h2 data-i18n="priceTitle">Pricing — Local Buyout for Indie Devs, Subscription for Team Governance</h2>
      <p>Local scanning stays one-time. Ongoing team rules and CI governance stay sustainable.</p>
    </div>
    <div class="pricing">
      <div class="tier">
        <h3>Free</h3>
        <div class="price">$0</div>
        <ul>
          <li>Open-source CLI (scans stay 100% local)</li>
          <li>Online public repository summary</li>
          <li>Dated README SVG report badge</li>
          <li>Full line-by-line report by email</li>
        </ul>
        <a class="btn btn-ghost" href="#repoInput">Run a free scan</a>
      </div>
      <div class="tier featured">
        <h3>Pro <span class="tag">72H EARLY BIRD</span></h3>
        <div class="price" id="proPrice">$29 early bird, then $39 one-time</div>
        <div id="cnProPrice" style="font-size:13.5px;color:var(--muted);font-weight:600">国内 72 小时早鸟价 ¥99（正式价 ¥149 买断）</div>
        <ul>
          <li>Everything in Free + Cross-agent batch scanning</li>
          <li>Persistent SQLite <strong>Rug-Pull baseline alerts</strong></li>
          <li>Offline signed Ed25519 license key</li>
          <li>Full line-by-line JSON &amp; Markdown export</li>
        </ul>
        <a class="btn btn-pro" id="proBuyBtn" href="#" target="_blank" onclick="trackCheckout('pro')">Get Pro for $29 →</a>
        <a class="btn btn-ghost" id="cnProBuyBtn" href="https://afdian.com/item/fadbabc8028711f28415525400c8052f" target="_blank" onclick="trackCheckout('pro_cn')">国内爱发电 72 小时早鸟 ¥99（正式价 ¥149）→</a>
      </div>
      <div class="tier">
        <h3>Team</h3>
        <div class="price" id="teamPrice">$99/repository/month or $15/user/month</div>
        <ul>
          <li>GitHub Actions PR gate (<code>action.yml</code>)</li>
          <li>SARIF 2.1.0 output for GitHub Security Tab</li>
          <li>Cloud threat rule updates</li>
          <li>Team allowlists &amp; audit logs</li>
        </ul>
        <a class="btn" id="teamBuyBtn" href="#" target="_blank" onclick="trackCheckout('team')">Request Team access →</a>
      </div>
    </div>

    <div id="manualAuditCard" class="manual-card">
      <div style="flex:1;min-width:260px">
        <div style="font-size:17px;font-weight:700;letter-spacing:-0.02em;color:var(--text)">人工审计 ¥299 快速档 <span class="tag" style="margin-left:8px">48H FAST TRACK</span></div>
        <div style="font-size:14px;color:var(--muted);margin-top:8px;line-height:1.6">
          适合装了 5+ 个第三方 MCP Server / Skill、想在 48 小时内拿到<strong style="color:var(--text)">人工逐行安全复核 + 权限收紧建议 + Schema Token 瘦身清单</strong>的开发者或小团队。仅审计你指定的公开仓库或脱敏配置（绝不要求上传本地私钥与生产代码；提供逐行证据而非“绝对安全”认证）。
        </div>
      </div>
      <div style="display:flex;flex-direction:column;align-items:flex-end;gap:8px">
        <div style="font-size:24px;font-weight:700;letter-spacing:-0.025em;color:var(--text)">¥299 <span style="font-size:13px;color:var(--muted);font-weight:500">/ 次</span></div>
        <a class="btn btn-pro" id="manualAuditBtn" href="https://afdian.com/item/af2b4d3e02a311f2af92525400c8052f" target="_blank" onclick="trackCheckout('manual_audit_299')">预约人工审计 ¥299 快速档 →</a>
      </div>
    </div>

    <div class="glass-card" style="margin-top:20px;padding:24px">
      <div style="font-size:13.5px;color:#424245;line-height:1.65">
        <strong style="color:var(--text)">Digital Delivery &amp; Activation:</strong> MCPGuard Pro is a one-time digital license ($29 early bird, then $39 one-time). After checkout via Dodo Payments, your offline-verifiable Ed25519 license key (<code>MCPG-PRO-...</code>, containing zero personal data) is delivered immediately by email and on the order confirmation page. Activate offline with <code>mcpguard license --activate &lt;KEY&gt;</code>. Backed by our <a href="/refund">7-Day Full Refund Policy</a> · Support: <a href="mailto:oriesmith152@gmail.com">oriesmith152@gmail.com</a>.
      </div>
      <div class="sub-meta" style="margin-top:8px">Badge policy: Add a dated MCPGuard scan badge to your README. It links to the underlying report—it is not a "certified safe" claim.</div>
      <div style="margin-top:16px;padding-top:16px;border-top:1px solid var(--hairline);display:flex;gap:12px;align-items:center;flex-wrap:wrap">
        <input type="text" id="licInput" placeholder="Paste your MCPG-PRO-... license key to activate" style="max-width:440px" />
        <button class="btn btn-pro" onclick="activateLic()">Activate License</button>
        <span id="licMsg" style="font-size:13px;color:#1b7f37;font-weight:600"></span>
      </div>
    </div>
  </section>

  <section class="screen">
    <div class="screen-head">
      <div class="eyebrow">Questions &amp; Boundaries</div>
      <h2 data-i18n="faqTitle">FAQ (Honest Engineering Answers)</h2>
      <p>Clear trade-offs and explicit limits, documented openly.</p>
    </div>
    <div class="glass-card">
      <div id="faqList"></div>
    </div>
  </section>

  <footer>
    <div>MCPGuard · Audit the tools your agent trusts.</div>
    <div style="display:flex;gap:16px;flex-wrap:wrap">
      <a href="/token-check">Token 账单体检</a>
      <a href="/tools">实测工具</a>
      <a href="/ai-check">AI 小白体检</a>
      <a href="/privacy">Privacy Policy</a>
      <a href="/terms">Terms of Service</a>
      <a href="/refund">7-Day Refund Policy</a>
      <a href="/limitations">Known Limitations</a>
      <a id="supportLink" href="mailto:oriesmith152@gmail.com">Support: <span id="supportEmailTxt">oriesmith152@gmail.com</span></a>
    </div>
  </footer>
</div>

<script>
let lang = 'en';
let lastScannedRepo = '';
const UTM = new URLSearchParams(location.search).get('utm_source') || 'direct';

const COPY = {
  en: {
    navPro:'Get Pro ($29)', eyebrow:'For Claude Code, Cursor, Codex and Antigravity power users',
    h1:'Know what your MCP servers can do—before your agent does.',
    sub:'MCPGuard audits third-party MCP servers and AI skills for prompt injection, credential theft patterns, unsafe remote execution, silent post-install changes, and the hidden token cost of oversized tool schemas.',
    scanBtn:'Scan this repo', localBtn:'Scan local machine',
    inputNote:'Free summary. No installation. The online checker only reads the public repository you submit. For local configs and private code, use the open-source CLI—scans stay on your machine.',
    cliTitle:'⚡ One-line local scan (zero clone · 100% local, zero upload)',
    copyBtn:'Copy command', cliAltPrefix:'Python (uvx, zero clone):', cliClonePrefix:'Or clone:',
    p1:'42 local MCP/config/skill targets scanned in 0.12s', p2:'44,022 schema tokens found on one development machine',
    p3:'10 legitimate capabilities disclosed', p4:'1 unpinned remote dependency flagged · 0 false FAILs',
    pNote:'Measured on one heavily configured development machine. If all 44,022 schema tokens were loaded for 2,500 agent turns, that would be roughly 110 million tokens of schema overhead before the model does any useful work. Your setup will differ—measure it.',
    layerTitle:'Not every powerful tool is malicious. MCPGuard knows the difference.',
    lSec:'Tool poisoning, indirect prompt injection, credential access, curl | sh, hidden Unicode, unpinned npx -y / uvx, and silent content drift after installation', lSecEff:'Affects the security score',
    lCap:'Legitimate shell, clipboard, filesystem, and network permissions, shown with matched line numbers', lCapEff:'Disclosed, never treated as a FAIL by itself',
    lCost:'The context tokens consumed by each MCP schema on every relevant agent turn', lCostEff:'Shown separately so you can remove bloated tools',
    layerFoot:'A shell tool is not automatically a backdoor. A filesystem tool is not automatically ransomware. MCPGuard separates real attack patterns from powerful-but-legitimate capabilities, so you can make an informed decision instead of chasing false alarms.',
    rugTitle:'The version you reviewed may not be the version your agent runs tomorrow.',
    rugBody:'MCPGuard Pro creates a local SQLite baseline for installed MCP servers and skills. If their content silently changes after installation, you get an alert before trusting the new version.',
    localTitle:'Live Local Machine 3-Layer Audit', priceTitle:'Pricing — Local Buyout for Indie Devs, Subscription for Team Governance', faqTitle:'FAQ (Honest Engineering Answers)',
    faqs: [
      ['1. Will MCPGuard flag every shell or filesystem tool as malware?', 'No. Legitimate capabilities are disclosed in the Capability layer with matched line numbers. They do not become a FAIL merely because a tool is powerful. Security findings are reserved for poisoning, credential access, unsafe execution, hidden instructions, supply-chain risk, or silent drift.'],
      ['2. Can static scanning prove an MCP server is safe?', 'No, and MCPGuard does not claim otherwise. Static analysis cannot fully observe runtime behavior, dynamically generated instructions, remote payloads, or every obfuscation technique. That is why we publish KNOWN_LIMITATIONS.md and show evidence with line numbers instead of a meaningless "100% safe" badge.'],
      ['3. Does MCPGuard upload my code or configuration?', 'The local CLI scans on your machine and does not upload your local code or configuration. The online checker reads only the public GitHub repository you explicitly submit.'],
      ['4. If the CLI is open source, why pay for Pro?', 'The open-source scanner is the trust layer. Pro adds cross-agent batch scanning, persistent Rug-Pull baselines, full report export, and an offline signed license. Team adds CI enforcement, SARIF output, shared allowlists, audit logs, and cloud rule updates.'],
      ['5. What does "token tax" actually mean?', 'MCP tool definitions consume context. In one real test, 42 local targets exposed 44,022 schema tokens. If all of them were loaded across 2,500 turns, the schema overhead alone would be ~110M tokens. Actual usage depends on your client, tool selection, and caching—MCPGuard itemizes the per-tool cost.']
    ]
  },
  zh: {
    navPro:'早鸟 Pro ¥99', eyebrow:'为 Claude Code、Cursor、Codex 与 Antigravity 重度用户而做',
    h1:'在 Agent 执行之前，先知道你的 MCP Server 能做什么。',
    sub:'MCPGuard 审计第三方 MCP Server 与 AI Skill 中的工具投毒、间接提示注入、窃密模式、危险远程执行、安装后静默篡改，以及臃肿工具 Schema 带来的隐藏 Token 成本。',
    scanBtn:'开始体检', localBtn:'扫描本机配置',
    inputNote:'免费查看概要分，无需安装。在线体检只读取你主动提交的公开仓库；本地配置与私有代码请使用开源 CLI，扫描全程在本机完成。',
    cliTitle:'⚡ 一行命令扫描本机 MCP / Skill（免 git clone · 本地扫描零上传）',
    copyBtn:'复制命令', cliAltPrefix:'Python 零 clone（uvx）：', cliClonePrefix:'或传统 clone：',
    p1:'42 个本地 MCP/Config/Skill，0.12 秒完成扫描', p2:'检出 44,022 Token 的 Schema 定义',
    p3:'10 项正常权限被如实披露', p4:'1 项未锁定版本远程依赖风险 · 该次测试零误报 FAIL',
    pNote:'数据来自一台重度配置的开发机。若 44,022 Token 的 Schema 被全量加载并运行 2,500 轮，仅定义本身就约消耗 1.1 亿 Token。你的实际消耗取决于客户端、工具选择与缓存机制——先测，再决定保留哪些工具。',
    layerTitle:'三层透明审计，不把正常开发工具误报成木马。',
    lSec:'工具投毒、间接提示注入、SSH/AWS/钥匙串窃密、curl | sh、零宽 Unicode 隐写、未锁定版本 npx -y/uvx、安装后静默漂移', lSecEff:'影响安全评分',
    lCap:'合法的 Shell、剪贴板、文件写入与网络权限，标注匹配行号', lCapEff:'只披露，不单独触发 FAIL',
    lCost:'逐个计算每个 MCP Schema 每轮占用的上下文 Token', lCostEff:'帮你清掉长期占位的臃肿工具',
    layerFoot:'有 Shell 权限不等于后门，能写文件不等于勒索软件。MCPGuard 将真实攻击特征与正常高权限彻底拆开，让你看清证据而不是疲于处理误报。',
    rugTitle:'你今天审查过的版本，明天可能已经被静默改写。',
    rugBody:'MCPGuard Pro 在本地 SQLite 为已安装的 MCP Server 和 Skill 建立基线指纹。一旦安装后内容静默变化，立刻触发 Rug-Pull 告警。',
    localTitle:'本机三层实时审计结果', priceTitle:'定价 — 本地功能一次买断 · 团队治理按月订阅', faqTitle:'常见问题（坦诚工程解答）',
    faqs: [
      ['1. 有 Shell 或文件权限就会被判为木马吗？', '不会。正常权限进入 Capability 层，只披露能力与行号，不单独触发 FAIL。Security 层只处理投毒、窃密、危险执行、隐藏指令、供应链与静默篡改等真实风险模式。'],
      ['2. 静态扫描能证明一个 MCP Server 绝对安全吗？', '不能，MCPGuard 也不会这样承诺。静态扫描无法完整观察运行时行为、远程载荷和所有混淆手法。项目公开了 KNOWN_LIMITATIONS.md，报告提供证据与行号，而不是发一个「100% 安全」的假徽章。'],
      ['3. 会上传我的代码和配置吗？', '本地 CLI 全程在本机扫描，不上传本地代码与配置。在线体检只读取你主动提交的公开 GitHub 仓库；不要提交私有仓库地址、密钥或凭证。'],
      ['4. CLI 已经开源，为什么还要买 Pro？', '开源扫描器负责建立信任；Pro 面向安装了大量 MCP 与 Skill 的重度用户，提供跨 Agent 批量扫描、Rug-Pull 持久基线、完整报告导出和离线签名授权。Team 则提供 CI 门禁、SARIF、团队白名单、审计日志与云端规则更新。'],
      ['5. 44,022 Token 是怎么算出 1.1 亿的？', '这是条件估算：44,022 × 2,500 轮 ≈ 1.1 亿。实际消耗取决于客户端是否全量加载、工具筛选和缓存机制。MCPGuard 的价值是把每个工具的固定成本摆出来，让你决定谁值得长期占用上下文。']
    ]
  }
};

function renderLang() {
  const c = COPY[lang];
  document.querySelectorAll('[data-i18n]').forEach(el => {
    const k = el.getAttribute('data-i18n');
    if (c[k]) el.textContent = c[k];
  });
  document.getElementById('faqList').innerHTML = c.faqs.map(f => `<div class="faq"><h3>${f[0]}</h3><p>${f[1]}</p></div>`).join('');
}
function toggleLang() { lang = lang === 'en' ? 'zh' : 'en'; renderLang(); }
async function trackCheckout(plan) {
  fetch('/api/utm-event', {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({event:'checkout_click', utm_source:UTM, meta:plan})});
}
async function boot() {
  renderLang();
  const [scanRes, cfgRes, licRes] = await Promise.all([fetch('/api/scan'), fetch('/api/config'), fetch('/api/license')]);
  render(await scanRes.json());
  const cfg = await cfgRes.json();
  document.getElementById('proPrice').textContent = cfg.pro_price;
  if (cfg.cn_pro_price) document.getElementById('cnProPrice').textContent = '国内 ' + cfg.cn_pro_price;
  document.getElementById('teamPrice').textContent = cfg.team_price;
  document.getElementById('proBuyBtn').href = cfg.pro_checkout_url;
  document.getElementById('cnProBuyBtn').href = cfg.cn_checkout_url;
  document.getElementById('teamBuyBtn').href = cfg.team_checkout_url;
  if (cfg.manual_audit_checkout_url && /^https?:\/\//.test(cfg.manual_audit_checkout_url)) {
    document.getElementById('manualAuditBtn').href = cfg.manual_audit_checkout_url;
  }
  document.getElementById('ghLink').href = cfg.github_repo_url;
  if (cfg.install_command) document.getElementById('installCmdBox').textContent = cfg.install_command;
  if (cfg.uvx_install_command) document.getElementById('uvxCmdBox').textContent = cfg.uvx_install_command;
  document.getElementById('supportLink').href = 'mailto:' + cfg.support_email;
  document.getElementById('supportEmailTxt').textContent = cfg.support_email;
  const lic = await licRes.json();
  if (lic.active) document.getElementById('tierBadge').textContent = lic.tier + ' ACTIVATED ✅';
}
async function rescan() { render(await (await fetch('/api/scan', {method:'POST'})).json()); }
function render(r) {
  document.getElementById('scanTime').textContent = `${r.summary.targets_count} targets · ${r.rules_count} rules · Leads: ${r.summary.email_leads}`;
  document.getElementById('targetRows').innerHTML = r.targets.slice(0, 18).map(t => `
    <tr>
      <td><strong>${t.id}</strong><br><code style="font-size:10px">${t.kind} · ${t.sha256}</code></td>
      <td><span class="pill ${t.grade}">${t.grade}</span> <strong>${t.safety_score}/100</strong></td>
      <td><strong>${t.token_tax.toLocaleString()}</strong> tok</td>
      <td>${t.security_findings.length ? t.security_findings.map(f => `<div style="margin:4px 0;font-size:12.5px"><span class="pill ${f.severity}">${f.severity}</span> L${f.line}: ${f.message}</div>`).join('') : '<span style="color:#1b7f37;font-weight:600">Clean</span>'}</td>
      <td>${[...t.cost_notes, ...t.capability_notes].map(f => `<div style="margin:4px 0;font-size:12px;color:#515154"><span class="pill ${f.severity}">${f.severity}</span> ${f.message}</div>`).join('') || '<span style="color:var(--muted)">—</span>'}</td>
    </tr>
  `).join('');
}
async function scanRepo() {
  const v = document.getElementById('repoInput').value.trim();
  if (!v) return;
  const box = document.getElementById('repoResult');
  box.innerHTML = '<div style="color:var(--blue);font-weight:600">Auditing public repository across Security, Capability &amp; Cost layers...</div>';
  const d = await (await fetch('/api/scan-repo', {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({repo:v, utm_source:UTM})})).json();
  if (d.error) { box.innerHTML = `<div style="color:#c81e1e;font-weight:600">${d.error}</div>`; return; }
  lastScannedRepo = d.repo;
  const isZh = lang === 'zh';
  box.innerHTML = `
    <div style="background:rgba(255,255,255,0.82);border:1px solid var(--hairline);border-radius:16px;padding:20px">
      <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px">
        <div><strong>${d.repo}</strong> ★${d.stars} · Audited ${d.scanned_files.length} files</div>
        <div style="display:flex;gap:6px;flex-wrap:wrap">
          <span class="pill ${d.grade}">${d.grade} · Safety ${d.safety_score}/100</span>
          <span class="pill COST">Schema Tax: ${d.schema_detected ? d.token_tax.toLocaleString() + ' tok' : 'N/A (0 schema)'}</span>
          ${d.doc_token_size ? `<span class="pill INFO">Docs: ${d.doc_token_size.toLocaleString()} tok</span>` : ''}
          <span class="pill INFO">${d.capability_count} Capabilities</span>
        </div>
      </div>
      <div class="gate-box" id="emailGate">
        <div style="font-weight:700;margin-bottom:6px;color:var(--text)">${isZh ? '概要分已生成，解锁逐行完整报告。' : 'Your summary is ready. Unlock the line-by-line report.'}</div>
        <div style="font-size:13px;color:var(--muted);margin-bottom:12px">${isZh ? '查看每个命中文件与行号、判定理由、正常权限披露、每个工具的 Token 占用，以及应该优先修复什么。' : 'See every matched file and line, why it was flagged, which permissions are legitimate, how many tokens each tool schema consumes, and exactly what to fix first.'}</div>
        <div class="bar">
          <input type="email" id="leadEmail" placeholder="you@company.com" />
          <button class="btn btn-pro" onclick="unlockFullReport()">${isZh ? '发送完整报告' : 'Send my full report'}</button>
        </div>
        <div style="font-size:11px;color:var(--muted);margin-top:8px">${isZh ? '只发送报告和少量 MCP 安全动态，不发垃圾邮件，可随时退订。我们不会索取你的源代码、API Key 或本地配置文件。' : 'One report, plus occasional MCP security findings. No spam. Unsubscribe anytime. We never ask for your source code, API keys, or local configuration files.'}</div>
      </div>
      <div id="fullReportBox" style="margin-top:10px"></div>
      <div class="badge-box">
        <img src="/badge/${d.repo}.svg" alt="MCPGuard Report Badge" />
        <code style="flex:1;overflow:auto">${d.badge_markdown.replace(/</g,'&lt;')}</code>
        <button class="btn btn-ghost" onclick="navigator.clipboard.writeText('${d.badge_markdown.replace(/'/g,"\\'")}');this.textContent='Copied ✅'">Copy Dated Badge</button>
      </div>
    </div>`;
}
async function copyInstallCmd() {
  const txt = document.getElementById('installCmdBox').textContent.trim();
  try { await navigator.clipboard.writeText(txt); } catch (e) {}
  const btn = document.getElementById('copyInstallBtn');
  btn.textContent = lang === 'zh' ? '已复制 ✅' : 'Copied ✅';
  setTimeout(() => { btn.textContent = COPY[lang].copyBtn; }, 1800);
}
async function unlockFullReport() {
  const email = document.getElementById('leadEmail').value.trim();
  const d = await (await fetch('/api/unlock-report', {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({email, repo:lastScannedRepo, utm_source:UTM, lang})})).json();
  if (d.error) { alert(d.error); return; }
  document.getElementById('emailGate').style.display = 'none';
  const r = d.report;
  const repUrl = d.report_url || '';
  const tokMatch = repUrl.match(/\/report\/([^/?#]+)/);
  const tok = tokMatch ? tokMatch[1] : '';
  const shareLinks = tok ? `
    <div style="margin:10px 0;display:flex;gap:8px;flex-wrap:wrap;align-items:center">
      <a class="btn btn-pro" href="/report/${tok}" target="_blank">${lang === 'zh' ? '打开完整报告与分享图 →' : 'Open Report & Share Cards →'}</a>
      <a class="btn btn-ghost" href="/report/${tok}/card/xhs.svg?download=1">${lang === 'zh' ? '下载小红书 3:4 分享图' : 'Download 3:4 Card (XHS)'}</a>
      <a class="btn btn-ghost" href="/report/${tok}/card/x.svg?download=1">${lang === 'zh' ? '下载 X 16:9 分享图' : 'Download 16:9 Card (X)'}</a>
    </div>` : '';
  document.getElementById('fullReportBox').innerHTML = `
    <div style="color:#1b7f37;font-weight:700;margin-bottom:8px">Full Line-by-Line Report Unlocked (files: ${(r.scanned_files || []).join(', ')})</div>
    ${shareLinks}
    ${(r.findings || []).length ? r.findings.map(f => `<div style="margin:6px 0;font-size:13px"><span class="pill ${f.severity}">${f.layer}:${f.severity}</span> L${f.line} <strong>${f.rule}</strong> — ${f.message} <code>${f.evidence}</code></div>`).join('') : '<div style="color:#1b7f37">Zero security threats or warnings detected.</div>'}
  `;
}
async function activateLic() {
  const k = document.getElementById('licInput').value.trim();
  const d = await (await fetch('/api/license/activate', {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({key:k})})).json();
  if (d.valid) {
    document.getElementById('licMsg').style.color = '#1b7f37';
    document.getElementById('licMsg').textContent = `Activated ${d.tier} (${d.id})`;
    document.getElementById('tierBadge').textContent = d.tier + ' ACTIVATED';
  } else {
    document.getElementById('licMsg').style.color = '#c81e1e';
    document.getElementById('licMsg').textContent = d.error || 'Invalid key';
  }
}
boot();
</script>
</body>
</html>"""


class Handler(BaseHTTPRequestHandler):
    def _send(self, code, body, ctype="application/json; charset=utf-8", extra_headers=None):
        raw = body.encode("utf-8") if isinstance(body, str) else body
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(raw)))
        if extra_headers:
            for k, v in extra_headers.items():
                self.send_header(k, v)
        self.end_headers()
        self.wfile.write(raw)

    def log_message(self, fmt, *args):
        pass

    def _json_body(self):
        n = int(self.headers.get("Content-Length", "0"))
        return json.loads(self.rfile.read(n).decode("utf-8", errors="ignore") or "{}") if n else {}

    def do_GET(self):
        u = urlparse(self.path)
        p = u.path
        qs = parse_qs(u.query)
        utm = qs.get("utm_source", ["direct"])[0]
        if p == "/":
            is_test = qs.get("test", ["0"])[0] == "1"
            MCPGuardDB(DB_PATH).log_utm_event("visit", utm, qs.get("utm_campaign", [""])[0], is_test=is_test)
            self._send(200, INDEX_HTML, "text/html; charset=utf-8")
        elif p == "/robots.txt":
            cfg = load_checkout_config()
            dom = cfg["domain"].rstrip("/")
            txt = f"User-agent: *\nAllow: /\nDisallow: /api/\nSitemap: {dom}/sitemap.xml\n"
            self._send(200, txt, "text/plain; charset=utf-8")
        elif p == "/sitemap.xml":
            cfg = load_checkout_config()
            dom = cfg["domain"].rstrip("/")
            pages = [
                ("/", "1.0", "daily"),
                ("/token-check", "0.9", "weekly"),
                ("/ai-check", "0.8", "weekly"),
                ("/tools", "0.7", "weekly"),
                ("/limitations", "0.7", "monthly"),
                ("/privacy", "0.4", "monthly"),
                ("/terms", "0.4", "monthly"),
                ("/refund", "0.5", "monthly"),
            ]
            urls = "".join(
                f"  <url><loc>{dom}{path}</loc><changefreq>{freq}</changefreq><priority>{prio}</priority></url>\n"
                for path, prio, freq in pages
            )
            xml = f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{urls}</urlset>\n'
            self._send(200, xml, "application/xml; charset=utf-8")
        elif p in ("/og-zh.png", "/og-en.png"):
            img_path = os.path.join(BASE_DIR, "static", p.lstrip("/"))
            if os.path.isfile(img_path):
                with open(img_path, "rb") as fh:
                    raw_img = fh.read()
                self._send(200, raw_img, "image/png", extra_headers={"Cache-Control": "public, max-age=86400"})
            else:
                self._send(404, json.dumps({"error": "OG image not found"}))
        elif p in ("/token-check", "/token-audit"):
            is_test = qs.get("test", ["0"])[0] == "1"
            MCPGuardDB(DB_PATH).log_utm_event("token_check_visit", utm, "", is_test=is_test)
            self._send(200, render_token_check_html(load_checkout_config()), "text/html; charset=utf-8")
        elif p in ("/ai-check", "/ai-check/douyin", "/ai-check/dy", "/ai-check/xhs", "/ai-check/xiaohongshu"):
            is_test = qs.get("test", ["0"])[0] == "1"
            raw_src = qs.get("utm_source", [""])[0] or qs.get("channel", [""])[0] or qs.get("from", [""])[0]
            if not raw_src:
                if p in ("/ai-check/douyin", "/ai-check/dy"):
                    raw_src = "douyin"
                elif p in ("/ai-check/xhs", "/ai-check/xiaohongshu"):
                    raw_src = "xiaohongshu"
            norm_src = normalize_utm_source(raw_src, referer=self.headers.get("Referer", ""))
            meta_parts = [
                f"c={qs.get('utm_campaign', [''])[0]}" if qs.get("utm_campaign", [""])[0] else "",
                f"m={qs.get('utm_medium', [''])[0]}" if qs.get("utm_medium", [""])[0] else "",
                f"p={qs.get('utm_content', [''])[0]}" if qs.get("utm_content", [""])[0] else "",
            ]
            meta = ";".join(x for x in meta_parts if x)
            MCPGuardDB(DB_PATH).log_utm_event("ai_check_visit", norm_src, meta, is_test=is_test)
            self._send(200, render_ai_check_html(load_checkout_config()), "text/html; charset=utf-8")
        elif p == "/tools":
            is_test = qs.get("test", ["0"])[0] == "1"
            MCPGuardDB(DB_PATH).log_utm_event("tools_visit", utm, "", is_test=is_test)
            self._send(200, render_tested_tools_html(load_checkout_config()), "text/html; charset=utf-8")
        elif p == "/limitations":
            txt = open(LIMITATIONS_PATH, encoding="utf-8").read() if os.path.isfile(LIMITATIONS_PATH) else "N/A"
            body = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Known Limitations — MCPGuard</title>
<style>body{{margin:0;background:radial-gradient(60% 45% at 20% 0%,rgba(204,224,248,.45),transparent 70%),#f5f5f7;color:#1d1d1f;font-family:-apple-system,BlinkMacSystemFont,"SF Pro Display","PingFang SC",sans-serif;line-height:1.65}}.wrap{{max-width:860px;margin:48px auto;padding:0 24px}}.card{{background:rgba(255,255,255,.76);backdrop-filter:saturate(180%) blur(24px);-webkit-backdrop-filter:saturate(180%) blur(24px);border:1px solid rgba(255,255,255,.9);border-radius:24px;padding:32px;box-shadow:inset 0 1px 0 #fff,0 16px 40px rgba(29,29,31,.06)}}pre{{margin:0;white-space:pre-wrap;font-family:ui-monospace,"SF Mono",Menlo,monospace;font-size:13px;color:#1d1d1f}}a{{color:#0066cc;text-decoration:none}}</style></head><body><div class="wrap"><div class="card"><pre>{html.escape(txt)}</pre><p style="margin:24px 0 0;padding-top:16px;border-top:1px solid #e5e5ea;font-size:13px"><a href="/">← Back to MCPGuard</a></p></div></div></body></html>"""
            self._send(200, body, "text/html; charset=utf-8")
        elif p == "/privacy":
            cfg = load_checkout_config()
            se = cfg["support_email"]
            body = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Privacy Policy — MCPGuard</title>
<style>body{{margin:0;background:radial-gradient(60% 45% at 20% 0%,rgba(204,224,248,.45),transparent 70%),#f5f5f7;font-family:-apple-system,BlinkMacSystemFont,"SF Pro Display","PingFang SC",sans-serif;line-height:1.7;color:#1d1d1f}}.wrap{{max-width:840px;margin:48px auto;padding:0 24px}}.card{{background:rgba(255,255,255,.76);backdrop-filter:saturate(180%) blur(24px);-webkit-backdrop-filter:saturate(180%) blur(24px);border:1px solid rgba(255,255,255,.9);border-radius:24px;padding:40px;box-shadow:inset 0 1px 0 #fff,0 16px 40px rgba(29,29,31,.06)}}h1{{margin-top:0;letter-spacing:-0.03em}}h2{{margin-top:28px;letter-spacing:-0.02em}}p{{color:#424245}}code{{background:rgba(29,29,31,.06);padding:2px 6px;border-radius:6px;font-family:ui-monospace,Menlo,monospace;font-size:12.5px}}hr{{border:none;border-top:1px solid #e5e5ea;margin:24px 0}}a{{color:#0066cc;text-decoration:none}}</style></head><body><div class="wrap"><div class="card">
<h1>Privacy Policy / 隐私政策</h1>
<p><em>Last updated: 2026-12-28 · Product: MCPGuard (<a href="/">https://mcpguard-production-1e3e7264.up.railway.app</a>)</em></p>
<h2>1. Local CLI Scanning (Zero Upload)</h2>
<p>When you run the open-source MCPGuard CLI on your machine, all scanning, baseline hashing, and Ed25519 license verification execute 100% locally. MCPGuard never uploads your local source code, MCP configurations, environment variables, or API keys.</p>
<h2>2. Online Public GitHub Repository Scanner</h2>
<p>The online checker reads only the <strong>public GitHub repository</strong> URL you explicitly submit (public metadata plus up to 8 manifest/entry files). Do not submit private repositories, secrets, or credentials. Public scan summaries and dated report links are stored so your shareable report URL and README SVG badge remain accessible.</p>
<h2>3. Email Addresses &amp; Order Data</h2>
<p>If you enter your email to unlock a line-by-line report, we use it to deliver that report and occasional MCPGuard security updates (unsubscribe anytime). Payments and billing are processed by our Merchant of Record, <strong>Dodo Payments</strong>. We receive order confirmation metadata (payment ID, product, amount, currency, and delivery email) solely to issue and deliver your license key, provide support, and process refunds. We never sell or rent your email address.</p>
<h2>4. Zero PII Inside License Keys</h2>
<p>MCPGuard Pro license keys (<code>MCPG-PRO-...</code>) are signed with asymmetric Ed25519 keys and contain only tier, random license ID, issue date, and expiration—no email address or personal data.</p>
<h2>5. Data Deletion &amp; Contact</h2>
<p>To request deletion of your email or scan record, email <a href="mailto:{se}">{se}</a>.</p>
<hr><p><strong>中文概要：</strong>本地 CLI 全程离线不上传代码与配置；在线体检仅读取你主动提交的公开 GitHub 仓库；邮箱仅用于发送完整报告、交付 License 与必要安全动态，绝不出售；Ed25519 License 内不含邮箱等个人隐私；删除数据或咨询请联系 <a href="mailto:{se}">{se}</a>。</p>
<p><a href="/">← Back to MCPGuard</a> · <a href="/terms">Terms of Service</a> · <a href="/refund">Refund Policy</a> · <a href="/limitations">Known Limitations</a></p>
</div></div></body></html>"""
            self._send(200, body, "text/html; charset=utf-8")
        elif p == "/terms":
            cfg = load_checkout_config()
            se = cfg["support_email"]
            body = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Terms of Service — MCPGuard</title>
<style>body{{margin:0;background:radial-gradient(60% 45% at 20% 0%,rgba(204,224,248,.45),transparent 70%),#f5f5f7;font-family:-apple-system,BlinkMacSystemFont,"SF Pro Display","PingFang SC",sans-serif;line-height:1.7;color:#1d1d1f}}.wrap{{max-width:840px;margin:48px auto;padding:0 24px}}.card{{background:rgba(255,255,255,.76);backdrop-filter:saturate(180%) blur(24px);-webkit-backdrop-filter:saturate(180%) blur(24px);border:1px solid rgba(255,255,255,.9);border-radius:24px;padding:40px;box-shadow:inset 0 1px 0 #fff,0 16px 40px rgba(29,29,31,.06)}}h1{{margin-top:0;letter-spacing:-0.03em}}h2{{margin-top:28px;letter-spacing:-0.02em}}p,li{{color:#424245}}code{{background:rgba(29,29,31,.06);padding:2px 6px;border-radius:6px;font-family:ui-monospace,Menlo,monospace;font-size:12.5px}}hr{{border:none;border-top:1px solid #e5e5ea;margin:24px 0}}a{{color:#0066cc;text-decoration:none}}</style></head><body><div class="wrap"><div class="card">
<h1>Terms of Service / 服务条款</h1>
<p><em>Last updated: 2026-12-28 · Support: <a href="mailto:{se}">{se}</a></em></p>
<h2>1. What MCPGuard Provides</h2>
<p>MCPGuard is a static analysis and configuration auditing tool for Model Context Protocol (MCP) servers and AI Skills. It separates Security findings, Capability disclosures, and Schema Token Tax.</p>
<h2>2. Pricing, Billing &amp; Digital Delivery</h2>
<ul>
  <li><strong>Free ($0):</strong> Open-source local CLI, online public repository summary, dated README SVG badge, and email-unlocked full report.</li>
  <li><strong>Pro ($29 early bird, then $39 one-time):</strong> Individual personal license for cross-agent batch scanning, local SQLite Rug-Pull baseline alerts, full report export, and an offline Ed25519 license key (<code>MCPG-PRO-...</code>) delivered electronically after payment via Dodo Payments.</li>
  <li><strong>Team ($99/repository/month or $15/user/month):</strong> CI enforcement (GitHub Actions + SARIF 2.1.0), cloud rule updates, shared allowlists, and audit logs.</li>
</ul>
<p>Dodo Payments acts as Merchant of Record for international checkout, tax handling, and invoicing. Pro licenses are for your own development machines and may not be resold or shared publicly.</p>
<h2>3. Important Security Disclaimer &amp; Known Limitations</h2>
<p>MCPGuard is a static analysis aid—it <strong>cannot</strong> prove that any MCP server or skill is safe at runtime, observe dynamic remote payloads, or catch every obfuscation technique. Dated README badges link to a point-in-time scan report and are <strong>not</strong> a "certified safe" warranty. Please review <a href="/limitations">KNOWN_LIMITATIONS.md</a> before trusting third-party tools.</p>
<h2>4. Refunds &amp; Contact</h2>
<p>All Pro purchases are covered by our <a href="/refund">7-Day Full Refund Policy</a>. After a refund is completed, the associated license may be deactivated. Questions or legal notices: <a href="mailto:{se}">{se}</a>.</p>
<hr><p><strong>中文概要：</strong>MCPGuard 为静态分析与配置审计工具，不提供“绝对安全”运行时担保（详见 <a href="/limitations">KNOWN_LIMITATIONS.md</a>）。海外收款与税务由 Dodo Payments 代理（$29 早鸟 / $39 正式价）；国内支持通过爱发电购买（72 小时早鸟价 ¥99 / 正式价 ¥149）。Pro 为个人一次性买断数字授权，交付离线 Ed25519 密钥；享 7 天全额退款，联系邮箱 <a href="mailto:{se}">{se}</a>。</p>
<p><a href="/">← Back to MCPGuard</a> · <a href="/privacy">Privacy Policy</a> · <a href="/refund">Refund Policy</a> · <a href="/limitations">Known Limitations</a></p>
</div></div></body></html>"""
            self._send(200, body, "text/html; charset=utf-8")
        elif p == "/refund":
            cfg = load_checkout_config()
            se = cfg["support_email"]
            body = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>7-Day Refund Policy — MCPGuard</title>
<style>body{{margin:0;background:radial-gradient(60% 45% at 20% 0%,rgba(204,224,248,.45),transparent 70%),#f5f5f7;font-family:-apple-system,BlinkMacSystemFont,"SF Pro Display","PingFang SC",sans-serif;line-height:1.7;color:#1d1d1f}}.wrap{{max-width:840px;margin:48px auto;padding:0 24px}}.card{{background:rgba(255,255,255,.76);backdrop-filter:saturate(180%) blur(24px);-webkit-backdrop-filter:saturate(180%) blur(24px);border:1px solid rgba(255,255,255,.9);border-radius:24px;padding:40px;box-shadow:inset 0 1px 0 #fff,0 16px 40px rgba(29,29,31,.06)}}h1{{margin-top:0;letter-spacing:-0.03em}}h2{{margin-top:28px;letter-spacing:-0.02em}}p{{color:#424245}}a{{color:#0066cc;text-decoration:none}}</style></head><body><div class="wrap"><div class="card">
<h1>7-Day Full Refund Policy / 7 天无理由全额退款政策</h1>
<p><em>Last updated: 2026-12-28 · Support Email: <a href="mailto:{se}">{se}</a></em></p>
<h2>English</h2>
<p>If MCPGuard Pro does not fit your workflow, email <a href="mailto:{se}">{se}</a> within <strong>7 days of purchase</strong> (including your order email or payment ID) for a <strong>full refund</strong> to your original payment method. No detailed explanation is required.</p>
<p>Once a refund is processed (via Dodo Payments for international orders or your original domestic payment channel), the corresponding license may be deactivated and Pro features should no longer be used. This policy does not limit any statutory refund rights under applicable law.</p>
<h2>中文说明</h2>
<p>购买后 <strong>7 天内</strong>，如果 MCPGuard Pro 不符合你的工作流，发送你的订单邮箱或订单号至 <a href="mailto:{se}">{se}</a> 即可申请<strong>原路全额退款</strong>，无需详细说明理由。退款完成后对应授权可能被停用，请停止使用 Pro 功能。本政策不影响适用法律法规赋予你的退款权利。</p>
<p><a href="/">← Back to MCPGuard</a> · <a href="/privacy">Privacy Policy</a> · <a href="/terms">Terms of Service</a> · <a href="/limitations">Known Limitations</a></p>
</div></div></body></html>"""
            self._send(200, body, "text/html; charset=utf-8")
        elif p.startswith("/report/"):
            rest = p[len("/report/"):].strip("/")
            parts = rest.split("/")
            tok = parts[0] if parts else ""
            rec = MCPGuardDB(DB_PATH).get_report_by_token(tok)
            if not rec:
                eid = log_server_error("REPORT_NOT_FOUND", f"token={tok}")
                html_404 = (
                    "<!doctype html><html><body style='max-width:680px;margin:60px auto;font-family:-apple-system,sans-serif;line-height:1.6'>"
                    "<h2>报告链接已失效或不存在 / Report Link Invalid</h2>"
                    f"<p>未能找到对应的体检报告（错误编号：<code>{eid}</code>）。你可以直接重新提交公开仓库获取最新报告。</p>"
                    "<p><a href='/'>← 重新免费体检 / Run a fresh free scan</a></p></body></html>"
                )
                self._send(404, html_404, "text/html; charset=utf-8")
                return

            # Shareable card endpoints: /report/<token>/card/xhs.svg (3:4) and /report/<token>/card/x.svg (16:9)
            if len(parts) == 3 and parts[1] == "card" and parts[2] in ("xhs.svg", "3x4.svg", "x.svg", "16x9.svg"):
                variant = "xhs" if parts[2] in ("xhs.svg", "3x4.svg") else "x"
                svg = render_share_card(rec, variant)
                m = extract_card_metrics(rec)
                headers = {"Cache-Control": "no-store"}
                if qs.get("download", ["0"])[0] == "1":
                    fname = share_card_filename(m["repo"], variant, m["scan_date"], ext="svg")
                    headers["Content-Disposition"] = f'attachment; filename="{fname}"'
                self._send(200, svg, "image/svg+xml; charset=utf-8", extra_headers=headers)
                return

            if len(parts) != 1:
                self._send(404, json.dumps({"error": "not found"}))
                return

            rep = rec["report"]
            m = extract_card_metrics(rec)
            repo_esc = html.escape(m["repo"], quote=True)
            date_esc = html.escape(m["scan_date"], quote=True)
            tax_esc = html.escape(m["token_tax_label"], quote=True)
            xhs_png_name = html.escape(share_card_filename(m["repo"], "xhs", m["scan_date"], ext="png"), quote=True)
            x_png_name = html.escape(share_card_filename(m["repo"], "x", m["scan_date"], ext="png"), quote=True)
            cfg = load_checkout_config()
            dom = cfg["domain"].rstrip("/")
            rep_link = f"{dom}/report/{tok}"
            badge_md = f"[![MCPGuard Scan {m['grade']} ({m['safety_score']}/100)]({dom}/badge/{m['repo']}.svg)]({rep_link})"
            share_zh = (
                f"刚用 MCPGuard 免费体检了公开仓库 {m['repo']}（{m['scan_date']} 快照）：\n"
                f"• 安全分：{m['grade']} {m['safety_score']}/100\n"
                f"• 三层拆解：Security {m['security_count']} 项 · Capability 权限披露 {m['capability_count']} 项 · Schema Token Tax {m['token_tax_label']}\n"
                f"• 逐行报告：{rep_link}\n"
                f"（注：带日期静态扫描快照，非“认证安全”担保；本地 CLI 零上传：npx github:oriesmith152-ops/mcpguard scan）"
            )
            share_en = (
                f"Audited {m['repo']} with MCPGuard ({m['scan_date']} snapshot):\n"
                f"- Safety: {m['grade']} {m['safety_score']}/100\n"
                f"- 3-Layer Breakdown: Security {m['security_count']} · Capability {m['capability_count']} · Schema Token Tax {m['token_tax_label']}\n"
                f"- Line-by-line report: {rep_link}\n"
                f"(Dated static scan snapshot, not a 'certified safe' endorsement. Run locally with zero upload: npx github:oriesmith152-ops/mcpguard scan)"
            )
            share_zh_js = json.dumps(share_zh, ensure_ascii=False)
            share_en_js = json.dumps(share_en, ensure_ascii=False)
            badge_md_js = json.dumps(badge_md, ensure_ascii=False)
            items = "".join(
                f"<li><span class='pill {html.escape(str(f.get('severity','INFO')), quote=True)}'>"
                f"{html.escape(str(f.get('layer','INFO')), quote=True)}:{html.escape(str(f.get('severity','INFO')), quote=True)}</span> "
                f"L{int(f.get('line', 0) or 0)} <code>{html.escape(str(f.get('rule','')), quote=True)}</code> — "
                f"{html.escape(str(f.get('message','')), quote=True)}</li>"
                for f in rep.get("findings", [])
            ) or "<li style='color:#1b7f37;font-weight:600'>Clean — No findings in scanned public files</li>"
            doc_vol = f" · Docs Volume: {m['doc_token_size']:,} tok" if m["doc_token_size"] else ""
            html_rep = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>MCPGuard Report: {repo_esc}</title>
<style>
  body{{margin:0;background:radial-gradient(60% 48% at 18% 0%,rgba(204,224,248,.5),transparent 68%),radial-gradient(50% 44% at 86% 12%,rgba(216,226,244,.45),transparent 66%),#f5f5f7;color:#1d1d1f;font-family:-apple-system,BlinkMacSystemFont,"SF Pro Display","PingFang SC",sans-serif;line-height:1.6;-webkit-font-smoothing:antialiased}}
  .wrap{{max-width:980px;margin:0 auto;padding:48px 24px 80px}}
  .card{{background:rgba(255,255,255,.72);backdrop-filter:saturate(180%) blur(24px);-webkit-backdrop-filter:saturate(180%) blur(24px);border:1px solid rgba(255,255,255,.92);border-radius:24px;padding:28px;margin-bottom:24px;box-shadow:inset 0 1px 0 rgba(255,255,255,.96),0 16px 40px rgba(29,29,31,.06)}}
  .grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:16px;margin:20px 0}}
  .metric{{background:rgba(255,255,255,.78);border:1px solid #e5e5ea;border-radius:16px;padding:16px}}
  .share-grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(290px,1fr));gap:20px;margin-top:16px}}
  .share-box{{background:rgba(255,255,255,.78);border:1px solid #e5e5ea;border-radius:20px;padding:16px;display:flex;flex-direction:column;gap:12px}}
  .share-box img{{width:100%;height:auto;border-radius:12px;border:1px solid #e5e5ea;background:#ffffff}}
  .btn{{background:#0066cc;color:#ffffff;border:none;border-radius:999px;padding:10px 18px;font-weight:600;cursor:pointer;font-size:13.5px;text-decoration:none;display:inline-flex;align-items:center;gap:6px;transition:transform .3s cubic-bezier(.22,1,.36,1),background .2s ease}}
  .btn:hover{{background:#0055b3;transform:translateY(-1px)}}
  .btn-pro{{background:#0066cc}}
  .btn-ghost{{background:rgba(255,255,255,.84);color:#1d1d1f;border:1px solid rgba(29,29,31,.12)}}
  .btn-ghost:hover{{background:#ffffff;color:#0066cc}}
  .pill{{display:inline-block;padding:4px 10px;border-radius:999px;font-size:11px;font-weight:600}}
  .PASS{{background:rgba(52,199,89,.14);color:#1b7f37}} .WARN,.HIGH,.COST{{background:rgba(29,29,31,.08);color:#3a3a3c}} .FAIL,.CRITICAL{{background:rgba(255,59,48,.12);color:#c81e1e}} .INFO{{background:rgba(29,29,31,.06);color:#515154}}
  code{{background:rgba(29,29,31,.06);padding:2px 6px;border-radius:6px;color:#1d1d1f;font-family:ui-monospace,"SF Mono",Menlo,monospace;font-size:12px}}
  a{{color:#0066cc;text-decoration:none}} ul{{padding-left:18px}} li{{margin:8px 0;font-size:14px;color:#424245}}
</style></head><body><div class="wrap">
  <div class="card">
    <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:12px">
      <h1 style="margin:0;font-size:28px;letter-spacing:-0.03em">MCPGuard Report: {repo_esc}</h1>
      <span class="pill {m['grade']}">{m['grade']} · Safety {m['safety_score']}/100</span>
    </div>
    <p style="color:#86868b;font-size:13.5px;margin:8px 0 0">Scanned at {html.escape(rec['created_at'][:19], quote=True)} ({date_esc}) · Schema Token Tax: <strong style="color:#1d1d1f">{tax_esc}</strong>{doc_vol}</p>
    <div class="grid">
      <div class="metric"><div style="font-size:12px;color:#86868b">Security</div><div style="font-size:24px;font-weight:700;color:#1d1d1f">{m['security_count']}</div></div>
      <div class="metric"><div style="font-size:12px;color:#86868b">Capability</div><div style="font-size:24px;font-weight:700;color:#1d1d1f">{m['capability_count']}</div></div>
      <div class="metric"><div style="font-size:12px;color:#86868b">Cost Alerts</div><div style="font-size:24px;font-weight:700;color:#1d1d1f">{m['cost_count']}</div></div>
      <div class="metric"><div style="font-size:12px;color:#86868b">Audited Files</div><div style="font-size:24px;font-weight:700;color:#1d1d1f">{m['files_count']}</div></div>
    </div>
    <div style="font-size:12.5px;color:#515154;background:rgba(245,245,247,.85);border:1px solid #e5e5ea;border-radius:12px;padding:12px 16px">
      带日期扫描快照（{date_esc}），非“认证安全”担保 · Dated static scan snapshot — not a safety certification. See <a href="/limitations">KNOWN_LIMITATIONS.md</a>.
    </div>
  </div>

  <div class="card" id="shareCards">
    <h2 style="margin:0 0 8px;font-size:20px;letter-spacing:-0.02em">下载扫描结果分享图 / Download Share Cards</h2>
    <div style="font-size:13px;color:#86868b">图上不含任何用户邮箱或个人信息；包含分数、Security / Capability / Cost 三层结果、Token Tax、扫描日期与 MCPGuard 标识（带日期扫描快照，非认证安全）。</div>
    <div class="share-grid">
      <div class="share-box">
        <div style="font-weight:600;font-size:14px">小红书 3:4 竖版卡片 (1080×1440)</div>
        <img id="cardImgXhs" src="/report/{tok}/card/xhs.svg" alt="MCPGuard 3:4 Share Card" />
        <div style="display:flex;gap:8px;flex-wrap:wrap">
          <button class="btn btn-pro" onclick="downloadCardPng('/report/{tok}/card/xhs.svg', 1080, 1440, '{xhs_png_name}')">下载 3:4 PNG</button>
          <a class="btn btn-ghost" href="/report/{tok}/card/xhs.svg?download=1">下载 3:4 SVG</a>
        </div>
      </div>
      <div class="share-box">
        <div style="font-weight:600;font-size:14px">X / Twitter 16:9 横版卡片 (1600×900)</div>
        <img id="cardImgX" src="/report/{tok}/card/x.svg" alt="MCPGuard 16:9 Share Card" />
        <div style="display:flex;gap:8px;flex-wrap:wrap">
          <button class="btn" onclick="downloadCardPng('/report/{tok}/card/x.svg', 1600, 900, '{x_png_name}')">Download 16:9 PNG</button>
          <a class="btn btn-ghost" href="/report/{tok}/card/x.svg?download=1">Download 16:9 SVG</a>
        </div>
      </div>
    </div>
    <div id="dlStatus" style="margin-top:8px;font-size:12.5px;color:#1b7f37;font-weight:600"></div>
  </div>

  <div class="card" id="shareCopyAndBadge">
    <h2 style="margin:0 0 8px;font-size:20px;letter-spacing:-0.02em">一键复制分享文案 + README 徽章代码</h2>
    <div style="font-size:13px;color:#86868b;margin-bottom:12px">自动带入本报告真实数据与链接，不含用户邮箱；徽章仅代表带日期扫描快照，非“认证安全”背书。</div>
    <div style="display:flex;gap:8px;flex-wrap:wrap;margin-bottom:16px">
      <button class="btn btn-pro" id="copyZhBtn" onclick="copyQuickText('zh', this)">一键复制中文分享文案</button>
      <button class="btn" id="copyEnBtn" onclick="copyQuickText('en', this)">Copy English Share Post</button>
      <button class="btn btn-ghost" id="copyBadgeBtn" onclick="copyQuickText('badge', this)">一键复制 README 徽章代码</button>
      <a class="btn btn-ghost" href="/token-check?utm_source=report_page">免费测本机 Token 账单 →</a>
    </div>
    <div style="background:rgba(245,245,247,.85);border:1px solid #e5e5ea;border-radius:12px;padding:12px 16px;display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:12px">
      <img src="/badge/{repo_esc}.svg" alt="MCPGuard Dated Scan Badge" />
      <code id="badgeCodeBox" style="flex:1;overflow:auto;white-space:nowrap">{html.escape(badge_md, quote=True)}</code>
    </div>
    <div id="copyQuickStatus" style="margin-top:8px;font-size:12.5px;color:#1b7f37;font-weight:600"></div>
  </div>

  <div class="card">
    <h2 style="margin:0 0 12px;font-size:20px;letter-spacing:-0.02em">逐行审计明细 / Line-by-Line Findings</h2>
    <ul>{items}</ul>
  </div>

  <p style="font-size:13.5px;text-align:center;color:#86868b"><a href="/token-check">免费 Token 账单体检（浏览器本地零上传）</a> · <a href="/limitations">KNOWN_LIMITATIONS.md</a> · <a href="/">← Run another scan / 本地一键扫描</a></p>
</div>
<script>
const SHARE_TEXTS = {{ zh: {share_zh_js}, en: {share_en_js}, badge: {badge_md_js} }};
async function copyQuickText(kind, btn) {{
  const txt = SHARE_TEXTS[kind] || '';
  try {{ await navigator.clipboard.writeText(txt); }} catch (e) {{}}
  const orig = btn.textContent;
  btn.textContent = '已复制 ✅';
  document.getElementById('copyQuickStatus').textContent = '✅ 已复制到剪贴板（' + kind + '），可直接粘贴发布。';
  setTimeout(() => {{ btn.textContent = orig; }}, 1800);
}}
async function downloadCardPng(svgUrl, width, height, filename) {{
  const status = document.getElementById('dlStatus');
  try {{
    const res = await fetch(svgUrl);
    if (!res.ok) throw new Error('HTTP ' + res.status);
    const svgText = await res.text();
    const blob = new Blob([svgText], {{type: 'image/svg+xml;charset=utf-8'}});
    const url = URL.createObjectURL(blob);
    const img = new Image();
    img.onload = () => {{
      const canvas = document.createElement('canvas');
      canvas.width = width;
      canvas.height = height;
      const ctx = canvas.getContext('2d');
      ctx.drawImage(img, 0, 0, width, height);
      URL.revokeObjectURL(url);
      canvas.toBlob(pngBlob => {{
        if (!pngBlob) {{ location.href = svgUrl + '?download=1'; return; }}
        const a = document.createElement('a');
        a.href = URL.createObjectURL(pngBlob);
        a.download = filename;
        document.body.appendChild(a);
        a.click();
        a.remove();
        status.textContent = '✅ 已导出 PNG：' + filename;
      }}, 'image/png');
    }};
    img.onerror = () => {{ URL.revokeObjectURL(url); location.href = svgUrl + '?download=1'; }};
    img.src = url;
  }} catch (e) {{
    location.href = svgUrl + '?download=1';
  }}
}}
</script></body></html>"""
            self._send(200, html_rep, "text/html; charset=utf-8")
        elif p == "/api/health":
            try:
                os.makedirs(os.path.dirname(os.path.abspath(DB_PATH)), exist_ok=True)
                MCPGuardDB(DB_PATH).leads_count()
                self._send(200, json.dumps({"ok": True, "service": "mcpguard", "version": "2.2.0", "data_dir": os.path.dirname(os.path.abspath(DB_PATH))}))
            except Exception as e:
                eid = log_server_error("HEALTH_DB_ERR", str(e))
                self._send(503, json.dumps({"ok": False, "error_id": eid}))
        elif p == "/api/config":
            self._send(200, json.dumps(load_checkout_config(), ensure_ascii=False))
        elif p == "/api/license":
            self._send(200, json.dumps(LicenseStore(DB_PATH).current_status(), ensure_ascii=False))
        elif p == "/api/leads":
            if not _is_admin_authorized(self.headers):
                self._send(401, json.dumps({"error": "Unauthorized: set Authorization: Bearer <MCPGUARD_ADMIN_TOKEN>"}))
                return
            inc = qs.get("include_test", ["0"])[0] == "1"
            self._send(200, json.dumps(MCPGuardDB(DB_PATH).list_leads(include_test=inc), ensure_ascii=False))
        elif p == "/api/utm-stats":
            if not _is_admin_authorized(self.headers):
                self._send(401, json.dumps({"error": "Unauthorized: set Authorization: Bearer <MCPGUARD_ADMIN_TOKEN>"}))
                return
            inc = qs.get("include_test", ["0"])[0] == "1"
            days = int(qs.get("days", ["7"])[0] or 7)
            fmt = qs.get("format", ["dashboard"])[0]
            db = MCPGuardDB(DB_PATH)
            payload = db.utm_funnel_summary(include_test=inc) if fmt == "legacy" else db.utm_daily_dashboard(include_test=inc, days=days)
            self._send(200, json.dumps(payload, ensure_ascii=False))
        elif p == "/api/admin/email-queue":
            if not _is_admin_authorized(self.headers):
                self._send(401, json.dumps({"error": "Unauthorized"}))
                return
            self._send(200, json.dumps(EmailSequenceManager(DB_PATH).list_queue_summary(), ensure_ascii=False))
        elif p == "/api/scan":
            self._send(200, json.dumps(run_full_scan(DB_PATH), ensure_ascii=False))
        elif p == "/api/sarif":
            self._send(200, json.dumps(to_sarif(run_full_scan(DB_PATH)), ensure_ascii=False, indent=2))
        elif p.startswith("/badge/") and p.endswith(".svg"):
            repo = p[len("/badge/"):-len(".svg")]
            db = MCPGuardDB(DB_PATH)
            rec = next((x for x in db.recent_repo_scans(50) if x["repo"].lower() == repo.lower()), None)
            if rec:
                score = max(0, 100 - rec["risk_score"])
                dt = rec["scanned_at"][:10]
                color = "#16a34a" if rec["grade"] == "PASS" else ("#d97706" if rec["grade"] == "WARN" else "#dc2626")
                svg = render_svg_badge("MCPGuard Scan", f"{rec['grade']} {score}/100 ({dt})", color)
            else:
                svg = render_svg_badge("MCPGuard Scan", "Unscanned", "#475569")
            self._send(200, svg, "image/svg+xml; charset=utf-8")
        else:
            self._send(404, json.dumps({"error": "not found"}))

    def do_POST(self):
        p = urlparse(self.path).path
        if p == "/api/webhook/dodo":
            n = int(self.headers.get("Content-Length", "0"))
            raw_body = self.rfile.read(n) if n else b""
            try:
                verified = verify_standard_webhook(raw_body, dict(self.headers.items()))
            except RuntimeError as e:
                eid = log_server_error("DODO_WEBHOOK_UNCONFIGURED", str(e))
                self._send(503, json.dumps({"error": "Webhook signing key not configured", "error_id": eid}))
                return
            except ValueError as e:
                eid = log_server_error("DODO_WEBHOOK_BAD_SIG", str(e))
                self._send(401, json.dumps({"error": "Invalid webhook signature", "error_id": eid}))
                return
            try:
                cfg = load_checkout_config()
                code, resp = process_dodo_event(DB_PATH, verified["webhook_id"], verified["event"], support_email=cfg["support_email"])
                self._send(code, json.dumps(resp, ensure_ascii=False))
            except Exception as e:
                eid = log_server_error("DODO_WEBHOOK_PROCESS_ERR", str(e))
                self._send(500, json.dumps({"error": "Webhook processing error", "error_id": eid}))
            return
        d = self._json_body()
        if p == "/api/scan":
            self._send(200, json.dumps(run_full_scan(DB_PATH), ensure_ascii=False))
        elif p == "/api/admin/retry-emails":
            if not _is_admin_authorized(self.headers):
                self._send(401, json.dumps({"error": "Unauthorized"}))
                return
            qid = d.get("queue_id")
            res = EmailSequenceManager(DB_PATH).retry_failed(queue_id=qid)
            self._send(200, json.dumps({"ok": True, "retry": res}, ensure_ascii=False))
        elif p == "/api/admin/test-email-sequence":
            if not _is_admin_authorized(self.headers):
                self._send(401, json.dumps({"error": "Unauthorized: set Authorization: Bearer <MCPGUARD_ADMIN_TOKEN>"}))
                return
            cfg = load_checkout_config()
            to_email = (d.get("to") or cfg["support_email"]).strip()
            lang = "en" if d.get("lang") == "en" else "zh"
            base = cfg["domain"].rstrip("/")
            report_url = d.get("report_url") or f"{base}/report/ea3281f7ea981fe2"
            checkout_url = cfg["cn_checkout_url"] if lang == "zh" else cfg["pro_checkout_url"]
            res = EmailSequenceManager(DB_PATH).send_sequence_self_test(
                to_email=to_email,
                repo_name=d.get("repo") or "oriesmith152-ops/mcpguard",
                report_url=report_url,
                checkout_url=checkout_url,
                deadline=cfg.get("early_bird_deadline", "72h-early-bird"),
                lang=lang,
            )
            self._send(200 if res["ok"] else 502, json.dumps(res, ensure_ascii=False))
        elif p == "/api/utm-event":
            norm_src = normalize_utm_source(d.get("utm_source", "direct"), referer=self.headers.get("Referer", ""))
            MCPGuardDB(DB_PATH).log_utm_event(
                d.get("event", "custom"),
                norm_src,
                d.get("meta", ""),
                user_key=d.get("user_key", ""),
                amount_usd=float(d.get("amount_usd", 0) or 0),
                amount_cny=float(d.get("amount_cny", 0) or 0),
                is_test=bool(d.get("is_test", False)),
            )
            self._send(200, json.dumps({"ok": True, "utm_source": norm_src}))
        elif p == "/api/ai-check-waitlist":
            email = (d.get("email") or "").strip()
            utm = normalize_utm_source(d.get("utm_source") or "direct", referer=self.headers.get("Referer", ""))
            light = (d.get("light") or "YELLOW").strip().upper()[:16]
            camp = (d.get("utm_campaign") or "").strip()[:40]
            cont = (d.get("utm_content") or "").strip()[:40]
            is_test = bool(d.get("is_test", False))
            if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email):
                self._send(400, json.dumps({"ok": False, "error": "请输入有效的邮箱地址"}, ensure_ascii=False))
                return
            meta = f"ai_beginner_check_9_9:{light}" + (f"|c={camp}" if camp else "") + (f"|p={cont}" if cont else "")
            db = MCPGuardDB(DB_PATH)
            db.add_email_lead(email, f"fake_door:ai_check:{light}", utm, is_test=is_test)
            db.log_utm_event("fake_door_waitlist", utm, meta, user_key=email, is_test=is_test)
            self._send(200, json.dumps({"ok": True, "product": "ai_beginner_check", "utm_source": utm, "light": light}, ensure_ascii=False))
        elif p == "/api/scan-repo":
            db = MCPGuardDB(DB_PATH)
            is_test = bool(d.get("is_test", False))
            db.log_utm_event("scan", d.get("utm_source", "direct"), d.get("repo", ""), is_test=is_test)
            res = scan_github_repo(d.get("repo", ""), db=db)
            if "error" in res:
                eid = log_server_error("SCAN_FAILED", f"repo={d.get('repo','')} err={res['error']}")
                self._send(422, json.dumps({"error": f"扫描失败（错误编号 {eid}）：{res['error']}。请确认是公开 GitHub 仓库或使用本地开源 CLI。", "error_id": eid}, ensure_ascii=False))
                return
            summary = {
                "repo": res["repo"], "stars": res["stars"], "grade": res["grade"],
                "safety_score": res["safety_score"],
                "token_tax": res["token_tax"],
                "schema_token_tax": res["schema_token_tax"],
                "schema_detected": res["schema_detected"],
                "token_tax_label": res["token_tax_label"],
                "doc_token_size": res["doc_token_size"],
                "code_token_size": res["code_token_size"],
                "scanned_files": res["scanned_files"],
                "security_count": len(res["security_findings"]),
                "capability_count": len(res["capability_notes"]),
                "cost_count": len(res["cost_notes"]),
                "badge_markdown": res["badge_markdown"],
            }
            self._send(200, json.dumps(summary, ensure_ascii=False))
        elif p == "/api/unlock-report":
            email = (d.get("email") or "").strip()
            repo = (d.get("repo") or "").strip()
            utm = d.get("utm_source", "direct")
            lang = d.get("lang", "en")
            is_test = bool(d.get("is_test", False))
            if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email):
                eid = log_server_error("INVALID_EMAIL", f"email={email}")
                self._send(400, json.dumps({"error": f"请输入有效邮箱（错误编号 {eid}）", "error_id": eid}))
                return
            db = MCPGuardDB(DB_PATH)
            db.add_email_lead(email, repo or "unknown", utm, is_test=is_test)
            db.log_utm_event("email_unlock", utm, repo, user_key=email, is_test=is_test)
            rep = db.get_repo_scan(repo) if repo else None
            if not rep and repo:
                rep = scan_github_repo(repo, db=db)
                if "error" in rep:
                    rep = {"repo": repo, "grade": "UNAVAILABLE", "safety_score": 0, "token_tax": 0, "findings": [], "scanned_files": []}
            tok = db.create_report_link(repo or "unknown", rep or {}, is_test=is_test)
            cfg = load_checkout_config()
            proto = (self.headers.get("X-Forwarded-Proto") or "http").split(",")[0].strip()
            base_url = cfg["domain"].rstrip("/") if cfg["domain"].startswith("http") else f"{proto}://{self.headers.get('Host', '127.0.0.1:8787')}"
            report_url = f"{base_url}/report/{tok}"
            mailer = EmailSequenceManager(DB_PATH)
            mail_notice = ""
            try:
                if d.get("simulate_email_fail"):
                    raise RuntimeError("Simulated SMTP delivery error")
                checkout_url = cfg["cn_checkout_url"] if lang == "zh" else cfg["pro_checkout_url"]
                token_check_url = f"{base_url}/token-check?utm_source=email_report"
                mail_res = mailer.enqueue_sequence(email, repo or "your-repo", report_url, checkout_url, cfg["early_bird_deadline"], lang=lang, is_test=is_test, token_check_url=token_check_url)
            except Exception as e:
                eid = log_server_error("EMAIL_DISPATCH_FAILED", f"email={email} err={e}")
                mail_res = {"failed": 1, "error_id": eid}
                mail_notice = f"邮件暂未发出（错误编号 {eid}），完整报告已直接在本页为您解锁：{report_url}"
            self._send(200, json.dumps({"ok": True, "report_url": report_url, "report": rep or {"findings": [], "scanned_files": []}, "mail": mail_res, "notice": mail_notice}, ensure_ascii=False))
        elif p == "/api/sandbox":
            res = scan_text(d.get("name", "sandbox"), "Sandbox", "stdin", d.get("content", ""), db=None)
            self._send(200, json.dumps(res, ensure_ascii=False))
        elif p == "/api/license/activate":
            self._send(200, json.dumps(LicenseStore(DB_PATH).activate(d.get("key", ""), provider="web"), ensure_ascii=False))
        elif p == "/api/webhook/license":
            if not _is_webhook_authorized(self.headers):
                eid = log_server_error("WEBHOOK_UNAUTHORIZED", "invalid or missing webhook secret")
                self._send(401, json.dumps({"error": "Unauthorized webhook request", "error_id": eid}))
                return
            email = d.get("email") or d.get("data", {}).get("attributes", {}).get("user_email") or ""
            tier = (d.get("tier") or "PRO").upper()
            utm = d.get("utm_source", "direct")
            is_test = bool(d.get("is_test", False))
            amount_usd = float(d.get("amount_usd", 29.0 if tier == "PRO" else 99.0) or 0)
            amount_cny = float(d.get("amount_cny", 0.0) or 0)
            if not email or tier not in ("PRO", "TEAM"):
                eid = log_server_error("WEBHOOK_BAD_PAYLOAD", f"email={email} tier={tier}")
                self._send(400, json.dumps({"error": f"结账回调参数异常（错误编号 {eid}），请联系支持邮箱核验订单。", "error_id": eid}))
                return
            try:
                if d.get("simulate_license_fail"):
                    raise RuntimeError("Simulated keygen failure")
                key = issue_license_key(tier)
                LicenseStore(DB_PATH).activate(key, provider="webhook_test" if is_test else "webhook")
                EmailSequenceManager(DB_PATH).mark_paid(email, tier=tier, is_test=is_test)
                MCPGuardDB(DB_PATH).log_utm_event("payment", utm, tier, user_key=email, amount_usd=amount_usd, amount_cny=amount_cny, is_test=is_test)
                self._send(200, json.dumps({"ok": True, "license_key": key, "tier": tier, "is_test": is_test}))
            except Exception as e:
                eid = log_server_error("LICENSE_ISSUE_FAILED", f"email={email} err={e}")
                self._send(500, json.dumps({"error": f"发卡异常（错误编号 {eid}），款项安全，请联系支持邮箱补发密钥。", "error_id": eid}))
        else:
            self._send(404, json.dumps({"error": "not found"}))


def _start_background_monitor():
    """Cross-site background health monitor for ChronosMind when Brevo API key is present."""
    if os.environ.get("MCPGUARD_DISABLE_MONITOR") == "1" or not os.environ.get("BREVO_API_KEY", "").strip():
        return
    interval = max(60, int(os.environ.get("MONITOR_INTERVAL_SEC", "600")))
    peer_url = os.environ.get("CHRONOSMIND_HEALTH_URL", "https://chronosmind-production.up.railway.app/api/health").strip()
    state_path = os.path.join(DATA_DIR, "monitor_state.json")

    def _loop():
        time.sleep(30)
        while True:
            try:
                rep = run_health_check(
                    targets=[{"name": "ChronosMind", "url": peer_url}],
                    state_path=state_path,
                    cooldown_minutes=60,
                )
                if not rep["all_ok"] or rep["notifications"]:
                    print(
                        f"[health_monitor] checked_at={rep['checked_at']} all_ok={rep['all_ok']} "
                        f"notifications={len(rep['notifications'])}",
                        flush=True,
                    )
            except Exception as e:
                print(f"[health_monitor] loop error: {type(e).__name__}", flush=True)
            time.sleep(interval)

    t = threading.Thread(target=_loop, name="chronosmind-health-monitor", daemon=True)
    t.start()


def main():
    global DB_PATH, DATA_DIR, ERROR_LOG_PATH, BIND_HOST
    ap = argparse.ArgumentParser(description="MCPGuard v2.2 Commercial Server")
    ap.add_argument("--host", default=os.environ.get("HOST", "0.0.0.0"))
    ap.add_argument("--port", type=int, default=int(os.environ.get("PORT", "8787")))
    ap.add_argument("--db", default=None)
    args = ap.parse_args()
    BIND_HOST = args.host
    if args.db:
        DB_PATH = args.db
        DATA_DIR = os.path.dirname(os.path.abspath(DB_PATH))
        ERROR_LOG_PATH = os.path.join(DATA_DIR, "errors.log")
    os.makedirs(DATA_DIR, exist_ok=True)
    _start_background_monitor()
    srv = ThreadingHTTPServer((args.host, args.port), Handler)
    print(f"MCPGuard v2.2 listening on http://{args.host}:{args.port} (db={DB_PATH})", flush=True)
    srv.serve_forever()


if __name__ == "__main__":
    main()

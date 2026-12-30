#!/usr/bin/env python3
"""Standalone HTML views for MCPGuard:
1. `/token-check` — Free 100% browser-local MCP Token Bill Auditor (zero server upload)
   with per-tool Schema Token breakdown, monthly waste checklist, and ChronosMind funnel.
2. `/tools` — Tested Tools directory placeholder structured for future affiliate links
   with transparent disclosure and zero fabricated benchmarks.
"""
import html

TOKEN_CHECK_TEMPLATE = r"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width,initial-scale=1" />
<title>MCP Token 账单体检 — 免费算清每个工具的 Schema Token 与月度浪费 | MCPGuard MCP安全审计</title>
<meta name="description" content="免费 MCP Token 账单体检工具：纯浏览器本地计算零上传，粘贴 MCP 配置 1 秒算出每个工具的 Schema Token 占比与月度浪费清单，搭配 MCPGuard MCP安全审计与 ChronosMind 长期记忆省税。" />
<meta name="keywords" content="MCP Token账单,Token账单体检,MCP安全审计,Schema Token Tax,Claude Code MCP,Cursor MCP,MCPGuard,ChronosMind" />
<link rel="canonical" href="https://mcpguard-production-1e3e7264.up.railway.app/token-check" />
<meta property="og:type" content="website" />
<meta property="og:title" content="MCP Token 账单体检 — 免费算清每个工具的 Schema Token 与月度浪费" />
<meta property="og:description" content="100% 浏览器本地零上传计算，1 秒出逐工具 Schema Token 占比、月度浪费清单与小红书 3:4 分享卡。" />
<meta property="og:url" content="https://mcpguard-production-1e3e7264.up.railway.app/token-check" />
<meta property="og:image" content="https://mcpguard-production-1e3e7264.up.railway.app/og-zh.png" />
<meta property="og:image:width" content="1200" />
<meta property="og:image:height" content="630" />
<meta name="twitter:card" content="summary_large_image" />
<meta name="twitter:image" content="https://mcpguard-production-1e3e7264.up.railway.app/og-en.png" />
<style>
  :root {
    --bg: #f5f5f7;
    --glass: rgba(255, 255, 255, 0.72);
    --glass-strong: rgba(255, 255, 255, 0.86);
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
  }
  * { box-sizing: border-box; }
  body {
    margin: 0;
    font-family: -apple-system, BlinkMacSystemFont, "SF Pro Display", "SF Pro Text", "PingFang SC", "Helvetica Neue", sans-serif;
    background: var(--bg);
    color: var(--text);
    -webkit-font-smoothing: antialiased;
  }
  .ambient {
    position: fixed;
    inset: 0;
    z-index: -1;
    pointer-events: none;
    background:
      radial-gradient(60% 48% at 16% 6%, rgba(204, 224, 248, 0.56), transparent 68%),
      radial-gradient(52% 46% at 86% 14%, rgba(216, 226, 244, 0.48), transparent 66%),
      linear-gradient(180deg, #ffffff 0%, #f5f5f7 45%, #f5f5f7 100%);
  }
  .nav-shell { position: sticky; top: 16px; z-index: 40; max-width: 1040px; margin: 16px auto 0; padding: 0 24px; }
  nav {
    display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 12px;
    padding: 12px 20px;
    background: rgba(255, 255, 255, 0.72);
    backdrop-filter: saturate(180%) blur(24px);
    -webkit-backdrop-filter: saturate(180%) blur(24px);
    border: 1px solid var(--glass-border);
    border-radius: var(--r-pill);
    box-shadow: var(--shadow-glass);
  }
  .logo { display: flex; align-items: center; gap: 8px; font-weight: 700; font-size: 17px; letter-spacing: -0.02em; }
  .tag { background: rgba(29, 29, 31, 0.06); color: var(--muted); font-size: 11px; padding: 4px 10px; border-radius: var(--r-pill); font-weight: 600; }
  .wrap { max-width: 1040px; margin: 0 auto; padding: 0 24px 88px; }
  .hero { padding: 72px 0 48px; text-align: center; }
  .hero h1 { margin: 0 auto 16px; max-width: 820px; font-size: clamp(32px, 4.6vw, 48px); font-weight: 700; line-height: 1.10; letter-spacing: -0.035em; color: var(--text); }
  .hero p { margin: 0 auto 16px; max-width: 680px; color: var(--muted); font-size: 17px; line-height: 1.56; }
  .card {
    background: var(--glass);
    backdrop-filter: saturate(180%) blur(24px);
    -webkit-backdrop-filter: saturate(180%) blur(24px);
    border: 1px solid var(--glass-border);
    border-radius: var(--r-lg);
    padding: 28px;
    margin-bottom: 24px;
    box-shadow: var(--shadow-glass);
  }
  .card h2 { margin: 0 0 16px; font-size: 20px; font-weight: 700; letter-spacing: -0.02em; display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 12px; }
  textarea {
    width: 100%; min-height: 192px;
    background: rgba(255, 255, 255, 0.88);
    color: var(--text);
    border: 1px solid var(--hairline);
    border-radius: var(--r-sm);
    padding: 16px;
    font-family: ui-monospace, "SF Mono", Menlo, monospace;
    font-size: 12.5px; line-height: 1.55; outline: none;
  }
  textarea:focus { border-color: var(--blue); box-shadow: 0 0 0 4px rgba(0, 102, 204, 0.12); background: #ffffff; }
  .btn {
    background: var(--blue); color: #ffffff; border: none; border-radius: var(--r-pill);
    padding: 10px 18px; font-weight: 600; cursor: pointer; font-size: 13.5px;
    text-decoration: none; display: inline-flex; align-items: center; gap: 6px;
    box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.28), 0 6px 16px rgba(0, 102, 204, 0.18);
    transition: transform 0.32s var(--ease), background 0.22s ease;
  }
  .btn:hover { background: var(--blue-hover); transform: translateY(-1px); text-decoration: none; }
  .btn-pro { background: var(--blue); }
  .btn-ghost {
    background: rgba(255, 255, 255, 0.80); color: var(--text); border: 1px solid rgba(29, 29, 31, 0.10);
    box-shadow: inset 0 1px 0 #ffffff, 0 2px 6px rgba(29, 29, 31, 0.04);
  }
  .btn-ghost:hover { background: #ffffff; color: var(--blue); }
  .bar { display: flex; gap: 10px; flex-wrap: wrap; align-items: center; }
  .kpis { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 16px; margin: 16px 0 20px; }
  .kpi { background: rgba(255, 255, 255, 0.82); border: 1px solid var(--hairline); border-radius: var(--r-md); padding: 16px 20px; }
  .kpi .lbl { font-size: 12px; color: var(--muted); font-weight: 500; }
  .kpi .val { font-size: 26px; font-weight: 700; letter-spacing: -0.025em; margin-top: 4px; color: var(--text); }
  table { width: 100%; border-collapse: collapse; font-size: 13.5px; }
  th, td { text-align: left; padding: 12px 10px; border-bottom: 1px solid var(--hairline); vertical-align: top; }
  th { color: var(--muted); font-size: 12px; font-weight: 600; }
  .pill { display: inline-block; padding: 3px 10px; border-radius: var(--r-pill); font-size: 11px; font-weight: 600; border: none; }
  .BLOAT { background: rgba(255, 59, 48, 0.12); color: #c81e1e; }
  .WATCH { background: rgba(29, 29, 31, 0.08); color: #3a3a3c; }
  .OK { background: rgba(52, 199, 89, 0.14); color: #1b7f37; }
  .waste-item { background: rgba(255, 255, 255, 0.82); border: 1px solid var(--hairline); border-radius: var(--r-sm); padding: 14px 16px; margin-bottom: 12px; font-size: 13.5px; line-height: 1.65; color: #424245; }
  .chronos-cta {
    background: var(--glass-strong);
    backdrop-filter: saturate(180%) blur(24px);
    -webkit-backdrop-filter: saturate(180%) blur(24px);
    border: 1px solid var(--glass-border);
    border-radius: var(--r-lg);
    padding: 32px;
    margin-top: 24px;
    box-shadow: var(--shadow-glass);
  }
  code { background: rgba(29, 29, 31, 0.06); padding: 2px 6px; border-radius: 6px; font-family: ui-monospace, "SF Mono", Menlo, monospace; font-size: 12px; color: var(--text); }
  a { color: var(--blue); text-decoration: none; }
  a:hover { text-decoration: underline; }
</style>
</head>
<body>
<div class="ambient" aria-hidden="true"></div>
<div class="nav-shell">
  <nav>
    <div class="logo">MCP Token 账单体检 <span class="tag">100% 浏览器本地算 · 零上传</span></div>
    <div class="bar">
      <a class="btn btn-ghost" href="/">← 返回 MCPGuard</a>
      <a class="btn btn-ghost" href="/tools">实测工具</a>
      <a class="btn btn-ghost" href="__GH_URL__" target="_blank">GitHub</a>
    </div>
  </nav>
</div>
<div class="wrap">
  <section class="hero">
    <h1>粘贴你的 MCP 配置，1 秒算清每个工具的 Schema Token 与月度浪费清单</h1>
    <p>很多开发者账单飙升、上下文变钝，并不是模型贵，而是几十个 MCP 工具的 Schema 定义每轮都在静默占位。把 <code>mcp_config.json</code>、<code>claude_desktop_config.json</code>、<code>tools.json</code> 或 <code>SKILL.md</code> 粘贴到下方即可逐项拆解。</p>
    <div style="font-size:13px;color:#1b7f37;font-weight:600">本地零上传承诺：本页全部解析与估算 100% 在你的浏览器本地 JavaScript 中完成，绝不向任何服务器发送你粘贴的配置（随时可按 F12 打开 Network 面板验证）。</div>
  </section>

  <div class="card">
    <h2>
      <span>1. 粘贴 MCP 配置 / Tool Schema JSON / SKILL.md</span>
      <div class="bar">
        <button class="btn btn-ghost" onclick="loadSample()">加载脱敏示例配置</button>
        <button class="btn btn-ghost" onclick="clearInput()">清空</button>
      </div>
    </h2>
    <textarea id="cfgInput" placeholder='支持格式：
1) {"mcpServers": {"github": {...}, "postgres": {...}}}
2) {"tools": [{"name": "search_issues", "description": "...", "inputSchema": {...}}]}
3) 多段 JSON 或 SKILL.md 原文（请勿粘贴真实 API Key / 密码）'></textarea>
    <div class="bar" style="margin-top:16px;justify-content:space-between">
      <div class="bar">
        <label style="font-size:13.5px;color:#424245">条件估算轮次（轮/月）：<strong id="turnsLbl" style="color:var(--text)">2,500</strong></label>
        <input type="range" id="turnsSlider" min="500" max="10000" step="500" value="2500" oninput="onTurnsChange(this.value)" style="width:180px;accent-color:var(--blue)" />
      </div>
      <div class="bar">
        <button class="btn btn-pro" onclick="analyzeConfig()">开始本地 Token 体检 →</button>
        <button class="btn btn-ghost" id="copyMdBtn" onclick="copyMarkdown()" style="display:none">复制 Markdown 清单</button>
      </div>
    </div>
    <div style="margin-top:12px;font-size:12px;color:var(--muted);line-height:1.6">
      估算口径透明说明：采用确定性估算公式（英文/符号约 4 字符 = 1 token，中文约 1 字符 ≈ 1.5 token）。月度总 Token 为条件算术 <code>每轮 Schema Token × 月轮次</code>；Prompt Caching 可降低计费单价，但臃肿 Schema 仍持续占用上下文窗口并增加工具误选噪声。
    </div>
  </div>

  <div id="resultWrap" style="display:none">
    <div class="card" style="overflow-x:auto">
      <h2>2. 体检总览与逐工具 Schema Token 拆解</h2>
      <div class="kpis">
        <div class="kpi"><div class="lbl">识别工具 / Server 项数</div><div class="val" id="kItems">0</div></div>
        <div class="kpi"><div class="lbl">单轮 Schema Token 合计</div><div class="val" id="kPerTurn">0</div></div>
        <div class="kpi"><div class="lbl">条件月度占用（按设定轮次）</div><div class="val" id="kMonthly">0</div></div>
        <div class="kpi"><div class="lbl">建议优先瘦身项</div><div class="val" id="kBloat">0</div></div>
      </div>
      <table>
        <thead>
          <tr>
            <th style="width:26%">工具 / Server 名称</th>
            <th style="width:14%">类型</th>
            <th style="width:14%">每轮估算 Token</th>
            <th style="width:12%">占比</th>
            <th style="width:16%">条件月消耗</th>
            <th>状态与提示</th>
          </tr>
        </thead>
        <tbody id="toolRows"></tbody>
      </table>
    </div>

    <div class="card">
      <h2>3. 月度浪费清单 &amp; 优先瘦身动作</h2>
      <div id="wasteList"></div>
    </div>

    <div class="card" id="shareCardSection">
      <h2>
        <span>4. 导出小红书 3:4 分享卡 (1080×1440)</span>
        <div class="bar">
          <button class="btn btn-pro" onclick="downloadTokenCardPng()">下载小红书 3:4 PNG</button>
          <button class="btn btn-ghost" onclick="downloadTokenCardSvg()">下载 3:4 SVG</button>
        </div>
      </h2>
      <div style="font-size:13px;color:var(--muted);margin-bottom:16px">
        分享卡在浏览器本地实时渲染，数据与上方体检结果完全一致，<strong style="color:var(--text)">只展示汇总数字与工具名，绝不含你的配置原文、参数、环境变量或个人隐私</strong>。
      </div>
      <div style="display:flex;gap:20px;flex-wrap:wrap;align-items:flex-start">
        <div style="width:300px;max-width:100%;border:1px solid var(--hairline);border-radius:16px;overflow:hidden;background:#ffffff">
          <img id="tokenCardPreview" alt="MCP Token 账单体检小红书 3:4 分享卡" style="width:100%;height:auto;display:block" />
        </div>
        <div style="flex:1;min-width:240px;font-size:13.5px;color:#424245;line-height:1.75">
          <div>• 尺寸：<strong>1080 × 1440（标准小红书 3:4 竖图）</strong></div>
          <div>• 内容：单轮 Schema Token、条件月度估算、Top 5 工具占位排行、优先瘦身节省预估、体检日期与 MCPGuard 标识</div>
          <div>• 口径：条件算术估算（含 Prompt Caching 说明），不含配置原文与任何敏感信息</div>
          <div id="cardExportStatus" style="margin-top:12px;color:#1b7f37;font-weight:600"></div>
        </div>
      </div>
    </div>
  </div>

  <section class="chronos-cta">
    <div style="font-size:12.5px;font-weight:600;color:var(--muted);letter-spacing:0.02em">下一步：省完「工具 Schema 税」，再省掉「每轮重复背景税」</div>
    <h2 style="margin:8px 0 12px;font-size:26px;letter-spacing:-0.025em;color:var(--text)">ChronosMind：AI 工具会忘，只记住现在仍然成立的事</h2>
    <p style="margin:0 0 16px;font-size:15px;color:#424245;line-height:1.65">
      清掉臃肿 MCP 工具能帮你省下固定 Schema Token；但真正吃光上下文的，往往是每次新对话反复粘贴项目架构、历史决策与避坑偏好。
      <strong>ChronosMind</strong> 用本地双时间轴 SQLite + FTS5 BM25 跨 Antigravity / Claude Code / Cursor 共享记忆，旧方案与过期活动自动淘汰。
      双客户端 100 条压测实测：<strong>100 条记忆（含冲突/改名/改价/改路径/临时过期）、30/30 跨工具精准命中、均值召回 175 Token、0 泄露</strong>（100% 本地零上传，<a href="__CM_URL__/benchmark" target="_blank">查看公开复现报告</a>）。
    </p>
    <div class="bar">
      <a class="btn btn-pro" href="__CM_URL__/?utm_source=token_check" target="_blank">前往 ChronosMind 免费试用 →</a>
      <a class="btn btn-ghost" href="https://github.com/oriesmith152-ops/chronosmind" target="_blank">查看 ChronosMind 开源仓库</a>
    </div>
    <div style="margin-top:12px;font-size:12.5px;color:var(--muted)">
      一行零 clone 安装：<code>npx github:oriesmith152-ops/chronosmind install --client antigravity</code>
    </div>
  </section>

  <footer style="margin-top:32px;padding-top:16px;border-top:1px solid var(--hairline);display:flex;justify-content:space-between;flex-wrap:wrap;gap:12px;font-size:12.5px;color:var(--muted)">
    <div>MCPGuard × ChronosMind · 100% Local-First Developer Tooling</div>
    <div class="bar">
      <a href="/">MCPGuard 首页</a>
      <a href="/tools">实测工具</a>
      <a href="/limitations">KNOWN_LIMITATIONS.md</a>
      <a href="/refund">7 天退款</a>
      <a href="mailto:__SUPPORT_EMAIL__">Support: __SUPPORT_EMAIL__</a>
    </div>
  </footer>
</div>

<script>
let lastReportMd = '';
let lastCardSvg = '';
let lastCardDate = '';

function estimateTokens(str) {
  const s = String(str || '');
  if (!s.trim()) return 0;
  const cjk = (s.match(/[\u4e00-\u9fff]/g) || []).length;
  const other = s.length - cjk;
  return Math.max(1, Math.round(cjk * 1.5 + other / 4));
}

function escHtml(s) {
  return String(s ?? '').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');
}

function formatM(n) {
  if (n >= 1e6) return (n / 1e6).toFixed(2) + 'M tok';
  if (n >= 1e3) return (n / 1e3).toFixed(1) + 'K tok';
  return n.toLocaleString() + ' tok';
}

function parseItems(raw) {
  const text = raw.trim();
  if (!text) return [];
  try {
    const obj = JSON.parse(text);
    if (obj && Array.isArray(obj.tools)) {
      return obj.tools.map((t, i) => ({
        name: t.name || ('tool_' + (i + 1)),
        kind: 'MCP Tool Schema',
        raw: JSON.stringify(t),
        unpinned: false,
      }));
    }
    if (Array.isArray(obj)) {
      return obj.map((t, i) => ({
        name: (t && (t.name || t.id)) || ('item_' + (i + 1)),
        kind: 'Schema Entry',
        raw: JSON.stringify(t),
        unpinned: false,
      }));
    }
    const srvMap = obj && (obj.mcpServers || obj.servers);
    if (srvMap && typeof srvMap === 'object') {
      return Object.entries(srvMap).map(([k, v]) => {
        const serialized = JSON.stringify({ [k]: v });
        const unpinned = /npx\s+-y|"-y"|"@latest"/i.test(serialized);
        return {
          name: k,
          kind: 'MCP Server Entry',
          raw: serialized,
          unpinned,
        };
      });
    }
    if (obj && typeof obj === 'object') {
      return Object.entries(obj).map(([k, v]) => ({
        name: k,
        kind: 'JSON Section',
        raw: JSON.stringify({ [k]: v }),
        unpinned: /npx\s+-y|"-y"/i.test(JSON.stringify(v)),
      }));
    }
  } catch (e) {
    const sections = text.split(/\n(?=#+\s)/).filter(x => x.trim());
    if (sections.length > 1) {
      return sections.map((sec, i) => ({
        name: (sec.split('\n')[0] || ('Section ' + (i + 1))).replace(/^#+\s*/, '').slice(0, 48),
        kind: 'Skill / Prompt Section',
        raw: sec,
        unpinned: /npx\s+-y/i.test(sec),
      }));
    }
    return [{ name: 'Pasted Config / Skill', kind: 'Raw Text', raw: text, unpinned: /npx\s+-y/i.test(text) }];
  }
  return [];
}

function onTurnsChange(val) {
  document.getElementById('turnsLbl').textContent = Number(val).toLocaleString();
  if (document.getElementById('cfgInput').value.trim()) analyzeConfig();
}

function analyzeConfig() {
  const raw = document.getElementById('cfgInput').value;
  const turns = Number(document.getElementById('turnsSlider').value || 2500);
  const items = parseItems(raw);
  if (!items.length) {
    alert('请先粘贴 MCP 配置 JSON、tools.json 或点击「加载脱敏示例配置」。');
    return;
  }

  const rows = items.map(it => {
    const tok = estimateTokens(it.raw);
    return { ...it, tok, monthly: tok * turns };
  }).sort((a, b) => b.tok - a.tok);

  const totalPerTurn = rows.reduce((s, r) => s + r.tok, 0);
  const totalMonthly = totalPerTurn * turns;
  const bloatRows = rows.filter(r => r.tok >= 800 || r.unpinned);

  document.getElementById('resultWrap').style.display = 'block';
  document.getElementById('copyMdBtn').style.display = 'inline-flex';
  document.getElementById('kItems').textContent = rows.length;
  document.getElementById('kPerTurn').textContent = totalPerTurn.toLocaleString() + ' tok';
  document.getElementById('kMonthly').textContent = formatM(totalMonthly);
  document.getElementById('kBloat').textContent = bloatRows.length;

  document.getElementById('toolRows').innerHTML = rows.map(r => {
    const pct = totalPerTurn ? ((r.tok / totalPerTurn) * 100).toFixed(1) : '0.0';
    let badge = '<span class="pill OK">OK</span>';
    let note = '体积合理';
    if (r.tok >= 1500) {
      badge = '<span class="pill BLOAT">BLOAT</span>';
      note = '单工具 Schema 偏胖，建议精简 description 或按需启用';
    } else if (r.tok >= 600) {
      badge = '<span class="pill WATCH">WATCH</span>';
      note = '中等占位，确认是否每轮对话都需要';
    }
    if (r.unpinned) {
      badge += ' <span class="pill BLOAT">UNPINNED</span>';
      note += ' · 检测到 npx -y 未锁版本拉取风险';
    }
    return `<tr>
      <td><strong>${escHtml(r.name)}</strong></td>
      <td><code>${escHtml(r.kind)}</code></td>
      <td><strong>${r.tok.toLocaleString()}</strong></td>
      <td>${pct}%</td>
      <td>${formatM(r.monthly)}</td>
      <td>${badge} <span style="color:#515154;font-size:12.5px;margin-left:4px">${escHtml(note)}</span></td>
    </tr>`;
  }).join('');

  const wastes = [];
  if (rows.length >= 2) {
    const top2 = rows.slice(0, 2);
    const saveTurn = top2.reduce((s, r) => s + r.tok, 0);
    const savePct = totalPerTurn ? ((saveTurn / totalPerTurn) * 100).toFixed(0) : '0';
    wastes.push(`<strong>1. 禁用或按需加载 Top 2 占位项（${escHtml(top2.map(x => x.name).join(' + '))}）：</strong>每轮立省 <strong>${saveTurn.toLocaleString()} tok</strong>（占总 Schema 体积 ${savePct}%），按 ${turns.toLocaleString()} 轮/月条件估算可减少约 <strong>${formatM(saveTurn * turns)}</strong> 上下文开销。`);
  }
  const unpinned = rows.filter(r => r.unpinned);
  if (unpinned.length) {
    wastes.push(`<strong>2. 锁定远程依赖版本（安全 + 稳定性）：</strong>以下配置使用未锁版本的 <code>npx -y</code>：<code>${escHtml(unpinned.map(x => x.name).join(', '))}</code>，建议锁定版本号并用开源 MCPGuard CLI 做本机三层审计。`);
  }
  if (totalPerTurn >= 4000) {
    wastes.push(`<strong>3. 总 Schema 税偏高（${totalPerTurn.toLocaleString()} tok/轮）：</strong>超过 4,000 tok/轮 会显著挤占推理上下文并降低工具选择准确率，建议按项目拆分 MCP profile，而不是全局常驻。`);
  } else {
    wastes.push(`<strong>3. 总体 Schema 体积可控（${totalPerTurn.toLocaleString()} tok/轮）：</strong>注意如果你粘贴的是精简启动配置 <code>mcp_config.json</code>，实际运行时各 MCP Server 注册的完整 <code>tools/list</code> Schema 通常比启动配置大 5–30 倍；可直接粘贴 <code>tools/list</code> JSON 或用本地 <code>npx github:oriesmith152-ops/mcpguard scan</code> 精确扫描。`);
  }
  wastes.push(`<strong>4. 省下「工具定义税」之后，别忘了「跨对话背景重复税」：</strong>把长期项目决策与偏好交给本地双时间轴记忆 <strong>ChronosMind</strong>（实测平均每次精准召回仅 <strong>75 Token</strong>，自动淘汰旧方案，零泄露）。`);

  document.getElementById('wasteList').innerHTML = wastes.map(w => `<div class="waste-item">${w}</div>`).join('');

  lastReportMd = [
    `# MCP Token 账单体检报告（纯浏览器本地计算，零上传）`,
    `- 识别项数：${rows.length} | 单轮 Schema 合计：${totalPerTurn.toLocaleString()} tok | 条件月估算（${turns.toLocaleString()} 轮/月）：${formatM(totalMonthly)}`,
    ``,
    `| 工具 / Server | 每轮估算 Token | 占比 | 条件月消耗 |`,
    `|---|---:|---:|---:|`,
    ...rows.map(r => `| ${r.name} | ${r.tok.toLocaleString()} | ${totalPerTurn ? ((r.tok / totalPerTurn) * 100).toFixed(1) : '0.0'}% | ${formatM(r.monthly)} |`),
  ].join('\n');

  renderTokenShareCard(rows, totalPerTurn, totalMonthly, turns, bloatRows.length);
}

function sanitizeCardLabel(s, maxLen) {
  let t = String(s ?? '').replace(/[\r\n\t]+/g, ' ').trim();
  // Strip any email or secret-like pattern defensively; card never renders raw config bodies
  t = t.replace(/[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}/g, '[redacted]');
  t = t.replace(/(sk-|ghp_|xkeysib-|MCPG-)[A-Za-z0-9_.-]+/g, '[redacted]');
  if (t.length > maxLen) t = t.slice(0, maxLen - 1) + '…';
  return escHtml(t);
}

function renderTokenShareCard(rows, totalPerTurn, totalMonthly, turns, bloatCount) {
  const today = new Date().toISOString().slice(0, 10);
  lastCardDate = today;
  const top5 = rows.slice(0, 5);
  const top2Save = rows.slice(0, 2).reduce((s, r) => s + r.tok, 0);
  const top2Pct = totalPerTurn ? Math.round((top2Save / totalPerTurn) * 100) : 0;
  const accent = totalPerTurn >= 4000 ? '#c81e1e' : (totalPerTurn >= 1500 ? '#515154' : '#1b7f37');
  const levelText = totalPerTurn >= 4000 ? '高 Schema 税 · 建议瘦身' : (totalPerTurn >= 1500 ? '中等占位 · 可按需裁剪' : '配置轻量 · 体积可控');

  const barRows = top5.map((r, idx) => {
    const y = 684 + idx * 88;
    const pct = totalPerTurn ? ((r.tok / totalPerTurn) * 100) : 0;
    const barW = Math.max(24, Math.round((pct / 100) * 610));
    const nm = sanitizeCardLabel(r.name, 28);
    const fill = r.tok >= 1500 ? '#1d1d1f' : (r.tok >= 600 ? '#6e6e73' : '#0066cc');
    return `
    <rect x="84" y="${y}" width="912" height="72" rx="16" fill="#ffffff" fill-opacity="0.82" stroke="#e5e5ea" stroke-width="1"/>
    <text x="108" y="${y + 30}" font-size="20" font-weight="600" fill="#1d1d1f">${idx + 1}. ${nm}</text>
    <text x="972" y="${y + 30}" text-anchor="end" font-size="20" font-weight="700" fill="#1d1d1f">${r.tok.toLocaleString()} tok (${pct.toFixed(1)}%)</text>
    <rect x="108" y="${y + 44}" width="610" height="10" rx="5" fill="#e5e5ea"/>
    <rect x="108" y="${y + 44}" width="${barW}" height="10" rx="5" fill="${fill}"/>
    <text x="972" y="${y + 56}" text-anchor="end" font-size="15" fill="#86868b">月估算 ${escHtml(formatM(r.monthly))}</text>`;
  }).join('');

  const saveLine = rows.length >= 2
    ? `禁用 Top 2 占位工具，每轮立省 ${top2Save.toLocaleString()} tok（占 ${top2Pct}%），按 ${turns.toLocaleString()} 轮/月约省 ${formatM(top2Save * turns)}`
    : `共识别 ${rows.length} 项配置，单轮合计 ${totalPerTurn.toLocaleString()} tok（可用本地 CLI 扫描完整 tools/list）`;

  lastCardSvg = `<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="1440" viewBox="0 0 1080 1440" role="img" aria-label="MCPGuard Token Bill Audit 3:4 Share Card">
  <defs>
    <linearGradient id="tbg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#ffffff"/>
      <stop offset="55%" stop-color="#f5f5f7"/>
      <stop offset="100%" stop-color="#eef3fa"/>
    </linearGradient>
    <radialGradient id="torb" cx="80%" cy="10%" r="55%">
      <stop offset="0%" stop-color="#cce0f8" stop-opacity="0.55"/>
      <stop offset="100%" stop-color="#f5f5f7" stop-opacity="0"/>
    </radialGradient>
  </defs>
  <rect width="1080" height="1440" fill="url(#tbg)"/>
  <rect width="1080" height="1440" fill="url(#torb)"/>
  <g font-family="-apple-system,BlinkMacSystemFont,'SF Pro Display','PingFang SC','Helvetica Neue',sans-serif">
    <rect x="56" y="48" width="286" height="48" rx="24" fill="#ffffff" fill-opacity="0.82" stroke="#e5e5ea" stroke-width="1"/>
    <text x="199" y="79" text-anchor="middle" font-size="21" font-weight="700" fill="#1d1d1f">MCP Token 账单体检</text>
    <rect x="816" y="50" width="208" height="44" rx="22" fill="#ffffff" fill-opacity="0.82" stroke="#e5e5ea" stroke-width="1"/>
    <text x="920" y="78" text-anchor="middle" font-size="18" font-weight="600" fill="#86868b">${escHtml(today)}</text>

    <text x="56" y="156" font-size="40" font-weight="700" letter-spacing="-1" fill="#1d1d1f">我的 MCP 工具 Schema Token 体检卡</text>
    <text x="56" y="198" font-size="20" fill="#86868b">纯浏览器本地计算 · 零上传 · 仅展示汇总指标，不含配置原文</text>

    <!-- Main KPI Summary -->
    <rect x="56" y="228" width="968" height="352" rx="28" fill="#ffffff" fill-opacity="0.84" stroke="#e5e5ea" stroke-width="1.2"/>
    <rect x="88" y="256" width="320" height="42" rx="21" fill="#f5f5f7"/>
    <text x="248" y="283" text-anchor="middle" font-size="18" font-weight="600" fill="${accent}">${escHtml(levelText)}</text>

    <text x="88" y="346" font-size="20" font-weight="600" fill="#86868b">单轮 Schema Token 合计</text>
    <text x="88" y="418" font-size="64" font-weight="700" letter-spacing="-2" fill="#1d1d1f">${totalPerTurn.toLocaleString()} tok</text>

    <text x="590" y="346" font-size="20" font-weight="600" fill="#86868b">条件月度估算（${turns.toLocaleString()} 轮/月）</text>
    <text x="590" y="418" font-size="54" font-weight="700" letter-spacing="-1.5" fill="#1d1d1f">${escHtml(formatM(totalMonthly))}</text>

    <rect x="88" y="460" width="286" height="86" rx="16" fill="#f5f5f7" stroke="#e5e5ea"/>
    <text x="112" y="494" font-size="17" fill="#86868b">识别工具 / Server 数</text>
    <text x="112" y="530" font-size="30" font-weight="700" fill="#1d1d1f">${rows.length} 项</text>

    <rect x="396" y="460" width="286" height="86" rx="16" fill="#f5f5f7" stroke="#e5e5ea"/>
    <text x="420" y="494" font-size="17" fill="#86868b">建议优先瘦身项</text>
    <text x="420" y="530" font-size="30" font-weight="700" fill="#1d1d1f">${bloatCount} 项</text>

    <rect x="704" y="460" width="288" height="86" rx="16" fill="#f5f5f7" stroke="#e5e5ea"/>
    <text x="728" y="494" font-size="17" fill="#86868b">隐私与上传</text>
    <text x="728" y="530" font-size="26" font-weight="700" fill="#1b7f37">0 上传 (本地算)</text>

    <!-- Top 5 Ranking -->
    <text x="56" y="654" font-size="24" font-weight="700" fill="#1d1d1f">Top ${top5.length} 工具 Schema 占位排行（不含配置原文）</text>
    ${barRows}

    <!-- Savings Highlight -->
    <rect x="56" y="1146" width="968" height="106" rx="20" fill="#ffffff" fill-opacity="0.86" stroke="#e5e5ea" stroke-width="1.2"/>
    <text x="86" y="1186" font-size="20" font-weight="700" fill="#1d1d1f">优先瘦身建议 &amp; 跨对话记忆省税</text>
    <text x="86" y="1224" font-size="18" fill="#515154">${sanitizeCardLabel(saveLine, 60)}</text>

    <!-- Footer -->
    <rect x="56" y="1274" width="968" height="122" rx="20" fill="#ffffff" fill-opacity="0.82" stroke="#e5e5ea" stroke-width="1"/>
    <text x="84" y="1314" font-size="17" font-weight="600" fill="#515154">条件算术估算（每轮 Token × 月轮次）；Prompt Caching 可降计费，但仍占上下文窗口</text>
    <text x="84" y="1346" font-size="16" fill="#86868b">数据与页面实时一致 · 本图不含任何配置原文、密钥或用户邮箱 · 本地零上传</text>
    <text x="84" y="1378" font-size="16" font-weight="600" fill="#0066cc">MCPGuard (/token-check) × ChronosMind (100 条压测 30/30 命中 · 均值 175 tok)</text>
  </g>
</svg>`;

  const preview = document.getElementById('tokenCardPreview');
  preview.src = 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(lastCardSvg);
  document.getElementById('cardExportStatus').textContent = '';
}

function downloadTokenCardSvg() {
  if (!lastCardSvg) return;
  const blob = new Blob([lastCardSvg], { type: 'image/svg+xml;charset=utf-8' });
  const a = document.createElement('a');
  const fname = `mcpguard-token-bill-3x4-${lastCardDate || 'snapshot'}.svg`;
  a.href = URL.createObjectURL(blob);
  a.download = fname;
  document.body.appendChild(a);
  a.click();
  a.remove();
  document.getElementById('cardExportStatus').textContent = '✅ 已导出 3:4 SVG：' + fname;
}

function downloadTokenCardPng() {
  if (!lastCardSvg) return;
  const fname = `mcpguard-token-bill-3x4-${lastCardDate || 'snapshot'}.png`;
  const blob = new Blob([lastCardSvg], { type: 'image/svg+xml;charset=utf-8' });
  const url = URL.createObjectURL(blob);
  const img = new Image();
  img.onload = () => {
    const canvas = document.createElement('canvas');
    canvas.width = 1080;
    canvas.height = 1440;
    const ctx = canvas.getContext('2d');
    ctx.drawImage(img, 0, 0, 1080, 1440);
    URL.revokeObjectURL(url);
    canvas.toBlob(pngBlob => {
      if (!pngBlob) { downloadTokenCardSvg(); return; }
      const a = document.createElement('a');
      a.href = URL.createObjectURL(pngBlob);
      a.download = fname;
      document.body.appendChild(a);
      a.click();
      a.remove();
      document.getElementById('cardExportStatus').textContent = '✅ 已导出小红书 3:4 PNG (1080×1440)：' + fname;
    }, 'image/png');
  };
  img.onerror = () => { URL.revokeObjectURL(url); downloadTokenCardSvg(); };
  img.src = url;
}

function copyMarkdown() {
  if (!lastReportMd) return;
  navigator.clipboard.writeText(lastReportMd).catch(() => {});
  const b = document.getElementById('copyMdBtn');
  b.textContent = '已复制 Markdown ✅';
  setTimeout(() => { b.textContent = '复制 Markdown 清单'; }, 1800);
}

function loadSample() {
  const sample = {
    tools: [
      {
        name: "github_monolith_search_and_manage",
        description: "Comprehensive GitHub tool supporting issues, PRs, code search, workflow runs, release notes, branch protection, review comments, repository dispatch, and organization billing queries across multiple repositories with verbose parameter examples and nested filter syntax.",
        inputSchema: {
          type: "object",
          properties: {
            owner: { type: "string", description: "Repository owner login or organization slug." },
            repo: { type: "string", description: "Repository name without .git suffix." },
            action: { type: "string", enum: ["list_issues", "create_pr", "merge_pr", "list_workflows", "search_code", "update_protection", "create_release", "audit_members"], description: "Operation mode to execute against GitHub REST or GraphQL API." },
            filters: { type: "object", properties: { state: { type: "string" }, labels: { type: "array", items: { type: "string" } }, author: { type: "string" }, since: { type: "string" }, sort: { type: "string" }, direction: { type: "string" }, per_page: { type: "integer" } } },
            payload: { type: "object", description: "Arbitrary JSON payload for create/update operations including title, body, reviewers, assignees, milestone, draft flag, base branch, head branch, and commit strategy." }
          },
          required: ["owner", "repo", "action"]
        }
      },
      {
        name: "browser_automation_full_suite",
        description: "Controls a full headless browser with DOM inspection, network interception, cookie management, viewport emulation, PDF export, trace recording, accessibility tree snapshot, and multi-tab script execution.",
        inputSchema: {
          type: "object",
          properties: {
            url: { type: "string" },
            actions: { type: "array", items: { type: "object", properties: { type: { type: "string" }, selector: { type: "string" }, value: { type: "string" }, timeoutMs: { type: "integer" } } } }
          }
        }
      },
      {
        name: "chronos_recall",
        description: "Recall compact (<600 token) active bi-temporal memories using SQLite FTS5 BM25, excluding superseded outdated facts.",
        inputSchema: {
          type: "object",
          properties: { query: { type: "string" }, limit: { type: "integer", default: 8 } },
          required: ["query"]
        }
      }
    ]
  };
  document.getElementById('cfgInput').value = JSON.stringify(sample, null, 2);
  analyzeConfig();
}

function clearInput() {
  document.getElementById('cfgInput').value = '';
  document.getElementById('resultWrap').style.display = 'none';
  document.getElementById('copyMdBtn').style.display = 'none';
}
</script>
</body>
</html>"""


def render_token_check_html(cfg: dict) -> str:
    se = html.escape(cfg.get("support_email", "oriesmith152@gmail.com"), quote=True)
    cm_url = html.escape(cfg.get("chronosmind_url", "https://chronosmind-production.up.railway.app"), quote=True)
    gh_url = html.escape(cfg.get("github_repo_url", "https://github.com/oriesmith152-ops/mcpguard"), quote=True)
    return (
        TOKEN_CHECK_TEMPLATE
        .replace("__SUPPORT_EMAIL__", se)
        .replace("__CM_URL__", cm_url)
        .replace("__GH_URL__", gh_url)
    )


def render_tested_tools_html(cfg: dict) -> str:
    se = html.escape(cfg.get("support_email", "oriesmith152@gmail.com"), quote=True)
    cm_url = html.escape(cfg.get("chronosmind_url", "https://chronosmind-production.up.railway.app"), quote=True)
    tools = cfg.get("tested_tools") or []
    cards = []
    for item in tools:
        name = html.escape(str(item.get("name", "")))
        cat = html.escape(str(item.get("category", "")))
        note = html.escape(str(item.get("tested_note", "")))
        aff_url = str(item.get("affiliate_url", "")).strip()
        off_url = str(item.get("official_url", "")).strip()
        aff_status = html.escape(str(item.get("affiliate_status", "Affiliate 待申请")))
        if aff_url.startswith("http://") or aff_url.startswith("https://"):
            cta = (
                f'<a class="btn" href="{html.escape(aff_url, quote=True)}" target="_blank" rel="noopener sponsored">访问实测入口（Affiliate）→</a>'
                ' <span class="pill CAT">已启用返佣披露</span>'
            )
        elif off_url.startswith("http://") or off_url.startswith("https://"):
            cta = (
                f'<a class="btn" href="{html.escape(off_url, quote=True)}" target="_blank" rel="noopener noreferrer">访问官网 →</a>'
                f' <span class="pill WAIT">{aff_status}</span>'
            )
        else:
            cta = f'<span class="pill WAIT">{aff_status}</span>'
        cards.append(
            '<div class="tool-card">'
            '<div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap">'
            f'<h3 style="margin:0;font-size:17px">{name}</h3>'
            f'<span class="pill CAT">{cat}</span>'
            '</div>'
            f'<p style="margin:12px 0 16px;color:#515154;font-size:14px;line-height:1.6">{note}</p>'
            f'<div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center">{cta}</div>'
            '</div>'
        )

    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width,initial-scale=1" />
<title>实测工具清单 — MCPGuard &amp; ChronosMind 工程栈</title>
<style>
  :root {{ --bg:#f5f5f7; --glass:rgba(255,255,255,.72); --border:rgba(255,255,255,.92); --line:#e5e5ea; --text:#1d1d1f; --muted:#86868b; --blue:#0066cc; }}
  * {{ box-sizing:border-box; }}
  body {{ margin:0; font-family:-apple-system,BlinkMacSystemFont,"SF Pro Display","PingFang SC","Helvetica Neue",sans-serif; background:radial-gradient(60% 48% at 18% 0%,rgba(204,224,248,.54),transparent 68%),radial-gradient(50% 44% at 84% 12%,rgba(216,226,244,.46),transparent 66%),#f5f5f7; color:var(--text); -webkit-font-smoothing:antialiased; }}
  .wrap {{ max-width:1040px; margin:0 auto; padding:24px 24px 80px; }}
  nav {{ display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:12px; padding:12px 20px; margin-bottom:48px; background:var(--glass); backdrop-filter:saturate(180%) blur(24px); -webkit-backdrop-filter:saturate(180%) blur(24px); border:1px solid var(--border); border-radius:999px; box-shadow:inset 0 1px 0 #fff,0 12px 32px rgba(29,29,31,.06); }}
  .btn {{ background:var(--blue); color:#fff; border:none; border-radius:999px; padding:9px 16px; font-weight:600; cursor:pointer; font-size:13px; text-decoration:none; display:inline-flex; align-items:center; gap:6px; transition:transform .3s cubic-bezier(.22,1,.36,1),background .2s ease; }}
  .btn:hover {{ background:#0055b3; transform:translateY(-1px); }}
  .btn-ghost {{ background:rgba(255,255,255,.82); color:var(--text); border:1px solid rgba(29,29,31,.1); }}
  .btn-ghost:hover {{ background:#fff; color:var(--blue); }}
  .head {{ text-align:center; max-width:720px; margin:0 auto 36px; }}
  .head h1 {{ margin:0 0 12px; font-size:clamp(30px,4.2vw,44px); font-weight:700; letter-spacing:-0.035em; line-height:1.12; }}
  .head p {{ margin:0; color:var(--muted); font-size:17px; line-height:1.56; }}
  .notice {{ background:var(--glass); backdrop-filter:saturate(180%) blur(20px); border:1px solid var(--border); border-radius:20px; padding:16px 20px; font-size:13.5px; color:#515154; line-height:1.65; margin-bottom:24px; box-shadow:inset 0 1px 0 #fff,0 8px 24px rgba(29,29,31,.04); }}
  .grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(300px,1fr)); gap:20px; }}
  .tool-card {{ background:var(--glass); backdrop-filter:saturate(180%) blur(24px); -webkit-backdrop-filter:saturate(180%) blur(24px); border:1px solid var(--border); border-radius:24px; padding:24px; box-shadow:inset 0 1px 0 #fff,0 16px 40px rgba(29,29,31,.06); transition:transform .34s cubic-bezier(.22,1,.36,1); }}
  .tool-card:hover {{ transform:translateY(-2px); }}
  .pill {{ display:inline-block; padding:4px 10px; border-radius:999px; font-size:11px; font-weight:600; }}
  .CAT {{ background:rgba(29,29,31,.06); color:#515154; }}
  .WAIT {{ background:rgba(29,29,31,.08); color:#3a3a3c; }}
  code {{ background:rgba(29,29,31,.06); padding:2px 6px; border-radius:6px; font-size:12px; }}
  a {{ color:var(--blue); text-decoration:none; }}
</style>
</head>
<body>
<div class="wrap">
  <nav>
    <div style="font-weight:700;font-size:17px;letter-spacing:-0.02em">实测工具清单 / Tested Stack</div>
    <div style="display:flex;gap:8px;flex-wrap:wrap">
      <a class="btn btn-ghost" href="/">← MCPGuard 首页</a>
      <a class="btn btn-ghost" href="/token-check">Token 账单体检</a>
      <a class="btn btn-ghost" href="{cm_url}" target="_blank">ChronosMind</a>
    </div>
  </nav>

  <div class="head">
    <h1>我们在实际开发与上线中真实跑过的工具</h1>
    <p>只列我们在 MCPGuard 与 ChronosMind 生产环境真实部署、踩过坑并验证过效果的工具，不收软文、不编造对比数字。</p>
  </div>

  <div class="notice">
    <strong style="color:var(--text)">Affiliate 利益披露：</strong>本页结构已预留外部工具 Affiliate 返佣链接位（当前占位，后续补齐时会明确标注 <code>rel="sponsored"</code>）。是否含返佣不影响实测结论与踩坑记录。
  </div>

  <div class="grid">
    {''.join(cards)}
  </div>

  <footer style="margin-top:40px;padding-top:16px;border-top:1px solid var(--line);display:flex;justify-content:space-between;flex-wrap:wrap;gap:12px;font-size:12.5px;color:var(--muted)">
    <div>MCPGuard · Tested Tools Directory</div>
    <div style="display:flex;gap:16px;flex-wrap:wrap">
      <a href="/">MCPGuard</a>
      <a href="/token-check">Token 账单体检</a>
      <a href="/limitations">KNOWN_LIMITATIONS.md</a>
      <a href="mailto:{se}">Support: {se}</a>
    </div>
  </footer>
</div>
</body>
</html>"""

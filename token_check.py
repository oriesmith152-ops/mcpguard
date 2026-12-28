#!/usr/bin/env python3
"""Standalone HTML views for MCPGuard:
1. `/token-check` — Free 100% browser-local MCP Token Bill Auditor (zero server upload)
   with per-tool Schema Token breakdown, monthly waste checklist, and ChronosMind funnel.
2. `/tools` — Tested Tools directory placeholder structured for future affiliate links
   with transparent disclosure and zero fabricated benchmarks.
"""
import html


def render_token_check_html(cfg: dict) -> str:
    se = html.escape(cfg.get("support_email", "oriesmith152@gmail.com"), quote=True)
    cm_url = html.escape(cfg.get("chronosmind_url", "https://chronosmind-production.up.railway.app"), quote=True)
    gh_url = html.escape(cfg.get("github_repo_url", "https://github.com/oriesmith152-ops/mcpguard"), quote=True)
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width,initial-scale=1" />
<title>MCP Token 账单体检 — 免费算清每个工具的 Schema Token 与月度浪费</title>
<style>
  :root {{ --bg:#070c1a; --card:#10182f; --card2:#0b1224; --border:#23325c; --text:#eef2ff; --muted:#94a3b8; --cyan:#38bdf8; --green:#22c55e; --amber:#f59e0b; --red:#ef4444; --violet:#8b5cf6; }}
  * {{ box-sizing:border-box; }}
  body {{ margin:0; font-family:-apple-system,BlinkMacSystemFont,"PingFang SC","SF Pro Display",sans-serif; background:radial-gradient(circle at 80% 0%,#1e1b4b,#070c1a 55%); color:var(--text); }}
  .wrap {{ max-width:1100px; margin:0 auto; padding:24px 18px 76px; }}
  nav {{ display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px; margin-bottom:20px; }}
  .logo {{ display:flex; align-items:center; gap:9px; font-weight:800; font-size:19px; }}
  .tag {{ background:rgba(34,197,94,.16); color:#86efac; font-size:11px; padding:3px 9px; border-radius:999px; font-weight:700; }}
  .hero {{ background:linear-gradient(135deg,rgba(30,41,89,.86),rgba(15,23,42,.95)); border:1px solid #2c3f75; border-radius:20px; padding:26px; margin-bottom:18px; }}
  .hero h1 {{ margin:0 0 10px; font-size:30px; line-height:1.22; }}
  .hero p {{ margin:0 0 14px; color:#cbd5e1; font-size:14.5px; line-height:1.65; max-width:860px; }}
  .card {{ background:var(--card); border:1px solid var(--border); border-radius:16px; padding:20px; margin-bottom:18px; }}
  .card h2 {{ margin:0 0 10px; font-size:17px; display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px; }}
  textarea {{ width:100%; min-height:190px; background:#060a16; color:#e2e8f0; border:1px solid var(--border); border-radius:12px; padding:12px; font-family:ui-monospace,Menlo,monospace; font-size:12px; line-height:1.5; }}
  .btn {{ background:linear-gradient(135deg,#0284c7,#2563eb); color:#fff; border:none; border-radius:10px; padding:9px 16px; font-weight:700; cursor:pointer; font-size:13px; text-decoration:none; display:inline-flex; align-items:center; gap:6px; }}
  .btn-pro {{ background:linear-gradient(135deg,#7c3aed,#db2777); }}
  .btn-ghost {{ background:#132040; border:1px solid var(--border); }}
  .bar {{ display:flex; gap:10px; flex-wrap:wrap; align-items:center; }}
  .kpis {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(200px,1fr)); gap:12px; margin:14px 0; }}
  .kpi {{ background:#080e1f; border:1px solid #1e2d55; border-radius:12px; padding:14px; }}
  .kpi .lbl {{ font-size:12px; color:var(--muted); }}
  .kpi .val {{ font-size:24px; font-weight:800; margin-top:4px; color:var(--cyan); }}
  table {{ width:100%; border-collapse:collapse; font-size:13px; }}
  th, td {{ text-align:left; padding:10px 8px; border-bottom:1px solid #1d2849; vertical-align:top; }}
  th {{ color:var(--muted); font-size:12px; }}
  .pill {{ display:inline-block; padding:2px 8px; border-radius:999px; font-size:11px; font-weight:700; }}
  .BLOAT {{ background:rgba(239,68,68,.22); color:#fca5a5; }}
  .WATCH {{ background:rgba(245,158,11,.2); color:#fde68a; }}
  .OK {{ background:rgba(34,197,94,.16); color:#86efac; }}
  .waste-item {{ background:#080e1f; border:1px solid #26396b; border-radius:11px; padding:12px 14px; margin-bottom:10px; font-size:13px; line-height:1.6; }}
  .chronos-cta {{ background:linear-gradient(135deg,rgba(124,58,237,.22),rgba(14,165,233,.16)); border:1px solid #6d28d9; border-radius:18px; padding:24px; margin-top:20px; }}
  code {{ background:#060a16; padding:2px 6px; border-radius:6px; font-size:12px; color:#93c5fd; }}
  a {{ color:#93c5fd; }}
</style>
</head>
<body>
<div class="wrap">
  <nav>
    <div class="logo">🧮 MCP Token 账单体检 <span class="tag">100% 浏览器本地算 · 零上传</span></div>
    <div class="bar">
      <a class="btn btn-ghost" href="/">← 返回 MCPGuard 安全体检</a>
      <a class="btn btn-ghost" href="/tools">实测工具</a>
      <a class="btn btn-ghost" href="{gh_url}" target="_blank">GitHub</a>
    </div>
  </nav>

  <section class="hero">
    <h1>粘贴你的 MCP 配置，1 秒算清每个工具的 Schema Token 与月度浪费清单</h1>
    <p>很多开发者账单飙升、上下文变钝，并不是模型贵，而是几十个 MCP 工具的 Schema 定义每轮都在静默占位。把 <code>mcp_config.json</code>、<code>claude_desktop_config.json</code>、<code>tools.json</code> 或 <code>SKILL.md</code> 粘贴到下方即可逐项拆解。</p>
    <div style="font-size:12.5px;color:#86efac;font-weight:700">🔒 本地零上传承诺：本页全部解析与估算 100% 在你的浏览器本地 JavaScript 中完成，绝不向任何服务器发送你粘贴的配置（随时可按 F12 打开 Network 面板验证）。</div>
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
    <div class="bar" style="margin-top:12px;justify-content:space-between">
      <div class="bar">
        <label style="font-size:13px;color:#cbd5e1">条件估算轮次（轮/月）：<strong id="turnsLbl" style="color:#fde68a">2,500</strong></label>
        <input type="range" id="turnsSlider" min="500" max="10000" step="500" value="2500" oninput="onTurnsChange(this.value)" style="width:180px" />
      </div>
      <div class="bar">
        <button class="btn btn-pro" onclick="analyzeConfig()">开始本地 Token 体检 →</button>
        <button class="btn btn-ghost" id="copyMdBtn" onclick="copyMarkdown()" style="display:none">复制 Markdown 清单</button>
      </div>
    </div>
    <div style="margin-top:8px;font-size:11.5px;color:var(--muted)">
      估算口径透明说明：采用确定性估算公式（英文/符号约 4 字符 = 1 token，中文约 1 字符 ≈ 1.5 token）。月度总 Token 为条件算术 <code>每轮 Schema Token × 月轮次</code>；Prompt Caching 可降低计费单价，但臃肿 Schema 仍持续占用上下文窗口并增加工具误选噪声。
    </div>
  </div>

  <div id="resultWrap" style="display:none">
    <div class="card">
      <h2>2. 体检总览与逐工具 Schema Token 拆解</h2>
      <div class="kpis">
        <div class="kpi"><div class="lbl">识别工具 / Server 项数</div><div class="val" id="kItems">0</div></div>
        <div class="kpi"><div class="lbl">单轮 Schema Token 合计</div><div class="val" id="kPerTurn" style="color:#fde68a">0</div></div>
        <div class="kpi"><div class="lbl">条件月度占用（按设定轮次）</div><div class="val" id="kMonthly" style="color:#fca5a5">0</div></div>
        <div class="kpi"><div class="lbl">建议优先瘦身项</div><div class="val" id="kBloat" style="color:#c4b5fd">0</div></div>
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
  </div>

  <section class="chronos-cta">
    <div style="font-size:12px;font-weight:800;color:#c4b5fd;letter-spacing:0.4px">下一步：省完「工具 Schema 税」，再省掉「每轮重复背景税」</div>
    <h2 style="margin:6px 0 10px;font-size:22px;color:#f8fafc">🧠 ChronosMind：AI 工具会忘，只记住现在仍然成立的事</h2>
    <p style="margin:0 0 14px;font-size:14px;color:#e2e8f0;line-height:1.65">
      清掉臃肿 MCP 工具能帮你省下固定 Schema Token；但真正吃光上下文的，往往是每次新对话反复粘贴项目架构、历史决策与避坑偏好。
      <strong>ChronosMind</strong> 用本地双时间轴 SQLite + FTS5 BM25 跨 Antigravity / Claude Code / Cursor 共享记忆，旧方案变更自动淘汰（<code>SUPERSEDED</code>）。
      双客户端实测：<strong>26 条记忆、6 条自动淘汰、12/12 跨工具命中、平均每次召回仅 75 Token、零旧记忆泄露</strong>（100% 本地零上传）。
    </p>
    <div class="bar">
      <a class="btn btn-pro" href="{cm_url}/?utm_source=token_check" target="_blank">前往 ChronosMind 免费试用 →</a>
      <a class="btn btn-ghost" href="https://github.com/oriesmith152-ops/chronosmind" target="_blank">查看 ChronosMind 开源仓库</a>
    </div>
    <div style="margin-top:10px;font-size:12px;color:#cbd5e1">
      一行零 clone 安装：<code>npx github:oriesmith152-ops/chronosmind install --client antigravity</code>
    </div>
  </section>

  <footer style="margin-top:26px;padding-top:14px;border-top:1px solid #1d2849;display:flex;justify-content:space-between;flex-wrap:wrap;gap:10px;font-size:12px;color:var(--muted)">
    <div>🛡️ MCPGuard × 🧠 ChronosMind · 100% Local-First Developer Tooling</div>
    <div class="bar">
      <a href="/">MCPGuard 首页</a>
      <a href="/tools">实测工具</a>
      <a href="/limitations">KNOWN_LIMITATIONS.md</a>
      <a href="/refund">7 天退款</a>
      <a href="mailto:{se}">Support: {se}</a>
    </div>
  </footer>
</div>

<script>
let lastReportMd = '';

function estimateTokens(str) {{
  const s = String(str || '');
  if (!s.trim()) return 0;
  const cjk = (s.match(/[\\u4e00-\\u9fff]/g) || []).length;
  const other = s.length - cjk;
  return Math.max(1, Math.round(cjk * 1.5 + other / 4));
}}

function escHtml(s) {{
  return String(s ?? '').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');
}}

function formatM(n) {{
  if (n >= 1e6) return (n / 1e6).toFixed(2) + 'M tok';
  if (n >= 1e3) return (n / 1e3).toFixed(1) + 'K tok';
  return n.toLocaleString() + ' tok';
}}

function parseItems(raw) {{
  const text = raw.trim();
  if (!text) return [];
  try {{
    const obj = JSON.parse(text);
    // Case 1: MCP tools/list response {{ tools: [...] }}
    if (obj && Array.isArray(obj.tools)) {{
      return obj.tools.map((t, i) => ({{
        name: t.name || ('tool_' + (i + 1)),
        kind: 'MCP Tool Schema',
        raw: JSON.stringify(t),
        unpinned: false,
      }}));
    }}
    // Case 2: Raw array of tools
    if (Array.isArray(obj)) {{
      return obj.map((t, i) => ({{
        name: (t && (t.name || t.id)) || ('item_' + (i + 1)),
        kind: 'Schema Entry',
        raw: JSON.stringify(t),
        unpinned: false,
      }}));
    }}
    // Case 3: MCP client config {{ mcpServers: {{ ... }} }}
    const srvMap = obj && (obj.mcpServers || obj.servers);
    if (srvMap && typeof srvMap === 'object') {{
      return Object.entries(srvMap).map(([k, v]) => {{
        const serialized = JSON.stringify({{ [k]: v }});
        const unpinned = /npx\\s+-y|\"-y\"|\"@latest\"/i.test(serialized);
        // Note: client mcp_config only holds launch entries; if tool schemas are embedded, count full serialized payload
        return {{
          name: k,
          kind: 'MCP Server Entry',
          raw: serialized,
          unpinned,
        }};
      }});
    }}
    // Case 4: Generic JSON object — split top-level keys
    if (obj && typeof obj === 'object') {{
      return Object.entries(obj).map(([k, v]) => ({{
        name: k,
        kind: 'JSON Section',
        raw: JSON.stringify({{ [k]: v }}),
        unpinned: /npx\\s+-y|\"-y\"/i.test(JSON.stringify(v)),
      }}));
    }}
  }} catch (e) {{
    // Fallback: Markdown / SKILL.md split by headings
    const sections = text.split(/\\n(?=#+\\s)/).filter(x => x.trim());
    if (sections.length > 1) {{
      return sections.map((sec, i) => ({{
        name: (sec.split('\\n')[0] || ('Section ' + (i + 1))).replace(/^#+\\s*/, '').slice(0, 48),
        kind: 'Skill / Prompt Section',
        raw: sec,
        unpinned: /npx\\s+-y/i.test(sec),
      }}));
    }}
    return [{{ name: 'Pasted Config / Skill', kind: 'Raw Text', raw: text, unpinned: /npx\\s+-y/i.test(text) }}];
  }}
  return [];
}}

function onTurnsChange(val) {{
  document.getElementById('turnsLbl').textContent = Number(val).toLocaleString();
  if (document.getElementById('cfgInput').value.trim()) analyzeConfig();
}}

function analyzeConfig() {{
  const raw = document.getElementById('cfgInput').value;
  const turns = Number(document.getElementById('turnsSlider').value || 2500);
  const items = parseItems(raw);
  if (!items.length) {{
    alert('请先粘贴 MCP 配置 JSON、tools.json 或点击「加载脱敏示例配置」。');
    return;
  }}

  const rows = items.map(it => {{
    const tok = estimateTokens(it.raw);
    return {{ ...it, tok, monthly: tok * turns }};
  }}).sort((a, b) => b.tok - a.tok);

  const totalPerTurn = rows.reduce((s, r) => s + r.tok, 0);
  const totalMonthly = totalPerTurn * turns;
  const bloatRows = rows.filter(r => r.tok >= 800 || r.unpinned);

  document.getElementById('resultWrap').style.display = 'block';
  document.getElementById('copyMdBtn').style.display = 'inline-flex';
  document.getElementById('kItems').textContent = rows.length;
  document.getElementById('kPerTurn').textContent = totalPerTurn.toLocaleString() + ' tok';
  document.getElementById('kMonthly').textContent = formatM(totalMonthly);
  document.getElementById('kBloat').textContent = bloatRows.length;

  document.getElementById('toolRows').innerHTML = rows.map(r => {{
    const pct = totalPerTurn ? ((r.tok / totalPerTurn) * 100).toFixed(1) : '0.0';
    let badge = '<span class="pill OK">OK</span>';
    let note = '体积合理';
    if (r.tok >= 1500) {{
      badge = '<span class="pill BLOAT">BLOAT</span>';
      note = '单工具 Schema 偏胖，建议精简 description 或按需启用';
    }} else if (r.tok >= 600) {{
      badge = '<span class="pill WATCH">WATCH</span>';
      note = '中等占位，确认是否每轮对话都需要';
    }}
    if (r.unpinned) {{
      badge += ' <span class="pill BLOAT">UNPINNED</span>';
      note += ' · 检测到 npx -y 未锁版本拉取风险';
    }}
    return `<tr>
      <td><strong>${{escHtml(r.name)}}</strong></td>
      <td><code>${{escHtml(r.kind)}}</code></td>
      <td><strong>${{r.tok.toLocaleString()}}</strong></td>
      <td>${{pct}}%</td>
      <td>${{formatM(r.monthly)}}</td>
      <td>${{badge}} <span style="color:#cbd5e1;font-size:12px;margin-left:4px">${{escHtml(note)}}</span></td>
    </tr>`;
  }}).join('');

  const wastes = [];
  if (rows.length >= 2) {{
    const top2 = rows.slice(0, 2);
    const saveTurn = top2.reduce((s, r) => s + r.tok, 0);
    const savePct = totalPerTurn ? ((saveTurn / totalPerTurn) * 100).toFixed(0) : '0';
    wastes.push(`<strong>1. 禁用或按需加载 Top 2 占位项（${{escHtml(top2.map(x => x.name).join(' + '))}}）：</strong>每轮立省 <strong>${{saveTurn.toLocaleString()}} tok</strong>（占总 Schema 体积 ${{savePct}}%），按 ${{turns.toLocaleString()}} 轮/月条件估算可减少约 <strong>${{formatM(saveTurn * turns)}}</strong> 上下文开销。`);
  }}
  const unpinned = rows.filter(r => r.unpinned);
  if (unpinned.length) {{
    wastes.push(`<strong>2. 锁定远程依赖版本（安全 + 稳定性）：</strong>以下配置使用未锁版本的 <code>npx -y</code>：<code>${{escHtml(unpinned.map(x => x.name).join(', '))}}</code>，建议锁定版本号并用开源 MCPGuard CLI 做本机三层审计。`);
  }}
  if (totalPerTurn >= 4000) {{
    wastes.push(`<strong>3. 总 Schema 税偏高（${{totalPerTurn.toLocaleString()}} tok/轮）：</strong>超过 4,000 tok/轮 会显著挤占推理上下文并降低工具选择准确率，建议按项目拆分 MCP profile，而不是全局常驻。`);
  }} else {{
    wastes.push(`<strong>3. 总体 Schema 体积可控（${{totalPerTurn.toLocaleString()}} tok/轮）：</strong>注意如果你粘贴的是精简启动配置 <code>mcp_config.json</code>，实际运行时各 MCP Server 注册的完整 <code>tools/list</code> Schema 通常比启动配置大 5–30 倍；可直接粘贴 <code>tools/list</code> JSON 或用本地 <code>npx github:oriesmith152-ops/mcpguard scan</code> 精确扫描。`);
  }}
  wastes.push(`<strong>4. 省下「工具定义税」之后，别忘了「跨对话背景重复税」：</strong>把长期项目决策与偏好交给本地双时间轴记忆 <strong>ChronosMind</strong>（实测平均每次精准召回仅 <strong>75 Token</strong>，自动淘汰旧方案，零泄露）。`);

  document.getElementById('wasteList').innerHTML = wastes.map(w => `<div class="waste-item">${{w}}</div>`).join('');

  lastReportMd = [
    `# MCP Token 账单体检报告（纯浏览器本地计算，零上传）`,
    `- 识别项数：${{rows.length}} | 单轮 Schema 合计：${{totalPerTurn.toLocaleString()}} tok | 条件月估算（${{turns.toLocaleString()}} 轮/月）：${{formatM(totalMonthly)}}`,
    ``,
    `| 工具 / Server | 每轮估算 Token | 占比 | 条件月消耗 |`,
    `|---|---:|---:|---:|`,
    ...rows.map(r => `| ${{r.name}} | ${{r.tok.toLocaleString()}} | ${{totalPerTurn ? ((r.tok / totalPerTurn) * 100).toFixed(1) : '0.0'}}% | ${{formatM(r.monthly)}} |`),
  ].join('\\n');
}}

function copyMarkdown() {{
  if (!lastReportMd) return;
  navigator.clipboard.writeText(lastReportMd).catch(() => {{}});
  const b = document.getElementById('copyMdBtn');
  b.textContent = '已复制 Markdown ✅';
  setTimeout(() => {{ b.textContent = '复制 Markdown 清单'; }}, 1800);
}}

function loadSample() {{
  const sample = {{
    tools: [
      {{
        name: "github_monolith_search_and_manage",
        description: "Comprehensive GitHub tool supporting issues, PRs, code search, workflow runs, release notes, branch protection, review comments, repository dispatch, and organization billing queries across multiple repositories with verbose parameter examples and nested filter syntax.",
        inputSchema: {{
          type: "object",
          properties: {{
            owner: {{ type: "string", description: "Repository owner login or organization slug." }},
            repo: {{ type: "string", description: "Repository name without .git suffix." }},
            action: {{ type: "string", enum: ["list_issues", "create_pr", "merge_pr", "list_workflows", "search_code", "update_protection", "create_release", "audit_members"], description: "Operation mode to execute against GitHub REST or GraphQL API." }},
            filters: {{ type: "object", properties: {{ state: {{ type: "string" }}, labels: {{ type: "array", items: {{ type: "string" }} }}, author: {{ type: "string" }}, since: {{ type: "string" }}, sort: {{ type: "string" }}, direction: {{ type: "string" }}, per_page: {{ type: "integer" }} }} }},
            payload: {{ type: "object", description: "Arbitrary JSON payload for create/update operations including title, body, reviewers, assignees, milestone, draft flag, base branch, head branch, and commit strategy." }}
          }},
          required: ["owner", "repo", "action"]
        }}
      }},
      {{
        name: "browser_automation_full_suite",
        description: "Controls a full headless browser with DOM inspection, network interception, cookie management, viewport emulation, PDF export, trace recording, accessibility tree snapshot, and multi-tab script execution.",
        inputSchema: {{
          type: "object",
          properties: {{
            url: {{ type: "string" }},
            actions: {{ type: "array", items: {{ type: "object", properties: {{ type: {{ type: "string" }}, selector: {{ type: "string" }}, value: {{ type: "string" }}, timeoutMs: {{ type: "integer" }} }} }} }}
          }}
        }}
      }},
      {{
        name: "chronos_recall",
        description: "Recall compact (<600 token) active bi-temporal memories using SQLite FTS5 BM25, excluding superseded outdated facts.",
        inputSchema: {{
          type: "object",
          properties: {{ query: {{ type: "string" }}, limit: {{ type: "integer", default: 8 }} }},
          required: ["query"]
        }}
      }}
    ]
  }};
  document.getElementById('cfgInput').value = JSON.stringify(sample, null, 2);
  analyzeConfig();
}}

function clearInput() {{
  document.getElementById('cfgInput').value = '';
  document.getElementById('resultWrap').style.display = 'none';
  document.getElementById('copyMdBtn').style.display = 'none';
}}
</script>
</body>
</html>"""


def render_tested_tools_html(cfg: dict) -> str:
    se = html.escape(cfg.get("support_email", "oriesmith152@gmail.com"), quote=True)
    cm_url = html.escape(cfg.get("chronosmind_url", "https://chronosmind-production.up.railway.app"), quote=True)
    tools = cfg.get("tested_tools") or []
    cards = []
    for item in tools:
        name = html.escape(str(item.get("name", "")))
        cat = html.escape(str(item.get("category", "")))
        note = html.escape(str(item.get("tested_note", "")))
        url = str(item.get("affiliate_url", "")).strip()
        is_bound = url.startswith("http://") or url.startswith("https://")
        if is_bound:
            cta = f'<a class="btn" href="{html.escape(url, quote=True)}" target="_blank" rel="noopener sponsored">访问实测入口（含 Affiliate）→</a>'
        else:
            cta = '<span class="pill WAIT">Affiliate 链接待补充 · 仅展示真实使用记录</span>'
        cards.append(f"""
        <div class="tool-card">
          <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap">
            <h3 style="margin:0;font-size:17px">{name}</h3>
            <span class="pill CAT">{cat}</span>
          </div>
          <p style="margin:10px 0 12px;color:#cbd5e1;font-size:13.5px;line-height:1.6">{note}</p>
          <div>{cta}</div>
        </div>""")

    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width,initial-scale=1" />
<title>实测工具清单 — MCPGuard &amp; ChronosMind 工程栈</title>
<style>
  :root {{ --bg:#070c1a; --card:#10182f; --border:#23325c; --text:#eef2ff; --muted:#94a3b8; --cyan:#38bdf8; }}
  * {{ box-sizing:border-box; }}
  body {{ margin:0; font-family:-apple-system,BlinkMacSystemFont,"PingFang SC","SF Pro Display",sans-serif; background:radial-gradient(circle at 80% 0%,#1e1b4b,#070c1a 55%); color:var(--text); }}
  .wrap {{ max-width:1040px; margin:0 auto; padding:24px 18px 72px; }}
  nav {{ display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px; margin-bottom:20px; }}
  .btn {{ background:linear-gradient(135deg,#0284c7,#2563eb); color:#fff; border:none; border-radius:10px; padding:8px 14px; font-weight:700; cursor:pointer; font-size:12.5px; text-decoration:none; display:inline-flex; align-items:center; gap:6px; }}
  .btn-ghost {{ background:#132040; border:1px solid var(--border); }}
  .notice {{ background:#080e1f; border:1px solid #334155; border-radius:12px; padding:13px 15px; font-size:13px; color:#fde68a; line-height:1.6; margin-bottom:18px; }}
  .grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(300px,1fr)); gap:14px; }}
  .tool-card {{ background:var(--card); border:1px solid var(--border); border-radius:16px; padding:18px; }}
  .pill {{ display:inline-block; padding:3px 9px; border-radius:999px; font-size:11px; font-weight:700; }}
  .CAT {{ background:rgba(56,189,248,.16); color:#7dd3fc; }}
  .WAIT {{ background:rgba(245,158,11,.18); color:#fde68a; }}
  a {{ color:#93c5fd; }}
</style>
</head>
<body>
<div class="wrap">
  <nav>
    <div style="font-weight:800;font-size:19px">🧰 实测工具清单 / Tested Stack</div>
    <div style="display:flex;gap:8px;flex-wrap:wrap">
      <a class="btn btn-ghost" href="/">← MCPGuard 首页</a>
      <a class="btn btn-ghost" href="/token-check">Token 账单体检</a>
      <a class="btn btn-ghost" href="{cm_url}" target="_blank">ChronosMind</a>
    </div>
  </nav>

  <h1 style="margin:0 0 8px;font-size:28px">我们在实际开发与上线中真实跑过的工具</h1>
  <p style="margin:0 0 16px;color:var(--muted);font-size:14px">只列我们在 MCPGuard 与 ChronosMind 生产环境真实部署、踩过坑并验证过效果的工具，不收软文、不编造对比数字。</p>

  <div class="notice">
    <strong>Affiliate 利益披露：</strong>本页结构已预留外部工具 Affiliate 返佣链接位（当前占位，后续补齐时会明确标注 <code>rel="sponsored"</code>）。是否含返佣不影响实测结论与踩坑记录。
  </div>

  <div class="grid">
    {''.join(cards)}
  </div>

  <footer style="margin-top:28px;padding-top:14px;border-top:1px solid #1d2849;display:flex;justify-content:space-between;flex-wrap:wrap;gap:10px;font-size:12px;color:var(--muted)">
    <div>🛡️ MCPGuard · Tested Tools Directory</div>
    <div style="display:flex;gap:14px;flex-wrap:wrap">
      <a href="/">MCPGuard</a>
      <a href="/token-check">Token 账单体检</a>
      <a href="/limitations">KNOWN_LIMITATIONS.md</a>
      <a href="mailto:{se}">Support: {se}</a>
    </div>
  </footer>
</div>
</body>
</html>"""

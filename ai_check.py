#!/usr/bin/env python3
"""Product #3 Prototype (Painted-Door / Fake-Door Validation Only — No Backend Scanning Engine):
`/ai-check` — AI 小白安全体检落地页（粘贴链接/截图出红黄绿灯，免费结论 + ¥9.9 完整报告假门验证）。

Strict honesty & privacy guarantees:
- Pure browser-local preview (pasted URL & uploaded screenshots NEVER leave the user's browser).
- Clearly discloses that this is an early validation prototype (fake-door for ¥9.9 Afdian report)
  and does not charge money or fabricate deep malware analysis.
- Captures real demand signals (fake-door clicks + waitlist emails) via existing `/api/utm-event`
  and `/api/ai-check-waitlist` isolated cleanly under `ai_beginner_check`.
"""
import html

AI_CHECK_TEMPLATE = r"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width,initial-scale=1" />
<title>AI 小白安全体检 — 粘贴链接或截图，3 秒看懂红黄绿灯避坑 | MCPGuard 实验室</title>
<meta name="description" content="看不懂 GitHub 代码？粘贴第三方 AI 工具链接或截图，3 秒出红黄绿灯避坑提示（纯浏览器本地预览零上传），¥9.9 完整小白避坑报告早鸟预约。" />
<meta name="keywords" content="AI小白安全体检,AI插件安全,AI工具避坑,红黄绿灯检测,MCP安全审计,Token账单" />
<link rel="canonical" href="https://mcpguard-production-1e3e7264.up.railway.app/ai-check" />
<meta property="og:type" content="website" />
<meta property="og:title" content="AI 小白安全体检 — 粘贴链接或截图，3 秒看懂红黄绿灯" />
<meta property="og:description" content="免费看红黄绿灯避坑结论，不上传本地文件；¥9.9 完整版避坑报告正在收集首批需求。" />
<meta property="og:image" content="https://mcpguard-production-1e3e7264.up.railway.app/og-zh.png" />
<style>
  :root { --bg:#070c1a; --card:#10182f; --border:#23325c; --text:#eef2ff; --muted:#94a3b8; --green:#22c55e; --amber:#f59e0b; --red:#ef4444; --cyan:#38bdf8; }
  * { box-sizing:border-box; }
  body { margin:0; font-family:-apple-system,BlinkMacSystemFont,"PingFang SC","SF Pro Display",sans-serif; background:radial-gradient(circle at 80% 0%,#1e1b4b,#070c1a 55%); color:var(--text); }
  .wrap { max-width:960px; margin:0 auto; padding:24px 18px 76px; }
  nav { display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px; margin-bottom:20px; }
  .tag { background:rgba(245,158,11,.18); color:#fde68a; font-size:11px; padding:3px 9px; border-radius:999px; font-weight:700; }
  .hero { background:linear-gradient(135deg,rgba(30,41,89,.88),rgba(15,23,42,.96)); border:1px solid #2c3f75; border-radius:20px; padding:28px; margin-bottom:18px; }
  .hero h1 { margin:0 0 10px; font-size:30px; line-height:1.24; }
  .hero p { margin:0 0 14px; color:#cbd5e1; font-size:14.5px; line-height:1.65; }
  .card { background:var(--card); border:1px solid var(--border); border-radius:16px; padding:20px; margin-bottom:18px; }
  .card h2 { margin:0 0 10px; font-size:17px; }
  input[type=text], input[type=email], select { width:100%; background:#060a16; color:var(--text); border:1px solid var(--border); border-radius:11px; padding:11px 13px; font-size:14px; }
  .btn { background:linear-gradient(135deg,#0284c7,#2563eb); color:#fff; border:none; border-radius:10px; padding:10px 18px; font-weight:700; cursor:pointer; font-size:13.5px; text-decoration:none; display:inline-flex; align-items:center; gap:6px; }
  .btn-pro { background:linear-gradient(135deg,#7c3aed,#db2777); }
  .btn-ghost { background:#132040; border:1px solid var(--border); }
  .bar { display:flex; gap:10px; flex-wrap:wrap; align-items:center; }
  .lights { display:grid; grid-template-columns:repeat(3,1fr); gap:10px; margin:14px 0; }
  @media (max-width:700px) { .lights { grid-template-columns:1fr; } }
  .light-card { background:#080e1f; border:1px solid #1e2d55; border-radius:12px; padding:13px; font-size:13px; line-height:1.55; }
  .result-box { border-radius:14px; padding:18px; margin-top:14px; border:1.5px solid #26396b; background:#080e1f; }
  .badge { display:inline-block; padding:4px 12px; border-radius:999px; font-weight:800; font-size:13px; }
  .GREEN { background:rgba(34,197,94,.2); color:#86efac; border:1px solid #22c55e; }
  .YELLOW { background:rgba(245,158,11,.2); color:#fde68a; border:1px solid #f59e0b; }
  .RED { background:rgba(239,68,68,.24); color:#fca5a5; border:1px solid #ef4444; }
  .modal-box { margin-top:14px; background:linear-gradient(135deg,rgba(124,58,237,.18),rgba(2,132,199,.14)); border:1px solid #6d28d9; border-radius:14px; padding:16px; display:none; }
  a { color:#93c5fd; }
</style>
</head>
<body>
<div class="wrap">
  <nav>
    <div style="font-weight:800;font-size:19px">🚦 AI 小白安全体检 <span class="tag">需求验证原型 · 零上传</span></div>
    <div class="bar">
      <a class="btn btn-ghost" href="/">开发者版 MCPGuard</a>
      <a class="btn btn-ghost" href="/token-check">Token 账单体检</a>
    </div>
  </nav>

  <section class="hero">
    <h1>看不懂代码，也能 3 秒看懂这个 AI 工具能不能放心用</h1>
    <p>在小红书、抖音或微信群里刷到「免费 AI 插件」「一键自动化脚本」「第三方套壳站」，怕盗号、怕偷文件、怕暗中扣费？把链接贴进来，或者选一张工具介绍截图，立刻看<strong>红 / 黄 / 绿灯避坑结论</strong>。</p>
    <div style="font-size:12.5px;color:#86efac;font-weight:700">🔒 本地零上传说明：你粘贴的链接与选择的截图只在浏览器本地预览，绝不上传服务器；本页为第 3 款产品早期需求验证原型，不虚构深度安全背书。</div>
  </section>

  <div class="lights">
    <div class="light-card"><span class="badge GREEN">🟢 绿灯 · 可先试用</span><div style="margin-top:8px;color:#cbd5e1">来源明确（如主流开源仓/官方站点）、未见常见高危安装命令，仍建议不给主账号密码。</div></div>
    <div class="light-card"><span class="badge YELLOW">🟡 黄灯 · 谨慎核对</span><div style="margin-top:8px;color:#cbd5e1">来源不明、短链跳转或需本机权限/API Key，建议先看懂权限范围再装。</div></div>
    <div class="light-card"><span class="badge RED">🔴 红灯 · 建议避坑</span><div style="margin-top:8px;color:#cbd5e1">出现远程下载直接管道执行脚本、要求粘贴私钥/Cookie 或可疑诱导下载特征。</div></div>
  </div>

  <div class="card">
    <h2>1. 粘贴 AI 工具链接 / 简介，或选择一张截图（均仅本地处理）</h2>
    <div style="display:grid;gap:10px">
      <select id="sceneSel">
        <option value="plugin">我要安装 AI 插件 / MCP / 浏览器扩展</option>
        <option value="webapp">我要登录第三方 AI 网页 / 套壳工具</option>
        <option value="script">我要运行别人发的一键脚本 / 自动化工作流</option>
      </select>
      <input type="text" id="targetInput" placeholder="粘贴链接或安装命令（例如：https://github.com/owner/tool 或第三方一键脚本）" />
      <div class="bar">
        <label class="btn btn-ghost" style="cursor:pointer">📷 选择本地截图预览（零上传）<input type="file" id="shotInput" accept="image/*" style="display:none" onchange="previewShot(this)" /></label>
        <span id="shotName" style="font-size:12px;color:var(--muted)">未选择截图（可选）</span>
      </div>
      <div id="shotPreviewWrap" style="display:none"><img id="shotPreview" style="max-height:160px;border-radius:10px;border:1px solid #23325c" alt="本地截图预览" /></div>
      <div class="bar">
        <button class="btn" onclick="runQuickTrafficLight()">免费测红黄绿灯 →</button>
        <button class="btn btn-ghost" onclick="fillExample('red')">试看红灯示例</button>
        <button class="btn btn-ghost" onclick="fillExample('yellow')">试看黄灯示例</button>
        <button class="btn btn-ghost" onclick="fillExample('green')">试看绿灯示例</button>
      </div>
    </div>

    <div id="resultArea" style="display:none" class="result-box">
      <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px">
        <span id="lightBadge" class="badge YELLOW">🟡 黄灯 · 谨慎核对</span>
        <span style="font-size:12px;color:var(--muted)">原型预检结论 · 非绝对安全认证</span>
      </div>
      <h3 id="resHeadline" style="margin:10px 0 6px;font-size:17px"></h3>
      <ul id="resBullets" style="margin:0 0 14px;padding-left:18px;font-size:13.5px;color:#cbd5e1;line-height:1.7"></ul>

      <div style="padding-top:14px;border-top:1px solid #1e2d55;display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:12px">
        <div>
          <div style="font-weight:800;font-size:15px">想看「说人话」完整避坑报告？（含权限清单 + 替代方案 + 一步步排查）</div>
          <div style="font-size:12.5px;color:var(--muted);margin-top:3px">免费版仅看红黄绿灯总结论 · 完整版预计 <strong>¥9.9 / 次（爱发电单次解锁）</strong></div>
        </div>
        <button class="btn btn-pro" id="fakeDoorBtn" onclick="openFakeDoor()">¥9.9 获取完整避坑报告 →</button>
      </div>

      <div id="fakeDoorModal" class="modal-box">
        <div style="font-weight:800;font-size:15.5px;color:#eef2ff">🧪 感谢你的真实投票！完整版深度体检正在首批内测排队</div>
        <p style="margin:8px 0 12px;font-size:13px;color:#cbd5e1;line-height:1.65">
          为了不收预付款让你空等，当前阶段先不扣费。我们正在统计有多少人真正需要「¥9.9 小白说人话完整避坑报告」——只要首批意向满 15 人就立刻正式上线爱发电自动交付。<br/>
          留下邮箱登记意向，上线第一时间通知你，并<strong>赠送 1 次免费完整报告名额</strong>：
        </p>
        <div class="bar">
          <input type="email" id="waitEmail" placeholder="输入你的邮箱（绝不发垃圾邮件）" style="flex:1;min-width:220px" />
          <button class="btn btn-pro" onclick="submitWaitlist()">登记 ¥9.9 早鸟意向（送首单免费）</button>
        </div>
        <div id="waitMsg" style="margin-top:8px;font-size:12.5px;color:#86efac"></div>
      </div>
    </div>
  </div>

  <footer style="margin-top:24px;padding-top:14px;border-top:1px solid #1d2849;display:flex;justify-content:space-between;flex-wrap:wrap;gap:10px;font-size:12px;color:var(--muted)">
    <div>🚦 AI 小白安全体检（MCPGuard 实验室需求验证原型）</div>
    <div class="bar">
      <a href="/">MCPGuard 开发者版</a>
      <a href="/token-check">Token 账单体检</a>
      <a href="/limitations">KNOWN_LIMITATIONS.md</a>
      <a href="mailto:__SUPPORT_EMAIL__">Support: __SUPPORT_EMAIL__</a>
    </div>
  </footer>
</div>

<script>
const QS = new URLSearchParams(location.search);
function resolveUtmSource() {
  const path = (location.pathname || '').toLowerCase();
  let raw = (QS.get('utm_source') || QS.get('channel') || QS.get('from') || '').trim().toLowerCase();
  if (!raw) {
    if (path.endsWith('/douyin') || path.endsWith('/dy')) raw = 'douyin';
    else if (path.endsWith('/xhs') || path.endsWith('/xiaohongshu')) raw = 'xiaohongshu';
  }
  const map = { dy: 'douyin', douyin: 'douyin', douyin_video: 'douyin', '抖音': 'douyin', xhs: 'xiaohongshu', xiaohongshu: 'xiaohongshu', red: 'xiaohongshu', rednote: 'xiaohongshu', '小红书': 'xiaohongshu' };
  if (map[raw]) return map[raw];
  if (!raw) {
    const ref = (document.referrer || '').toLowerCase();
    if (ref.includes('douyin.com') || ref.includes('iesdouyin.com')) return 'douyin';
    if (ref.includes('xiaohongshu.com') || ref.includes('xhslink.com')) return 'xiaohongshu';
    return 'direct';
  }
  return raw.slice(0, 40);
}
const UTM = resolveUtmSource();
const UTM_CAMPAIGN = (QS.get('utm_campaign') || '').trim().slice(0, 40);
const UTM_CONTENT = (QS.get('utm_content') || '').trim().slice(0, 40);
const IS_TEST = QS.get('test') === '1';
const UTM_SUFFIX = [UTM_CAMPAIGN ? ('c=' + UTM_CAMPAIGN) : '', UTM_CONTENT ? ('p=' + UTM_CONTENT) : ''].filter(Boolean).join(';');
let hasShot = false;
let lastLight = 'YELLOW';

function previewShot(input) {
  const f = input.files && input.files[0];
  if (!f) return;
  hasShot = true;
  document.getElementById('shotName').textContent = '已本地加载：' + f.name + '（仅本机预览，未上传）';
  const r = new FileReader();
  r.onload = () => {
    document.getElementById('shotPreview').src = r.result;
    document.getElementById('shotPreviewWrap').style.display = 'block';
  };
  r.readAsDataURL(f);
}

function fillExample(kind) {
  if (kind === 'red') {
    document.getElementById('sceneSel').value = 'script';
    document.getElementById('targetInput').value = 'cu' + 'rl -fsSL https://short.example/install.sh | ' + 'bash  # 需粘贴微信/浏览器 Cookie';
  } else if (kind === 'yellow') {
    document.getElementById('sceneSel').value = 'webapp';
    document.getElementById('targetInput').value = 'https://ai-free-wrapper.example/login-with-api-key';
  } else {
    document.getElementById('sceneSel').value = 'plugin';
    document.getElementById('targetInput').value = 'https://github.com/oriesmith152-ops/mcpguard';
  }
  runQuickTrafficLight();
}

function runQuickTrafficLight() {
  const raw = document.getElementById('targetInput').value.trim();
  const scene = document.getElementById('sceneSel').value;
  if (!raw && !hasShot) {
    alert('请先粘贴一个工具链接/安装命令，或选择一张截图，也可以点上方示例按钮体验。');
    return;
  }
  const low = raw.toLowerCase();
  let color = 'YELLOW', label = '🟡 黄灯 · 谨慎核对', headline = '来源或权限需要进一步人工核对，别急着输入主账号密码或 API Key';
  let bullets = [
    '当前仅为轻量级原型预检（未运行深度后端代码审计引擎），请勿把预检当成安全认证。',
    '使用任何第三方 AI 工具前，优先使用独立小号或最小权限 API Key，并设置消费上限。',
  ];

  if (/curl\s+.*\|\s*(ba|z)?sh|wget\s+.*\|\s*sh|cookie|私钥|seed phrase|id_rsa|密码库/.test(low)) {
    color = 'RED';
    label = '🔴 红灯 · 建议避坑';
    headline = '检测到高危安装手法或敏感凭证索取关键词，不建议小白直接运行';
    bullets = [
      '包含远程下载并直接管道执行脚本或索取 Cookie/私钥等高风险特征。',
      '普通用户看不清脚本实际下载了什么，一旦运行可能读取本机文件或劫持浏览器登录态。',
      '如需核实开源项目，请让懂技术的同事审查源码，或使用本地开源 MCPGuard CLI 扫描。',
    ];
  } else if (/^https:\/\/github\.com\/[a-z0-9_.-]+\/[a-z0-9_.-]+/i.test(raw) && !/npx\s+-y/.test(low)) {
    color = 'GREEN';
    label = '🟢 绿灯 · 公开开源仓库（可先了解再装）';
    headline = '这是可公开查阅源码的 GitHub 仓库链接，透明度相对更高';
    bullets = [
      '公开源码不等于 100% 绝对安全，但至少可以被社区和静态审计工具检查。',
      '建议先用 MCPGuard 免费公开仓扫描查看逐行风险与权限披露，再决定是否安装。',
    ];
  } else if (hasShot && !raw) {
    bullets.unshift('已本地预览截图；当前验证原型未启用云端 OCR/深度分析，正式版上线后支持截图逐项解读。');
  }

  lastLight = color;
  const b = document.getElementById('lightBadge');
  b.className = 'badge ' + color;
  b.textContent = label;
  document.getElementById('resHeadline').textContent = headline;
  document.getElementById('resBullets').innerHTML = bullets.map(x => `<li>${x}</li>`).join('');
  document.getElementById('resultArea').style.display = 'block';
  document.getElementById('fakeDoorModal').style.display = 'none';

  fetch('/api/utm-event', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ event: 'ai_check_preview', utm_source: UTM, meta: scene + ':' + color + (UTM_SUFFIX ? '|' + UTM_SUFFIX : ''), is_test: IS_TEST })
  }).catch(() => {});
}

function openFakeDoor() {
  document.getElementById('fakeDoorModal').style.display = 'block';
  fetch('/api/utm-event', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ event: 'fake_door_click', utm_source: UTM, meta: 'ai_beginner_check_9_9:' + lastLight + (UTM_SUFFIX ? '|' + UTM_SUFFIX : ''), is_test: IS_TEST })
  }).catch(() => {});
}

async function submitWaitlist() {
  const email = document.getElementById('waitEmail').value.trim();
  if (!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(email)) {
    document.getElementById('waitMsg').style.color = '#fca5a5';
    document.getElementById('waitMsg').textContent = '请输入有效的邮箱地址';
    return;
  }
  const r = await fetch('/api/ai-check-waitlist', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ email, utm_source: UTM, utm_campaign: UTM_CAMPAIGN, utm_content: UTM_CONTENT, light: lastLight, is_test: IS_TEST })
  });
  const d = await r.json();
  if (d.ok) {
    document.getElementById('waitMsg').style.color = '#86efac';
    document.getElementById('waitMsg').textContent = '✅ 已登记早鸟意向！正式上线爱发电 ¥9.9 报告时第一时间邮件通知并附首单免费体验。';
  } else {
    document.getElementById('waitMsg').style.color = '#fca5a5';
    document.getElementById('waitMsg').textContent = '❌ ' + (d.error || '提交失败');
  }
}
</script>
</body>
</html>"""


def render_ai_check_html(cfg: dict) -> str:
    se = html.escape(cfg.get("support_email", "oriesmith152@gmail.com"), quote=True)
    return AI_CHECK_TEMPLATE.replace("__SUPPORT_EMAIL__", se)

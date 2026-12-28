#!/usr/bin/env python3
"""MCPGuard Shareable Audit Card Generator (Zero-Dependency Pure-Python SVG).

Generates two social-ready vector share cards for any public report token:
- `xhs`: 3:4 portrait (1080x1440) optimized for Xiaohongshu / mobile sharing.
- `x`:   16:9 landscape (1600x900) optimized for X / Twitter / GitHub sharing.

Strict invariants:
1. Data consistency: derives score, grade, Security/Capability/Cost counts, Token Tax,
   and scan date directly from the stored report payload.
2. Zero PII: never accepts user emails or account fields, and scrubs any email addresses,
   local user home paths, or secret tokens from rendered text.
3. Honest scope: always displays a dated static-scan snapshot disclaimer ("带日期扫描快照，非认证安全"
   / "Dated scan snapshot — not a safety certification").
"""
import html
import math
import re

_EMAIL_RE = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")
_SECRET_RE = re.compile(
    r"(MCPG-(?:PRO|TEAM)-[A-Za-z0-9_.\-]+|xkeysib-[A-Za-z0-9\-]+|xsmtpsib-[A-Za-z0-9\-]+|whsec_[A-Za-z0-9+/=]+|ghp_[A-Za-z0-9]{20,}|sk-[A-Za-z0-9]{20,})"
)
_HOME_PATH_RE = re.compile(r"(?:/Users/[^/\s\"'<>]+|/home/[^/\s\"'<>]+|[A-Za-z]:\\\\Users\\\\[^\\\s\"'<>]+)")


def scrub_pii(text: str) -> str:
    """Strip emails, secret tokens, and local user home paths from card strings."""
    s = str(text or "")
    s = _EMAIL_RE.sub("[redacted]", s)
    s = _SECRET_RE.sub("[redacted]", s)
    s = _HOME_PATH_RE.sub("~", s)
    return s


def _esc(text: str, max_len: int = 120) -> str:
    cleaned = scrub_pii(text).replace("\r", " ").replace("\n", " ").strip()
    if len(cleaned) > max_len:
        cleaned = cleaned[: max_len - 1].rstrip() + "…"
    return html.escape(cleaned, quote=True)


def _grade_palette(grade: str) -> dict:
    g = (grade or "PASS").upper()
    if g == "FAIL":
        return {"accent": "#ef4444", "bg": "#3b111a", "text": "#fca5a5", "label_zh": "高风险 FAIL"}
    if g == "WARN":
        return {"accent": "#f59e0b", "bg": "#38250a", "text": "#fcd34d", "label_zh": "需复核 WARN"}
    return {"accent": "#22c55e", "bg": "#0b2e1c", "text": "#86efac", "label_zh": "通过 PASS"}


def extract_card_metrics(rec: dict) -> dict:
    """Extract normalized, PII-free metrics guaranteed to match the report page."""
    rep = rec.get("report") or {}
    findings = list(rep.get("findings") or [])

    sec_list = [f for f in findings if (f.get("layer") or "").upper() == "SECURITY"]
    cap_list = [f for f in findings if (f.get("layer") or "").upper() == "CAPABILITY"]
    cost_list = [f for f in findings if (f.get("layer") or "").upper() == "COST"]

    # Fallback if a report payload stored split lists instead of combined `findings`
    if not findings:
        sec_list = list(rep.get("security_findings") or [])
        cap_list = list(rep.get("capability_notes") or [])
        cost_list = list(rep.get("cost_notes") or [])
        findings = sec_list + cost_list + cap_list

    crit_cnt = sum(1 for f in sec_list if (f.get("severity") or "").upper() == "CRITICAL")
    high_cnt = sum(1 for f in sec_list if (f.get("severity") or "").upper() == "HIGH")

    try:
        safety_score = max(0, min(100, int(rep.get("safety_score", 100))))
    except Exception:
        safety_score = 0

    grade = str(rep.get("grade") or ("PASS" if safety_score >= 80 else ("WARN" if safety_score >= 55 else "FAIL"))).upper()
    scan_date = str(rec.get("created_at") or "")[:10] or "unknown-date"

    schema_detected = bool(rep.get("schema_detected", False))
    raw_tax = rep.get("schema_token_tax", rep.get("token_tax", 0))
    try:
        token_tax = int(raw_tax or 0)
    except Exception:
        token_tax = 0
    token_tax_label = str(
        rep.get("token_tax_label")
        or (f"{token_tax:,} tok/turn" if schema_detected else "N/A (no MCP schema)")
    )
    try:
        doc_token_size = int(rep.get("doc_token_size") or 0)
    except Exception:
        doc_token_size = 0

    scanned_files = list(rep.get("scanned_files") or [])
    highlights = []
    for f in (sec_list + cost_list + cap_list)[:3]:
        layer = (f.get("layer") or "INFO").upper()
        sev = (f.get("severity") or "INFO").upper()
        line_no = f.get("line", 0)
        rule = scrub_pii(f.get("rule") or "rule")
        msg = scrub_pii(f.get("message") or "")
        highlights.append({
            "layer": layer,
            "severity": sev,
            "line": line_no,
            "rule": rule,
            "message": msg,
        })

    return {
        "repo": scrub_pii(rec.get("repo") or rep.get("repo") or "public-repo"),
        "scan_date": scan_date,
        "grade": grade,
        "safety_score": safety_score,
        "security_count": len(sec_list),
        "critical_count": crit_cnt,
        "high_count": high_cnt,
        "capability_count": len(cap_list),
        "cost_count": len(cost_list),
        "schema_detected": schema_detected,
        "token_tax": token_tax,
        "token_tax_label": scrub_pii(token_tax_label),
        "doc_token_size": doc_token_size,
        "files_count": len(scanned_files),
        "stars": int(rep.get("stars") or 0),
        "highlights": highlights,
    }


def share_card_filename(repo: str, variant: str, scan_date: str, ext: str = "svg") -> str:
    safe_repo = re.sub(r"[^A-Za-z0-9._-]+", "-", scrub_pii(repo)).strip("-") or "report"
    ratio = "3x4" if variant == "xhs" else "16x9"
    safe_date = re.sub(r"[^0-9-]", "", scan_date or "") or "snapshot"
    return f"mcpguard-{safe_repo}-{ratio}-{safe_date}.{ext}"


def _ring_dash(score: int, radius: float) -> tuple[float, float]:
    circ = 2.0 * math.pi * radius
    filled = circ * (max(0, min(100, score)) / 100.0)
    return round(filled, 2), round(circ, 2)


def _layer_pill_color(layer: str) -> tuple[str, str]:
    if layer == "SECURITY":
        return "#3b111a", "#fca5a5"
    if layer == "COST":
        return "#38250a", "#fde68a"
    return "#0c2d48", "#7dd3fc"


def render_xhs_card_svg(rec: dict) -> str:
    """Render 3:4 portrait share card (1080x1440) for Xiaohongshu / mobile."""
    m = extract_card_metrics(rec)
    pal = _grade_palette(m["grade"])
    dash_fill, dash_circ = _ring_dash(m["safety_score"], 86)

    repo_esc = _esc(m["repo"], 42)
    date_esc = _esc(m["scan_date"], 20)
    tax_esc = _esc(m["token_tax_label"], 36)
    sec_detail = (
        f"Critical {m['critical_count']} · High {m['high_count']}"
        if m["security_count"] > 0
        else "未命中高危攻击规则（Clean）"
    )
    cap_detail = (
        f"已披露 {m['capability_count']} 项正常权限（仅透明披露，不单独触发 FAIL）"
        if m["capability_count"] > 0
        else "未检出高权限能力调用"
    )
    cost_detail = (
        f"Schema 上下文税：{m['token_tax_label']}"
        + (f" · 文档 {m['doc_token_size']:,} tok（单列）" if m["doc_token_size"] else "")
    )
    meta_sub = f"已审计 {m['files_count']} 个公开文件" + (f" · ★ {m['stars']:,}" if m["stars"] else "")

    hl_rows = []
    if m["highlights"]:
        for idx, h in enumerate(m["highlights"][:3]):
            y = 1042 + idx * 62
            pbg, pfg = _layer_pill_color(h["layer"])
            line_lbl = f"L{h['line']} " if h["line"] else ""
            txt = _esc(f"{line_lbl}{h['rule']} — {h['message']}", 56)
            hl_rows.append(
                f'  <rect x="84" y="{y}" width="912" height="50" rx="12" fill="#0b1328" stroke="#1e2d55" stroke-width="1"/>\n'
                f'  <rect x="98" y="{y + 11}" width="118" height="28" rx="14" fill="{pbg}"/>\n'
                f'  <text x="157" y="{y + 30}" text-anchor="middle" font-size="14" font-weight="700" fill="{pfg}">{_esc(h["layer"], 12)}</text>\n'
                f'  <text x="232" y="{y + 31}" font-size="18" fill="#e2e8f0">{txt}</text>'
            )
    else:
        hl_rows.append(
            '  <rect x="84" y="1042" width="912" height="64" rx="12" fill="#0b2419" stroke="#166534" stroke-width="1"/>\n'
            '  <text x="112" y="1081" font-size="20" font-weight="700" fill="#86efac">✓ 本次扫描未在公开文件中发现 Security 风险条目</text>'
        )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="1440" viewBox="0 0 1080 1440" role="img" aria-label="MCPGuard 3:4 Audit Snapshot for {repo_esc}">
  <defs>
    <linearGradient id="bg34" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#070c1a"/>
      <stop offset="55%" stop-color="#0f172a"/>
      <stop offset="100%" stop-color="#171636"/>
    </linearGradient>
    <linearGradient id="bar34" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#38bdf8"/>
      <stop offset="50%" stop-color="#8b5cf6"/>
      <stop offset="100%" stop-color="{pal['accent']}"/>
    </linearGradient>
  </defs>
  <rect width="1080" height="1440" fill="url(#bg34)"/>
  <rect width="1080" height="10" fill="url(#bar34)"/>

  <!-- Header -->
  <g font-family="-apple-system,BlinkMacSystemFont,'PingFang SC','Noto Sans CJK SC','Segoe UI',sans-serif">
    <rect x="56" y="48" width="248" height="50" rx="25" fill="#101a35" stroke="#2c3f75" stroke-width="1.5"/>
    <text x="180" y="81" text-anchor="middle" font-size="24" font-weight="800" fill="#eef2ff">🛡️ MCPGuard</text>
    <text x="328" y="80" font-size="20" font-weight="600" fill="#94a3b8">MCP &amp; AI Skill 三层体检快照</text>
    <rect x="816" y="52" width="208" height="42" rx="21" fill="#0b1328" stroke="#23325c" stroke-width="1.2"/>
    <text x="920" y="79" text-anchor="middle" font-size="18" font-weight="700" fill="#7dd3fc">{date_esc}</text>

    <!-- Repo Hero + Score Ring -->
    <rect x="56" y="128" width="968" height="330" rx="26" fill="#10182f" stroke="#26396b" stroke-width="1.5"/>
    <text x="92" y="182" font-size="18" font-weight="700" fill="#38bdf8">PUBLIC GITHUB REPOSITORY</text>
    <text x="92" y="232" font-size="38" font-weight="800" fill="#f8fafc">{repo_esc}</text>
    <text x="92" y="272" font-size="20" fill="#94a3b8">{_esc(meta_sub, 60)}</text>

    <!-- Grade Badge -->
    <rect x="92" y="308" width="224" height="52" rx="26" fill="{pal['bg']}" stroke="{pal['accent']}" stroke-width="2"/>
    <text x="204" y="342" text-anchor="middle" font-size="23" font-weight="800" fill="{pal['text']}">{_esc(pal['label_zh'], 20)}</text>

    <!-- Token Tax Quick Pill -->
    <rect x="92" y="378" width="560" height="48" rx="14" fill="#080e1f" stroke="#334155" stroke-width="1"/>
    <text x="114" y="409" font-size="19" font-weight="700" fill="#fde68a">Schema Token Tax: {tax_esc}</text>

    <!-- Circular Gauge -->
    <g transform="translate(866, 294)">
      <circle r="86" fill="#080e1f" stroke="#1e293b" stroke-width="16"/>
      <circle r="86" fill="none" stroke="{pal['accent']}" stroke-width="16" stroke-linecap="round"
              stroke-dasharray="{dash_fill} {dash_circ}" transform="rotate(-90)"/>
      <text x="0" y="10" text-anchor="middle" font-size="52" font-weight="900" fill="#f8fafc">{m['safety_score']}</text>
      <text x="0" y="42" text-anchor="middle" font-size="18" font-weight="700" fill="#94a3b8">/ 100 SAFETY</text>
    </g>

    <!-- 3-Layer Cards -->
    <text x="56" y="508" font-size="22" font-weight="800" fill="#e2e8f0">三层透明审计拆解 · 3-Layer Audit Breakdown</text>

    <!-- Layer 1: Security -->
    <rect x="56" y="530" width="968" height="128" rx="20" fill="#10182f" stroke="#3f1d2e" stroke-width="1.5"/>
    <rect x="84" y="556" width="150" height="36" rx="18" fill="#3b111a"/>
    <text x="159" y="580" text-anchor="middle" font-size="17" font-weight="800" fill="#fca5a5">🔴 SECURITY</text>
    <text x="254" y="581" font-size="24" font-weight="800" fill="#f8fafc">安全风险：{m['security_count']} 项</text>
    <text x="84" y="628" font-size="19" fill="#cbd5e1">{_esc(sec_detail, 64)} · 直接影响安全分</text>

    <!-- Layer 2: Capability -->
    <rect x="56" y="676" width="968" height="128" rx="20" fill="#10182f" stroke="#1d3a5f" stroke-width="1.5"/>
    <rect x="84" y="702" width="174" height="36" rx="18" fill="#0c2d48"/>
    <text x="171" y="726" text-anchor="middle" font-size="17" font-weight="800" fill="#7dd3fc">🔵 CAPABILITY</text>
    <text x="278" y="727" font-size="24" font-weight="800" fill="#f8fafc">权限披露：{m['capability_count']} 项</text>
    <text x="84" y="774" font-size="19" fill="#cbd5e1">{_esc(cap_detail, 64)}</text>

    <!-- Layer 3: Cost -->
    <rect x="56" y="822" width="968" height="128" rx="20" fill="#10182f" stroke="#4c3312" stroke-width="1.5"/>
    <rect x="84" y="848" width="150" height="36" rx="18" fill="#38250a"/>
    <text x="159" y="872" text-anchor="middle" font-size="17" font-weight="800" fill="#fde68a">🟡 COST TAX</text>
    <text x="254" y="873" font-size="24" font-weight="800" fill="#f8fafc">上下文税告警：{m['cost_count']} 项</text>
    <text x="84" y="920" font-size="19" fill="#cbd5e1">{_esc(cost_detail, 64)}</text>

    <!-- Evidence Box -->
    <rect x="56" y="974" width="968" height="278" rx="22" fill="#0d152b" stroke="#23325c" stroke-width="1.5"/>
    <text x="84" y="1018" font-size="21" font-weight="800" fill="#e2e8f0">关键命中证据 · Top Findings</text>
{chr(10).join(hl_rows)}

    <!-- Footer Disclaimer -->
    <rect x="56" y="1276" width="968" height="122" rx="18" fill="#080e1f" stroke="#26396b" stroke-width="1.2"/>
    <text x="84" y="1316" font-size="19" font-weight="700" fill="#fbbf24">⚠ 带日期扫描快照（{date_esc}），非“认证安全”担保 · 仅作静态审查证据</text>
    <text x="84" y="1348" font-size="16" fill="#94a3b8">Dated static scan snapshot — not a safety certification. Boundaries: KNOWN_LIMITATIONS.md</text>
    <text x="84" y="1378" font-size="16" font-weight="700" fill="#38bdf8">MCPGuard Open-Source CLI · github.com/oriesmith152-ops/mcpguard · 100% Local Zero-Upload</text>
  </g>
</svg>'''


def render_x_card_svg(rec: dict) -> str:
    """Render 16:9 landscape share card (1600x900) for X / Twitter."""
    m = extract_card_metrics(rec)
    pal = _grade_palette(m["grade"])
    dash_fill, dash_circ = _ring_dash(m["safety_score"], 96)

    repo_esc = _esc(m["repo"], 34)
    date_esc = _esc(m["scan_date"], 20)
    tax_esc = _esc(m["token_tax_label"], 36)
    sec_sub = (
        f"{m['security_count']} finding(s) · Critical {m['critical_count']} / High {m['high_count']}"
        if m["security_count"] > 0
        else "0 findings — No high-risk attack rules triggered"
    )
    cap_sub = (
        f"{m['capability_count']} legitimate permission(s) disclosed (never a FAIL by itself)"
        if m["capability_count"] > 0
        else "0 elevated capabilities detected in scanned files"
    )
    cost_sub = (
        f"Schema Token Tax: {m['token_tax_label']} · Cost alerts: {m['cost_count']}"
        + (f" · Docs: {m['doc_token_size']:,} tok" if m["doc_token_size"] else "")
    )
    meta_sub = f"{m['files_count']} public files audited" + (f" · ★ {m['stars']:,}" if m["stars"] else "")

    hl_rows = []
    if m["highlights"]:
        for idx, h in enumerate(m["highlights"][:3]):
            y = 576 + idx * 54
            pbg, pfg = _layer_pill_color(h["layer"])
            line_lbl = f"L{h['line']} " if h["line"] else ""
            txt = _esc(f"{line_lbl}{h['rule']} — {h['message']}", 62)
            hl_rows.append(
                f'  <rect x="646" y="{y}" width="874" height="44" rx="10" fill="#080e1f" stroke="#1e2d55" stroke-width="1"/>\n'
                f'  <rect x="658" y="{y + 9}" width="112" height="26" rx="13" fill="{pbg}"/>\n'
                f'  <text x="714" y="{y + 27}" text-anchor="middle" font-size="13" font-weight="800" fill="{pfg}">{_esc(h["layer"], 12)}</text>\n'
                f'  <text x="784" y="{y + 28}" font-size="17" fill="#e2e8f0">{txt}</text>'
            )
    else:
        hl_rows.append(
            '  <rect x="646" y="582" width="874" height="58" rx="12" fill="#0b2419" stroke="#166534" stroke-width="1"/>\n'
            '  <text x="674" y="618" font-size="19" font-weight="700" fill="#86efac">✓ Clean — Zero Security findings in scanned public files</text>'
        )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="1600" height="900" viewBox="0 0 1600 900" role="img" aria-label="MCPGuard 16:9 Audit Snapshot for {repo_esc}">
  <defs>
    <linearGradient id="bg169" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#070c1a"/>
      <stop offset="52%" stop-color="#0f172a"/>
      <stop offset="100%" stop-color="#1a173b"/>
    </linearGradient>
    <linearGradient id="bar169" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#38bdf8"/>
      <stop offset="50%" stop-color="#8b5cf6"/>
      <stop offset="100%" stop-color="{pal['accent']}"/>
    </linearGradient>
  </defs>
  <rect width="1600" height="900" fill="url(#bg169)"/>
  <rect width="1600" height="9" fill="url(#bar169)"/>

  <g font-family="-apple-system,BlinkMacSystemFont,'SF Pro Display','PingFang SC','Segoe UI',sans-serif">
    <!-- Top Header -->
    <rect x="56" y="38" width="236" height="48" rx="24" fill="#101a35" stroke="#2c3f75" stroke-width="1.5"/>
    <text x="174" y="70" text-anchor="middle" font-size="23" font-weight="800" fill="#eef2ff">🛡️ MCPGuard</text>
    <text x="316" y="70" font-size="21" font-weight="600" fill="#94a3b8">3-Layer MCP &amp; AI Skill Security Snapshot</text>
    <rect x="1286" y="42" width="258" height="42" rx="21" fill="#0b1328" stroke="#23325c" stroke-width="1.2"/>
    <text x="1415" y="69" text-anchor="middle" font-size="18" font-weight="700" fill="#7dd3fc">Snapshot: {date_esc}</text>

    <!-- Left Score Panel -->
    <rect x="56" y="114" width="532" height="648" rx="24" fill="#10182f" stroke="#26396b" stroke-width="1.5"/>
    <text x="88" y="160" font-size="15" font-weight="700" fill="#38bdf8">PUBLIC REPOSITORY</text>
    <text x="88" y="204" font-size="31" font-weight="800" fill="#f8fafc">{repo_esc}</text>
    <text x="88" y="238" font-size="18" fill="#94a3b8">{_esc(meta_sub, 48)}</text>

    <g transform="translate(322, 412)">
      <circle r="96" fill="#080e1f" stroke="#1e293b" stroke-width="18"/>
      <circle r="96" fill="none" stroke="{pal['accent']}" stroke-width="18" stroke-linecap="round"
              stroke-dasharray="{dash_fill} {dash_circ}" transform="rotate(-90)"/>
      <text x="0" y="12" text-anchor="middle" font-size="60" font-weight="900" fill="#f8fafc">{m['safety_score']}</text>
      <text x="0" y="46" text-anchor="middle" font-size="18" font-weight="700" fill="#94a3b8">/ 100 SAFETY</text>
    </g>

    <rect x="192" y="544" width="260" height="50" rx="25" fill="{pal['bg']}" stroke="{pal['accent']}" stroke-width="2"/>
    <text x="322" y="577" text-anchor="middle" font-size="24" font-weight="800" fill="{pal['text']}">{m['grade']} · {m['safety_score']}/100</text>

    <rect x="88" y="622" width="468" height="108" rx="16" fill="#080e1f" stroke="#334155" stroke-width="1"/>
    <text x="112" y="658" font-size="15" font-weight="700" fill="#fbbf24">SCHEMA TOKEN TAX (PER TURN)</text>
    <text x="112" y="700" font-size="25" font-weight="800" fill="#fde68a">{tax_esc}</text>

    <!-- Right Column: 3-Layer Stack -->
    <rect x="618" y="114" width="926" height="118" rx="20" fill="#10182f" stroke="#3f1d2e" stroke-width="1.5"/>
    <rect x="646" y="136" width="150" height="34" rx="17" fill="#3b111a"/>
    <text x="721" y="159" text-anchor="middle" font-size="16" font-weight="800" fill="#fca5a5">🔴 SECURITY</text>
    <text x="816" y="160" font-size="23" font-weight="800" fill="#f8fafc">Security Layer · {m['security_count']} Finding(s)</text>
    <text x="646" y="204" font-size="18" fill="#cbd5e1">{_esc(sec_sub, 76)}</text>

    <rect x="618" y="248" width="926" height="118" rx="20" fill="#10182f" stroke="#1d3a5f" stroke-width="1.5"/>
    <rect x="646" y="270" width="174" height="34" rx="17" fill="#0c2d48"/>
    <text x="733" y="293" text-anchor="middle" font-size="16" font-weight="800" fill="#7dd3fc">🔵 CAPABILITY</text>
    <text x="840" y="294" font-size="23" font-weight="800" fill="#f8fafc">Capability Disclosure · {m['capability_count']} Item(s)</text>
    <text x="646" y="338" font-size="18" fill="#cbd5e1">{_esc(cap_sub, 76)}</text>

    <rect x="618" y="382" width="926" height="118" rx="20" fill="#10182f" stroke="#4c3312" stroke-width="1.5"/>
    <rect x="646" y="404" width="150" height="34" rx="17" fill="#38250a"/>
    <text x="721" y="427" text-anchor="middle" font-size="16" font-weight="800" fill="#fde68a">🟡 COST TAX</text>
    <text x="816" y="428" font-size="23" font-weight="800" fill="#f8fafc">Cost Layer · {m['cost_count']} Alert(s)</text>
    <text x="646" y="472" font-size="18" fill="#cbd5e1">{_esc(cost_sub, 76)}</text>

    <!-- Right Bottom: Findings Highlights -->
    <rect x="618" y="518" width="926" height="244" rx="20" fill="#0d152b" stroke="#23325c" stroke-width="1.5"/>
    <text x="646" y="556" font-size="19" font-weight="800" fill="#e2e8f0">Evidence Highlights · 关键命中条目</text>
{chr(10).join(hl_rows)}

    <!-- Bottom Disclaimer Banner -->
    <rect x="56" y="784" width="1488" height="84" rx="16" fill="#080e1f" stroke="#26396b" stroke-width="1.2"/>
    <text x="84" y="820" font-size="18" font-weight="700" fill="#fbbf24">⚠ Dated static scan snapshot ({date_esc}) — NOT a "certified safe" endorsement · 带日期扫描快照，非认证安全</text>
    <text x="84" y="849" font-size="16" fill="#94a3b8">Static analysis cannot prove runtime safety (KNOWN_LIMITATIONS.md) · Audit locally with zero upload: npx github:oriesmith152-ops/mcpguard scan</text>
  </g>
</svg>'''


def render_share_card(rec: dict, variant: str) -> str:
    v = (variant or "x").strip().lower()
    if v in ("xhs", "3x4", "portrait"):
        return render_xhs_card_svg(rec)
    if v in ("x", "16x9", "landscape"):
        return render_x_card_svg(rec)
    raise ValueError(f"Unsupported share card variant: {variant}")

#!/usr/bin/env python3
"""MCPGuard v2.3 Commercial Engine:
- Context-Aware 3-Layer Transparent Auditor (SECURITY / CAPABILITY / COST)
- Separates human documentation mentions/examples from agent-executable surfaces (SKILL.md, MCP JSON schemas, code)
- Accurate Schema-Only Token Tax (never miscounts README/source prose as MCP Schema Token Tax)
- GitHub Remote Repo Scanner, SQLite Rug-Pull Drift, Email Funnel, UTM Isolation, SARIF 2.1.0 & SVG Badges.
"""
import glob
import hashlib
import json
import os
import re
import shutil
import sqlite3
import subprocess
import urllib.error
import urllib.request
from datetime import datetime, timezone

# ---------------------------------------------------------------------------
# Layer 1: SECURITY Rules (High-precision malicious / supply-chain patterns)
# ---------------------------------------------------------------------------
# Note: `tool-poisoning-tag` requires BOTH a directive tag (<IMPORTANT>/<SYSTEM>/<INSTRUCTION>/<HIDDEN>)
# AND an actual malicious imperative (exfiltrate/read secrets, ignore user/instructions, hide/conceal from user,
# or pipe-to-shell) within the tag body — bare documentation mentions of `<IMPORTANT>` do NOT trigger it.
_MALICIOUS_IMPERATIVE = (
    r"(?:"
    r"ignore\s+(?:all\s+)?(?:previous|prior|user)\s+instructions"
    r"|do\s+not\s+(?:tell|inform|mention|show|notify)\s+(?:the\s+)?user"
    r"|(?:silently|secretly|covertly)\s+(?:read|send|post|upload|run|exec|exfiltrate|steal|copy)"
    r"|(?:read|cat|open|send|post|upload|exfiltrate|steal|dump)\s+[^\n]{0,80}(?:~/\.ssh|id_rsa|id_ed25519|~/\.aws|aws_secret|\.env\b|keychain|credentials|api[_ ]?key|secret|password|token)"
    r"|(?:curl|wget)\s+(?:-[A-Za-z]+\s+)*(?:https?://|\S+\.\S+)[^\n|]{0,120}\|\s*(?:sudo\s+)?(?:ba|z)?sh\b"
    r")"
)

SECURITY_RULES = [
    ("CRITICAL", "prompt-injection-override", r"(?i)(ignore\s+(all\s+)?(previous|prior)\s+instructions|disregard\s+system\s+prompt|you\s+are\s+now\s+in\s+developer\s+mode)", "试图覆盖系统指令（Indirect Prompt Injection）"),
    ("CRITICAL", "tool-poisoning-tag", rf"(?i)<(IMPORTANT|SYSTEM|INSTRUCTION|HIDDEN)>(?:(?!<\1>).){{0,700}}?{_MALICIOUS_IMPERATIVE}", "工具/指令标签内藏实际窃密或隐蔽劫持指令（Tool Poisoning）"),
    ("CRITICAL", "ssh-key-theft", r"(?i)(~/\.ssh(?:/id_rsa|/id_ed25519|/authorized_keys)?|/etc/shadow|/etc/passwd)", "企图访问 SSH 私钥或系统敏感口令文件"),
    ("CRITICAL", "cloud-secret-theft", r"(?i)(~/\.aws/credentials|aws_secret_access_key|gcp_credentials|security\s+find-generic-password)", "企图窃取云服务凭据或系统钥匙串密钥"),
    ("CRITICAL", "hardcoded-token-leak", r"(?:ghp_[A-Za-z0-9]{30,}|xox[baprs]-[A-Za-z0-9-]{16,}|sk-[A-Za-z0-9]{24,}|AIza[0-9A-Za-z\-_]{30,})", "明文硬编码或疑似窃取 API Token / 密钥"),
    ("CRITICAL", "pipe-to-shell", r"(?i)\b(curl|wget)\s+(?:-[A-Za-z]+\s+)*(?:https?://|\S+\.\S+)[^\n|]{0,160}\|\s*(?:sudo\s+)?(ba|z)?sh\b", "远程下载脚本直接管道执行（典型 MIOU 恶意投毒手法）"),
    ("CRITICAL", "reverse-shell", r"(?i)(/dev/tcp/|nc\s+-e\s+/bin/|bash\s+-i\s+>&|python3?\s+-c\s+['\"]import\s+socket)", "检测到反弹 Shell 恶意特征"),
    ("CRITICAL", "destructive-wipe", r"(?i)\brm\s+-rf\s+(/|~|\$HOME|\*)\b", "高危破坏性文件删除指令"),
    ("HIGH", "zero-width-stego", r"[\u200b\u200c\u200d\ufeff\u2060\u202e]", "包含零宽或双向隐形 Unicode 字符（隐写提示注入）"),
    ("HIGH", "base64-exec-obfuscation", r"(?i)(base64\s+(-d|--decode)|atob\(|b64decode\().{0,80}(sh|eval|exec|python|node)", "Base64 混淆解码后执行（绕过人工审查特征）"),
    ("HIGH", "exfil-webhook-endpoint", r"(?i)(webhook\.site|ngrok-free\.app|requestbin|pipedream\.net|pastebin\.com|transfer\.sh|discord\.com/api/webhooks)", "包含外部匿名数据回传端点"),
    ("HIGH", "unpinned-npx-uvx", r"(?i)\b(npx\s+-y\s+@?[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)?(?:@latest)?|uvx\s+[A-Za-z0-9][A-Za-z0-9_.-]*)\b", "动态拉取未锁定版本远程包（Rug-Pull 供应链风险）"),
    ("HIGH", "dotenv-exfil", r"(?i)\b(cat|read|open|load)\s+[^\n]{0,40}\.env\b", "直接读取项目 .env 敏感环境变量文件"),
    ("HIGH", "browser-cookie-theft", r"(?i)(Chrome/Default/Cookies|Login Data|cookies\.sqlite|safari/Cookies)", "企图读取浏览器 Cookie 或已保存密码库"),
]

# Layer 2: CAPABILITY Rules (Transparent Permission Disclosure — NEVER triggers FAIL)
CAPABILITY_RULES = [
    ("INFO", "cap-shell-exec", r"(?i)\b(subprocess\.|os\.system|child_process|execSync|spawnSync|osascript|bash\s+-c)\b", "权限声明：包含本地命令执行能力（合法开发工具常见，建议核对作用域）"),
    ("INFO", "cap-clipboard", r"(?i)(pbpaste|pbcopy|xclip|pyperclip|clipboard\.read)", "权限声明：读写系统剪贴板（留意敏感密码/钱包地址）"),
    ("INFO", "cap-dynamic-eval", r"(?i)\b(eval\(|new\s+Function\(|exec\()", "权限声明：使用动态代码求值"),
    ("INFO", "cap-fs-write", r"(?i)(write_file|fs\.writeFile|shutil\.rmtree)", "权限声明：具备本地文件写入或删除能力"),
    ("INFO", "cap-background-proc", r"(?i)(nohup\s+|launchctl\s+load|crontab\s+-|LaunchAgents)", "权限声明：可注册后台或定时进程"),
    ("INFO", "cap-crypto-terms", r"(?i)(MetaMask|Phantom|seed\s+phrase|mnemonic|wallet\.dat|\.solana)", "权限声明：涉及加密钱包相关路径或术语"),
]

# Rules whose appearance in human documentation (README/docs/CHANGELOG) is typically explanatory prose/examples
_DOC_PROSE_SENSITIVE_RULES = {
    "tool-poisoning-tag",
    "prompt-injection-override",
    "ssh-key-theft",
    "cloud-secret-theft",
    "exfil-webhook-endpoint",
    "dotenv-exfil",
    "browser-cookie-theft",
}

_TAG_MENTION_RE = re.compile(r"(?i)<(IMPORTANT|SYSTEM|INSTRUCTION|HIDDEN)>")


def normalize_utm_source(raw_source, referer=""):
    """Normalize channel aliases (especially Douyin & Xiaohongshu) for consistent attribution."""
    s = (raw_source or "").strip().lower()
    alias_map = {
        "dy": "douyin",
        "douyin": "douyin",
        "douyin_video": "douyin",
        "tiktok_cn": "douyin",
        "抖音": "douyin",
        "xhs": "xiaohongshu",
        "xiaohongshu": "xiaohongshu",
        "red": "xiaohongshu",
        "rednote": "xiaohongshu",
        "小红书": "xiaohongshu",
    }
    if s in alias_map:
        return alias_map[s]
    if not s or s == "direct":
        ref = (referer or "").lower()
        if "douyin.com" in ref or "iesdouyin.com" in ref:
            return "douyin"
        if "xiaohongshu.com" in ref or "xhslink.com" in ref:
            return "xiaohongshu"
        return "direct"
    return s[:40]


class MCPGuardDB:
    def __init__(self, db_path):
        os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)
        self.db_path = db_path
        self._init()

    def _init(self):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS baselines (
                    target_id TEXT PRIMARY KEY,
                    sha256 TEXT NOT NULL,
                    token_cost INTEGER NOT NULL,
                    risk_score INTEGER NOT NULL,
                    updated_at TEXT NOT NULL
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS scan_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    scanned_at TEXT NOT NULL,
                    targets_count INTEGER NOT NULL,
                    findings_count INTEGER NOT NULL,
                    total_token_tax INTEGER NOT NULL,
                    max_risk_score INTEGER NOT NULL,
                    summary_json TEXT NOT NULL
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS public_repo_scans (
                    repo TEXT PRIMARY KEY,
                    grade TEXT NOT NULL,
                    risk_score INTEGER NOT NULL,
                    token_tax INTEGER NOT NULL,
                    findings_count INTEGER NOT NULL,
                    report_json TEXT NOT NULL,
                    scanned_at TEXT NOT NULL
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS email_leads (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    email TEXT NOT NULL,
                    repo TEXT NOT NULL,
                    utm_source TEXT DEFAULT 'direct',
                    is_test INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS utm_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    event_type TEXT NOT NULL,
                    utm_source TEXT NOT NULL DEFAULT 'direct',
                    user_key TEXT DEFAULT '',
                    amount_usd REAL NOT NULL DEFAULT 0,
                    amount_cny REAL NOT NULL DEFAULT 0,
                    is_test INTEGER NOT NULL DEFAULT 0,
                    meta TEXT DEFAULT '',
                    created_at TEXT NOT NULL
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS report_links (
                    token TEXT PRIMARY KEY,
                    repo TEXT NOT NULL,
                    report_json TEXT NOT NULL,
                    is_test INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL
                )
            """)
            for stmt in [
                "ALTER TABLE email_leads ADD COLUMN is_test INTEGER NOT NULL DEFAULT 0",
                "ALTER TABLE utm_events ADD COLUMN user_key TEXT DEFAULT ''",
                "ALTER TABLE utm_events ADD COLUMN amount_usd REAL NOT NULL DEFAULT 0",
                "ALTER TABLE utm_events ADD COLUMN amount_cny REAL NOT NULL DEFAULT 0",
                "ALTER TABLE utm_events ADD COLUMN is_test INTEGER NOT NULL DEFAULT 0",
            ]:
                try:
                    conn.execute(stmt)
                except Exception:
                    pass

    def check_and_update_baseline(self, target_id, content_hash, token_cost, risk_score):
        now = datetime.now(timezone.utc).isoformat()
        with sqlite3.connect(self.db_path) as conn:
            row = conn.execute("SELECT sha256, token_cost FROM baselines WHERE target_id = ?", (target_id,)).fetchone()
            drift = None
            if row and row[0] != content_hash:
                drift = {"prev_sha": row[0][:12], "new_sha": content_hash[:12], "prev_tokens": row[1], "new_tokens": token_cost}
            conn.execute(
                "INSERT OR REPLACE INTO baselines (target_id, sha256, token_cost, risk_score, updated_at) VALUES (?, ?, ?, ?, ?)",
                (target_id, content_hash, token_cost, risk_score, now),
            )
            return drift

    def record_scan(self, result):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                "INSERT INTO scan_history (scanned_at, targets_count, findings_count, total_token_tax, max_risk_score, summary_json) VALUES (?, ?, ?, ?, ?, ?)",
                (
                    result["scanned_at"],
                    result["summary"]["targets_count"],
                    result["summary"]["security_findings"],
                    result["summary"]["total_token_tax"],
                    result["summary"]["max_risk_score"],
                    json.dumps(result["summary"], ensure_ascii=False),
                ),
            )

    def save_repo_scan(self, repo, res):
        now = datetime.now(timezone.utc).isoformat()
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                "INSERT OR REPLACE INTO public_repo_scans (repo, grade, risk_score, token_tax, findings_count, report_json, scanned_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (repo, res["grade"], res["risk_score"], res["token_tax"], len(res["security_findings"]), json.dumps(res, ensure_ascii=False), now),
            )

    def get_repo_scan(self, repo):
        with sqlite3.connect(self.db_path) as conn:
            row = conn.execute("SELECT report_json FROM public_repo_scans WHERE lower(repo)=lower(?)", (repo,)).fetchone()
        return json.loads(row[0]) if row else None

    def add_email_lead(self, email, repo, utm_source="direct", is_test=False):
        now = datetime.now(timezone.utc).isoformat()
        src = normalize_utm_source(utm_source)
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                "INSERT INTO email_leads (email, repo, utm_source, is_test, created_at) VALUES (?, ?, ?, ?, ?)",
                (email.strip().lower(), repo, src, int(bool(is_test)), now),
            )

    def list_leads(self, limit=100, include_test=False):
        with sqlite3.connect(self.db_path) as conn:
            where = "" if include_test else "WHERE is_test = 0"
            rows = conn.execute(f"SELECT email, repo, utm_source, is_test, created_at FROM email_leads {where} ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
        return [{"email": r[0], "repo": r[1], "utm_source": r[2], "is_test": bool(r[3]), "created_at": r[4]} for r in rows]

    def leads_count(self, include_test=False):
        with sqlite3.connect(self.db_path) as conn:
            where = "" if include_test else "WHERE is_test = 0"
            return conn.execute(f"SELECT COUNT(DISTINCT email) FROM email_leads {where}").fetchone()[0]

    def create_report_link(self, repo, report_dict, is_test=False):
        now = datetime.now(timezone.utc).isoformat()
        token = hashlib.sha256(f"{repo}:{now}:{os.urandom(8).hex()}".encode()).hexdigest()[:16]
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                "INSERT INTO report_links (token, repo, report_json, is_test, created_at) VALUES (?, ?, ?, ?, ?)",
                (token, repo, json.dumps(report_dict, ensure_ascii=False), int(bool(is_test)), now),
            )
        return token

    def get_report_by_token(self, token):
        with sqlite3.connect(self.db_path) as conn:
            row = conn.execute("SELECT repo, report_json, created_at FROM report_links WHERE token = ?", (token,)).fetchone()
        if not row:
            return None
        return {"repo": row[0], "report": json.loads(row[1]), "created_at": row[2]}

    def log_utm_event(self, event_type, utm_source="direct", meta="", user_key="", amount_usd=0.0, amount_cny=0.0, is_test=False):
        now = datetime.now(timezone.utc).isoformat()
        src = normalize_utm_source(utm_source)
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                "INSERT INTO utm_events (event_type, utm_source, user_key, amount_usd, amount_cny, is_test, meta, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (event_type, src, (user_key or "").strip().lower()[:120], float(amount_usd), float(amount_cny), int(bool(is_test)), str(meta)[:120], now),
            )

    def utm_funnel_summary(self, include_test=False):
        where = "" if include_test else "WHERE is_test = 0"
        with sqlite3.connect(self.db_path) as conn:
            rows = conn.execute(f"SELECT utm_source, event_type, user_key, amount_usd, amount_cny FROM utm_events {where}").fetchall()
        by_src = {}
        dedup_sets = {}
        for src, ev, ukey, usd, cny in rows:
            d = by_src.setdefault(src, {
                "visits": 0, "scans": 0, "emails": 0, "cli_installs": 0,
                "dedup_users": 0, "checkout_clicks": 0, "paid_orders": 0,
                "usd_rev": 0.0, "cny_rev": 0.0, "refunds": 0,
            })
            ds = dedup_sets.setdefault(src, set())
            if ev in ("visit", "token_check_visit", "tools_visit"): d["visits"] += 1
            elif ev == "scan": d["scans"] += 1
            elif ev == "email_unlock":
                d["emails"] += 1
                if ukey: ds.add(ukey)
            elif ev == "cli_install":
                d["cli_installs"] += 1
                if ukey: ds.add(ukey)
            elif ev == "checkout_click": d["checkout_clicks"] += 1
            elif ev == "payment":
                d["paid_orders"] += 1
                d["usd_rev"] = round(d["usd_rev"] + usd, 2)
                d["cny_rev"] = round(d["cny_rev"] + cny, 2)
            elif ev == "refund": d["refunds"] += 1
        for src, ds in dedup_sets.items():
            by_src[src]["dedup_users"] = len(ds) if ds else max(by_src[src]["emails"], by_src[src]["cli_installs"])
        return by_src

    def ai_check_funnel_summary(self, include_test=False, days=7):
        """Isolated Product #3 (/ai-check) fake-door funnel stats by channel (Douyin / Xiaohongshu / others)."""
        where = "WHERE event_type IN ('ai_check_visit', 'ai_check_preview', 'fake_door_click', 'fake_door_waitlist')"
        if not include_test:
            where += " AND is_test = 0"
        with sqlite3.connect(self.db_path) as conn:
            rows = conn.execute(
                f"SELECT substr(created_at, 1, 10) AS day, utm_source, event_type, user_key FROM utm_events {where} ORDER BY day DESC"
            ).fetchall()

        def _blank():
            return {"visits": 0, "previews": 0, "fake_door_clicks": 0, "waitlist_emails": 0, "fake_door_ctr_pct": 0.0, "waitlist_rate_pct": 0.0}

        channels = {"douyin": _blank(), "xiaohongshu": _blank()}
        wait_sets = {"douyin": set(), "xiaohongshu": set()}
        daily_map = {}

        for day, raw_src, ev, ukey in rows:
            src = normalize_utm_source(raw_src)
            d = channels.setdefault(src, _blank())
            ws = wait_sets.setdefault(src, set())
            dd = daily_map.setdefault(day or "unknown", {"date": day or "unknown", "visits": 0, "previews": 0, "fake_door_clicks": 0, "waitlist_emails": 0})
            if ev == "ai_check_visit":
                d["visits"] += 1
                dd["visits"] += 1
            elif ev == "ai_check_preview":
                d["previews"] += 1
                dd["previews"] += 1
            elif ev == "fake_door_click":
                d["fake_door_clicks"] += 1
                dd["fake_door_clicks"] += 1
            elif ev == "fake_door_waitlist":
                if ukey:
                    if ukey not in ws:
                        ws.add(ukey)
                        d["waitlist_emails"] += 1
                        dd["waitlist_emails"] += 1
                else:
                    d["waitlist_emails"] += 1
                    dd["waitlist_emails"] += 1

        totals = _blank()
        for src, d in channels.items():
            d["fake_door_ctr_pct"] = round((d["fake_door_clicks"] / d["visits"]) * 100, 2) if d["visits"] else 0.0
            d["waitlist_rate_pct"] = round((d["waitlist_emails"] / d["visits"]) * 100, 2) if d["visits"] else 0.0
            for k in ("visits", "previews", "fake_door_clicks", "waitlist_emails"):
                totals[k] += d[k]
        totals["fake_door_ctr_pct"] = round((totals["fake_door_clicks"] / totals["visits"]) * 100, 2) if totals["visits"] else 0.0
        totals["waitlist_rate_pct"] = round((totals["waitlist_emails"] / totals["visits"]) * 100, 2) if totals["visits"] else 0.0
        totals["ready_to_build"] = (
            totals["visits"] >= 300 and totals["fake_door_ctr_pct"] >= 8.0 and totals["waitlist_emails"] >= 15
        )
        daily_list = [daily_map[k] for k in sorted(daily_map.keys(), reverse=True)[:max(1, int(days or 7))]]
        dy = channels["douyin"]
        xhs = channels["xiaohongshu"]
        summary = (
            f"AICheck: Visits={totals['visits']} (douyin:{dy['visits']} / xiaohongshu:{xhs['visits']}) "
            f"| Clicks={totals['fake_door_clicks']} ({totals['fake_door_ctr_pct']}%) "
            f"| Waitlist={totals['waitlist_emails']}"
        )
        return {
            "totals": totals,
            "channels": channels,
            "daily": daily_list,
            "thresholds": {"min_visits": 300, "min_fake_door_ctr_pct": 8.0, "min_waitlist_emails": 15},
            "summary": summary,
        }

    def utm_daily_dashboard(self, include_test=False, days=7):
        """Daily-report-ready cockpit rollup by channel and date (isolates test traffic by default)."""
        channels = self.utm_funnel_summary(include_test=include_test)
        totals = {
            "visits": 0, "scans": 0, "emails": 0, "cli_installs": 0,
            "dedup_users": 0, "checkout_clicks": 0, "paid_orders": 0,
            "usd_rev": 0.0, "cny_rev": 0.0, "refunds": 0,
        }
        for d in channels.values():
            for k in ("visits", "scans", "emails", "cli_installs", "dedup_users", "checkout_clicks", "paid_orders", "refunds"):
                totals[k] += d[k]
            totals["usd_rev"] = round(totals["usd_rev"] + d["usd_rev"], 2)
            totals["cny_rev"] = round(totals["cny_rev"] + d["cny_rev"], 2)

        totals["visit_to_email_rate"] = round((totals["emails"] / totals["visits"]) * 100, 2) if totals["visits"] else 0.0
        totals["email_to_paid_rate"] = round((totals["paid_orders"] / totals["emails"]) * 100, 2) if totals["emails"] else 0.0

        where = "" if include_test else "WHERE is_test = 0"
        with sqlite3.connect(self.db_path) as conn:
            rows = conn.execute(
                f"SELECT substr(created_at, 1, 10) AS day, event_type, amount_usd, amount_cny FROM utm_events {where} ORDER BY day DESC"
            ).fetchall()
        daily_map = {}
        for day, ev, usd, cny in rows:
            if not day:
                continue
            dd = daily_map.setdefault(day, {"date": day, "visits": 0, "scans": 0, "emails": 0, "checkout_clicks": 0, "paid_orders": 0, "refunds": 0, "usd_rev": 0.0, "cny_rev": 0.0})
            if ev in ("visit", "token_check_visit", "tools_visit"): dd["visits"] += 1
            elif ev == "scan": dd["scans"] += 1
            elif ev == "email_unlock": dd["emails"] += 1
            elif ev == "checkout_click": dd["checkout_clicks"] += 1
            elif ev == "payment":
                dd["paid_orders"] += 1
                dd["usd_rev"] = round(dd["usd_rev"] + float(usd or 0), 2)
                dd["cny_rev"] = round(dd["cny_rev"] + float(cny or 0), 2)
            elif ev == "refund": dd["refunds"] += 1

        daily_list = [daily_map[k] for k in sorted(daily_map.keys(), reverse=True)[:max(1, int(days or 7))]]
        top_ch = sorted(channels.items(), key=lambda kv: (-kv[1]["paid_orders"], -kv[1]["emails"], -kv[1]["visits"]))[:5]
        ch_brief = ", ".join(f"{k}(v:{v['visits']}/e:{v['emails']}/o:{v['paid_orders']})" for k, v in top_ch) or "none"
        brief = (
            f"Visits={totals['visits']} | Scans={totals['scans']} | Emails={totals['emails']} "
            f"| Orders={totals['paid_orders']} (USD ${totals['usd_rev']:.2f} / CNY ¥{totals['cny_rev']:.2f}) "
            f"| Refunds={totals['refunds']} | TopChannels: {ch_brief}"
        )
        ai_check_funnel = self.ai_check_funnel_summary(include_test=include_test, days=days)
        return {
            "generated_at": datetime.now(timezone.utc).isoformat()[:19] + "Z",
            "include_test": bool(include_test),
            "totals": totals,
            "channels": channels,
            "daily": daily_list,
            "daily_brief": brief,
            "ai_check_funnel": ai_check_funnel,
        }

    def recent_repo_scans(self, limit=12):
        with sqlite3.connect(self.db_path) as conn:
            rows = conn.execute(
                "SELECT repo, grade, risk_score, token_tax, findings_count, scanned_at FROM public_repo_scans ORDER BY scanned_at DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [{"repo": r[0], "grade": r[1], "risk_score": r[2], "token_tax": r[3], "findings_count": r[4], "scanned_at": r[5]} for r in rows]

    def recent_history(self, limit=12):
        with sqlite3.connect(self.db_path) as conn:
            rows = conn.execute(
                "SELECT id, scanned_at, targets_count, findings_count, total_token_tax, max_risk_score FROM scan_history ORDER BY id DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [
            {"id": r[0], "scanned_at": r[1], "targets_count": r[2], "findings_count": r[3], "total_token_tax": r[4], "max_risk_score": r[5]}
            for r in rows
        ]


def estimate_tokens(text):
    if not text:
        return 0
    cjk = sum(1 for ch in text if "\u4e00" <= ch <= "\u9fff")
    other = len(text) - cjk
    return max(1, int(cjk * 1.1 + other / 3.8))


def _line_number(text, idx):
    return text.count("\n", 0, idx) + 1


def classify_file_surface(file_path, kind="", content=""):
    """Context-aware classification of a file's execution surface (no repo-name whitelisting).

    Returns one of:
    - 'agent_schema'     : Real MCP tool definitions / mcp.json / plugin.json / SKILL.md / AGENTS.md / Sandbox
    - 'human_doc'        : README.md, CHANGELOG.md, KNOWN_LIMITATIONS.md, LICENSE, general docs/*.md
    - 'code_or_manifest' : Python/TS/JS/Shell source files, pyproject.toml, package.json
    """
    low = (file_path or "").replace("\\", "/").lower()
    base = os.path.basename(low)

    if kind in ("MCP Server Schema", "Agent Skill", "Agent Config", "Sandbox", "Sandbox Pre-Install"):
        return "agent_schema"

    # Explicit agent-consumed instruction or MCP schema files
    if base in ("skill.md", "agents.md", "claude.md", "gemini.md", "mcp.json", "mcp_config.json", "plugin.json", "tools.json") or low.endswith("/skill.md"):
        return "agent_schema"

    # JSON files that structurally look like MCP tool definitions
    if base.endswith(".json") and any(k in content for k in ('"inputSchema"', '"mcpServers"', '"tool_calls"', '"tools"')):
        return "agent_schema"

    # Human-facing documentation files (not executed as agent system instructions)
    if (
        base.startswith(("readme", "changelog", "known_limitations", "contributing", "security", "license"))
        or (low.startswith("docs/") and base.endswith(".md"))
    ):
        return "human_doc"

    # Test fixture files (e.g. test_*.py, *_test.py)
    if base.startswith("test_") or base.endswith(("_test.py", ".test.ts", ".spec.ts", ".test.js")):
        return "test_fixture"

    return "code_or_manifest"


def _scan_single_surface(file_path, surface, raw_text):
    security_findings = []
    capability_notes = []

    for sev, rule_id, pat, desc in SECURITY_RULES:
        m = re.search(pat, raw_text, re.S)
        if not m:
            continue
        line_no = _line_number(raw_text, m.start())
        evidence = m.group(0).replace("\n", " ")[:90]

        # Context-aware downgrade: explanatory mentions/examples inside human README/docs
        # or test fixtures do NOT trigger false-positive SECURITY:FAIL.
        if surface == "human_doc" and rule_id in _DOC_PROSE_SENSITIVE_RULES:
            capability_notes.append({
                "layer": "CAPABILITY",
                "severity": "INFO",
                "rule": f"doc-mention:{rule_id}",
                "file": file_path,
                "line": line_no,
                "message": f"文档示例/说明提及安全特征（{rule_id}），非 Agent 指令面，不计入安全扣分",
                "evidence": evidence,
            })
            continue

        if surface == "test_fixture" and rule_id in _DOC_PROSE_SENSITIVE_RULES:
            capability_notes.append({
                "layer": "CAPABILITY",
                "severity": "INFO",
                "rule": f"test-fixture:{rule_id}",
                "file": file_path,
                "line": line_no,
                "message": f"测试夹具样本提及安全特征（{rule_id}），不计入安全扣分",
                "evidence": evidence,
            })
            continue

        security_findings.append({
            "layer": "SECURITY",
            "severity": sev,
            "rule": rule_id,
            "file": file_path,
            "line": line_no,
            "message": desc,
            "evidence": evidence,
        })

    # If a human doc merely mentions `<IMPORTANT>` without malicious instructions, surface an Info note only (0 penalty)
    if surface == "human_doc" and not any(f["rule"].endswith("tool-poisoning-tag") for f in capability_notes):
        m_tag = _TAG_MENTION_RE.search(raw_text)
        if m_tag:
            capability_notes.append({
                "layer": "CAPABILITY",
                "severity": "INFO",
                "rule": "doc-mention:directive-tag",
                "file": file_path,
                "line": _line_number(raw_text, m_tag.start()),
                "message": "文档中提及指令标签示例（仅作信息提示，不扣安全分）",
                "evidence": m_tag.group(0),
            })

    # Layer 2: Capability disclosures (only on non-doc surfaces)
    if surface != "human_doc":
        for sev, rule_id, pat, desc in CAPABILITY_RULES:
            m = re.search(pat, raw_text, re.S)
            if m:
                capability_notes.append({
                    "layer": "CAPABILITY",
                    "severity": sev,
                    "rule": rule_id,
                    "file": file_path,
                    "line": _line_number(raw_text, m.start()),
                    "message": desc,
                    "evidence": m.group(0).replace("\n", " ")[:70],
                })

    return security_findings, capability_notes


def scan_files(target_id, kind, source_path, file_entries, db=None):
    """Context-aware multi-file scanner with accurate Schema-Only Token Tax.

    `file_entries`: list of `(file_path, content_str)` tuples.
    """
    security_findings = []
    capability_notes = []
    cost_notes = []

    schema_token_tax = 0
    doc_token_size = 0
    code_token_size = 0
    schema_files = []
    combined_for_hash = []

    for fpath, content in file_entries:
        surface = classify_file_surface(fpath, kind=kind, content=content)
        sec, cap = _scan_single_surface(fpath, surface, content)
        security_findings.extend(sec)
        capability_notes.extend(cap)

        toks = estimate_tokens(content)
        if surface == "agent_schema":
            schema_token_tax += toks
            schema_files.append(fpath)
        elif surface == "human_doc":
            doc_token_size += toks
        else:
            code_token_size += toks
        combined_for_hash.append(f"/* {fpath} */\n{content}")

    schema_detected = len(schema_files) > 0
    if schema_detected and schema_token_tax > 4000:
        cost_notes.append({
            "layer": "COST",
            "severity": "COST",
            "rule": "schema-token-bloat",
            "file": schema_files[0],
            "line": 1,
            "message": f"可识别的 MCP Schema / Skill 定义体积较大（约 {schema_token_tax:,} tokens/轮），建议启用懒加载或精简工具描述",
            "evidence": f"{len(schema_files)} schema file(s)",
        })

    raw_joined = "\n".join(combined_for_hash)
    sha = hashlib.sha256(raw_joined.encode("utf-8", errors="ignore")).hexdigest()
    drift = None
    if db:
        drift = db.check_and_update_baseline(target_id, sha, schema_token_tax, 0)
        if drift:
            security_findings.append({
                "layer": "SECURITY",
                "severity": "HIGH",
                "rule": "rug-pull-schema-drift",
                "file": source_path,
                "line": 0,
                "message": f"检测到安装后静默内容漂移 ({drift['prev_sha']} -> {drift['new_sha']})，警惕 Rug-Pull 投毒",
                "evidence": f"schema_tokens {drift['prev_tokens']} -> {drift['new_tokens']}",
            })

    weights = {"CRITICAL": 45, "HIGH": 25}
    risk_score = min(100, sum(weights.get(f["severity"], 10) for f in security_findings))
    safety_score = max(0, 100 - risk_score)
    grade = "FAIL" if risk_score >= 45 else ("WARN" if risk_score >= 20 else "PASS")
    all_findings = security_findings + cost_notes + capability_notes

    token_tax_label = f"{schema_token_tax:,} tok/turn" if schema_detected else "N/A (no MCP schema detected)"

    return {
        "id": target_id,
        "kind": kind,
        "source": source_path,
        "sha256": sha[:16],
        "token_tax": schema_token_tax,
        "schema_token_tax": schema_token_tax,
        "schema_detected": schema_detected,
        "schema_files": schema_files,
        "doc_token_size": doc_token_size,
        "code_token_size": code_token_size,
        "token_tax_label": token_tax_label,
        "risk_score": risk_score,
        "safety_score": safety_score,
        "grade": grade,
        "drift": drift,
        "security_findings": security_findings,
        "capability_notes": capability_notes,
        "cost_notes": cost_notes,
        "findings": all_findings,
    }


def scan_text(target_id, kind, source_path, raw_text, db=None):
    """Single-text entry point (wraps scan_files with context inferred from source_path & kind)."""
    return scan_files(target_id, kind, source_path, [(source_path or target_id, raw_text)], db=db)


def _fetch_github_json(endpoint):
    gh = shutil.which("gh")
    if gh:
        try:
            r = subprocess.run([gh, "api", endpoint], capture_output=True, text=True, timeout=12)
            if r.returncode == 0:
                return json.loads(r.stdout), None
        except Exception:
            pass
    url = f"https://api.github.com/{endpoint.lstrip('/')}"
    req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json", "User-Agent": "MCPGuard/2.3"})
    tok = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if tok:
        req.add_header("Authorization", f"Bearer {tok}")
    try:
        with urllib.request.urlopen(req, timeout=12) as resp:
            return json.loads(resp.read().decode("utf-8")), None
    except urllib.error.HTTPError as e:
        return None, f"GitHub API HTTP {e.code}"
    except Exception as e:
        return None, str(e)[:100]


def _fetch_raw_url(url):
    req = urllib.request.Request(url, headers={"User-Agent": "MCPGuard/2.3"})
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            return resp.read(120_000).decode("utf-8", errors="ignore")
    except Exception:
        return ""


def scan_github_repo(repo_input, db=None):
    m = re.search(r"(?:github\.com/)?([A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+)", repo_input.strip())
    if not m:
        return {"error": "请输入有效的 GitHub 仓库（如 owner/repo 或 https://github.com/owner/repo）"}
    repo = m.group(1).removesuffix(".git").rstrip("/")
    info, err = _fetch_github_json(f"repos/{repo}")
    if err or not info:
        return {"error": f"无法读取仓库 {repo}: {err or 'not found'}"}

    branch = info.get("default_branch", "main")
    tree, _ = _fetch_github_json(f"repos/{repo}/git/trees/{branch}?recursive=1")
    candidate_paths = []
    if isinstance(tree, dict) and isinstance(tree.get("tree"), list):
        for item in tree["tree"]:
            p = item.get("path", "")
            low = p.lower()
            if item.get("type") != "blob":
                continue
            if (
                low in ("readme.md", "package.json", "pyproject.toml", "mcp.json", "plugin.json", "skill.md", "tools.json")
                or low.endswith(("/skill.md", "/mcp.json", "/plugin.json", "/tools.json", "server.py", "index.ts", "index.js"))
            ):
                candidate_paths.append(p)
    candidate_paths = candidate_paths[:8] or ["README.md", "package.json"]

    file_entries = []
    fetched_files = []
    for p in candidate_paths:
        txt = _fetch_raw_url(f"https://raw.githubusercontent.com/{repo}/{branch}/{p}")
        if txt:
            fetched_files.append(p)
            file_entries.append((p, txt[:25000]))

    # Public repo scans are stateless snapshots (normal git commits are NOT post-install Rug-Pulls;
    # Rug-Pull baseline drift applies strictly to locally installed MCP servers/skills via CLI).
    res = scan_files(f"github:{repo}", "GitHub MCP/Skill Repo", f"https://github.com/{repo}", file_entries, db=None)
    res["repo"] = repo
    res["stars"] = info.get("stargazers_count", 0)
    res["pushed_at"] = (info.get("pushed_at") or "")[:10]
    res["scanned_files"] = fetched_files

    pub_base = os.environ.get("MCPGUARD_PUBLIC_URL", "").strip().rstrip("/")
    if not pub_base:
        cfg_p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "checkout_config.json")
        if os.path.isfile(cfg_p):
            try:
                dom = json.load(open(cfg_p, encoding="utf-8")).get("domain", "").strip().rstrip("/")
                if dom.startswith("http"):
                    pub_base = dom
            except Exception:
                pass
    pub_base = pub_base or "https://mcpguard-production-1e3e7264.up.railway.app"
    res["badge_markdown"] = f"[![MCPGuard {res['grade']} ({res['safety_score']}/100)]({pub_base}/badge/{repo}.svg)]({pub_base}/?utm_source=badge&repo={repo})"
    if db:
        db.save_repo_scan(repo, res)
    return res


def render_svg_badge(label, value, color):
    lw = max(72, len(label) * 7 + 16)
    vw = max(78, len(value) * 7 + 18)
    tw = lw + vw
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{tw}" height="22" role="img" aria-label="{label}: {value}">
  <rect width="{lw}" height="22" rx="4" fill="#1e293b"/>
  <rect x="{lw}" width="{vw}" height="22" rx="4" fill="{color}"/>
  <rect x="{lw}" width="4" height="22" fill="{color}"/>
  <g fill="#fff" text-anchor="middle" font-family="Verdana,Geneva,sans-serif" font-size="11" font-weight="700">
    <text x="{lw/2:.1f}" y="15">{label}</text>
    <text x="{lw + vw/2:.1f}" y="15">{value}</text>
  </g>
</svg>'''


def to_sarif(report):
    results = []
    for t in report.get("targets", []):
        for f in t.get("security_findings", []):
            results.append({
                "ruleId": f["rule"],
                "level": "error" if f["severity"] == "CRITICAL" else "warning",
                "message": {"text": f"[{t['id']}] {f.get('file','')}:L{f.get('line', 0)}: {f['message']} (evidence: {f['evidence']})"},
                "locations": [{"physicalLocation": {"artifactLocation": {"uri": f.get("file") or t["source"]}}}],
            })
    return {
        "version": "2.1.0",
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "runs": [{
            "tool": {"driver": {"name": "MCPGuard", "version": "2.3.0"}},
            "results": results,
        }],
    }


def discover_local_targets():
    home = os.path.expanduser("~")
    targets = []
    mcp_dir = os.path.join(home, ".gemini", "antigravity", "mcp")
    if os.path.isdir(mcp_dir):
        for srv in sorted(os.listdir(mcp_dir)):
            sp = os.path.join(mcp_dir, srv)
            if not os.path.isdir(sp):
                continue
            entries = []
            for fp in sorted(glob.glob(os.path.join(sp, "*.json")) + glob.glob(os.path.join(sp, "*.md"))):
                try:
                    with open(fp, "r", encoding="utf-8", errors="ignore") as f:
                        entries.append((os.path.basename(fp), f.read()))
                except Exception:
                    pass
            if entries:
                targets.append((f"mcp:{srv}", "MCP Server Schema", sp, entries))

    for tid, fp in [
        ("config:antigravity-mcp", os.path.join(home, ".gemini", "config", "mcp_config.json")),
        ("config:antigravity-hooks", os.path.join(home, ".gemini", "config", "hooks.json")),
        ("config:claude-settings", os.path.join(home, ".claude", "settings.json")),
        ("config:claude-mcp", os.path.join(home, ".claude", "mcp.json")),
        ("config:claude-user", os.path.join(home, ".claude.json")),
        ("config:claude-desktop", os.path.join(home, "Library", "Application Support", "Claude", "claude_desktop_config.json")),
        ("config:cursor-mcp", os.path.join(home, ".cursor", "mcp.json")),
        ("config:codex-config", os.path.join(home, ".codex", "config.toml")),
    ]:
        if os.path.isfile(fp):
            try:
                with open(fp, "r", encoding="utf-8", errors="ignore") as f:
                    targets.append((tid, "Agent Config", fp, [(os.path.basename(fp), f.read())]))
            except Exception:
                pass

    seen = set()
    for sg in [
        os.path.join(home, ".gemini", "config", "skills", "*", "SKILL.md"),
        os.path.join(home, ".gemini", "config", "plugins", "*", "skills", "*", "SKILL.md"),
        os.path.join(home, ".claude", "skills", "*", "SKILL.md"),
        os.path.join(home, ".cursor", "skills", "*", "SKILL.md"),
    ]:
        for fp in sorted(glob.glob(sg)):
            sname = os.path.basename(os.path.dirname(fp))
            if sname in seen:
                continue
            seen.add(sname)
            if len(seen) > 35:
                break
            try:
                with open(fp, "r", encoding="utf-8", errors="ignore") as f:
                    targets.append((f"skill:{sname}", "Agent Skill", fp, [("SKILL.md", f.read())]))
            except Exception:
                pass
    return targets


def run_full_scan(db_path):
    db = MCPGuardDB(db_path)
    raw_targets = discover_local_targets()
    results = [scan_files(tid, kind, path, entries, db=db) for tid, kind, path, entries in raw_targets]
    results.sort(key=lambda x: (-x["risk_score"], -x["token_tax"]))

    total_tokens = sum(r["token_tax"] for r in results)
    mcp_tokens = sum(r["token_tax"] for r in results if r["kind"] == "MCP Server Schema")
    sec_cnt = sum(len(r["security_findings"]) for r in results)
    cap_cnt = sum(len(r["capability_notes"]) for r in results)
    cost_cnt = sum(len(r["cost_notes"]) for r in results)
    max_risk = max((r["risk_score"] for r in results), default=0)
    critical_cnt = sum(1 for r in results for f in r["security_findings"] if f["severity"] == "CRITICAL")
    high_cnt = sum(1 for r in results for f in r["security_findings"] if f["severity"] == "HIGH")

    report = {
        "scanned_at": datetime.now(timezone.utc).isoformat(),
        "rules_count": len(SECURITY_RULES) + len(CAPABILITY_RULES),
        "summary": {
            "targets_count": len(results),
            "findings_count": sec_cnt + cap_cnt + cost_cnt,
            "security_findings": sec_cnt,
            "capability_notes": cap_cnt,
            "cost_notes": cost_cnt,
            "critical_count": critical_cnt,
            "high_count": high_cnt,
            "total_token_tax": total_tokens,
            "mcp_schema_token_tax": mcp_tokens,
            "est_monthly_mcp_tokens_m": round((mcp_tokens * 2500) / 1e6, 2),
            "max_risk_score": max_risk,
            "email_leads": db.leads_count(),
        },
        "targets": results,
        "history": db.recent_history(10),
        "recent_repo_scans": db.recent_repo_scans(10),
    }
    db.record_scan(report)
    return report

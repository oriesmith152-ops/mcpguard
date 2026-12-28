#!/usr/bin/env python3
"""MCPGuard Automated Email Engine:
- Primary transport: Brevo HTTPS Transactional API (`POST https://api.brevo.com/v3/smtp/email`) via `BREVO_API_KEY`.
- Fallback transport: SMTP STARTTLS when `BREVO_API_KEY` is unset and `SMTP_ENABLED=1` + `SMTP_HOST` are set.
- Local outbox fallback: only when neither Brevo API nor SMTP is configured.
- Test-order license deliveries (`is_test=True`) DO send via real transport when configured while staying tagged `is_test=1`.
- Strict secret-free logging: logs queue_id, step, recipient_domain, channel, http_status/exc_type — NEVER logs keys/passwords/body.
"""
import json
import os
import re
import smtplib
import sqlite3
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage

BREVO_API_URL = "https://api.brevo.com/v3/smtp/email"
DEFAULT_SENDER_EMAIL = "oriesmith152@gmail.com"
DEFAULT_SENDER_NAME = "MCPGuard"

TEMPLATES = {
    "en": {
        "email_1": (
            "Your MCPGuard report for {repo_name} is ready",
            "Hi,\n\nYour full MCPGuard report is ready: {report_url}\n\n"
            "It includes the line-by-line Security findings, Capability disclosures, per-tool schema token cost, "
            "and the fixes worth doing first. Remember that Capability means \"this permission exists,\" not \"this tool is malicious,\" "
            "and static analysis cannot prove runtime safety.\n\n"
            "Want to measure your full MCP config's monthly schema token overhead right in your browser (100% local, zero upload)? "
            "Try the free MCP Token Bill Checker: {token_check_url}\n\n"
            "If you install MCP servers or skills regularly, Pro adds cross-agent batch scanning and a local Rug-Pull baseline "
            "that alerts you when an installed tool silently changes. The 72-hour early-bird price is $29 instead of $39 until "
            "{early_bird_deadline}: {checkout_url}\n\n"
            "Found a false positive? Reply with the public repository link. Those cases help improve the rules more than praise does.\n\n— MCPGuard",
        ),
        "email_2": (
            "The MCP risk a one-time scan cannot catch",
            "Hi,\n\nA scan tells you what an MCP server or skill contains today. It does not tell you whether that same tool silently changes next week.\n\n"
            "That is the gap MCPGuard Pro is built for: it stores a local SQLite baseline and alerts you when installed content drifts from the version you reviewed. "
            "It also batch-scans across agents and exports the full report, while license verification stays offline.\n\n"
            "The early-bird price is still $29, but it returns to $39 in 24 hours, at {early_bird_deadline}: {checkout_url}\n\n"
            "If the free CLI already covers your workflow, keep using it. Pro only makes sense when repeated checks and silent changes become your problem.\n\n— MCPGuard",
        ),
        "email_3": (
            "Quick question: what stopped you?",
            "Hi, I noticed you requested an MCPGuard report but did not buy Pro. "
            "What was the main reason: price, missing feature, trust, or simply no need? "
            "A one-line reply is enough, and it will directly shape what I fix next.",
        ),
    },
    "zh": {
        "email_1": (
            "你的 MCPGuard 完整报告已生成：{repo_name}",
            "你好，\n\n你的 MCPGuard 完整报告已经生成：{report_url}\n\n"
            "报告包含逐行 Security 问题、Capability 权限披露、每个工具的 Schema Token 成本，以及建议优先修复的项目。"
            "请注意，Capability 只表示“这项权限存在”，不等于“这个工具是恶意的”；静态扫描也不能证明运行时绝对安全。\n\n"
            "想免费算清你整份 MCP 配置每轮占多少 Schema Token 与月度浪费清单？可直接使用纯浏览器本地算分的 Token 账单体检（零上传）：{token_check_url}\n\n"
            "如果你经常安装 MCP Server 或 Skill，Pro 可以提供跨 Agent 批量扫描，并通过本地 Rug-Pull 基线在已安装工具被静默修改时发出告警。"
            "72 小时早鸟价为 ¥99（正式价 ¥149），截止时间为 {early_bird_deadline}：{checkout_url}\n\n"
            "如果发现误报，直接回复公开仓库链接即可。真实误报案例比夸奖更能帮助我改进规则。\n\n— MCPGuard",
        ),
        "email_2": (
            "一次扫描抓不到的 MCP 风险",
            "你好，\n\n一次扫描只能告诉你：这个 MCP Server 或 Skill 今天包含什么。它无法告诉你，同一个工具下周会不会被静默修改。\n\n"
            "这正是 MCPGuard Pro 要补的缺口：它在本地保存 SQLite 基线，当已安装内容偏离你审查过的版本时发出告警。"
            "同时，它支持跨 Agent 批量扫描和完整报告导出，授权验证也完全离线。\n\n"
            "早鸟价 ¥99 还剩 24 小时，将于 {early_bird_deadline} 恢复为正式价 ¥149：{checkout_url}\n\n"
            "如果免费 CLI 已经满足你的工作流，继续用免费版就好。只有当重复检查和静默篡改开始成为问题时，Pro 才值得购买。\n\n— MCPGuard",
        ),
        "email_3": (
            "一个问题：你为什么没有购买？",
            "你好，我看到你获取了 MCPGuard 报告，但没有购买 Pro。主要原因是什么：价格、缺功能、不信任，还是根本不需要？"
            "回复一句话就够了，它会直接决定我下一步优先修什么。",
        ),
    },
}

_REDACT_PAT = re.compile(r"(MCPG-(?:PRO|TEAM)-[A-Za-z0-9_.\-]+|xkeysib-[A-Za-z0-9\-]+|xsmtpsib-[A-Za-z0-9\-]+|whsec_[A-Za-z0-9+/=]+)")


def _recipient_domain(email: str) -> str:
    em = (email or "").strip().lower()
    return em.split("@", 1)[1] if "@" in em else "unknown"


def _sanitize_err(exc: Exception) -> str:
    cls = type(exc).__name__
    if isinstance(exc, urllib.error.HTTPError):
        return f"HTTPError:{exc.code}"
    msg = _REDACT_PAT.sub("[REDACTED]", str(exc))[:140]
    return f"{cls}: {msg}" if msg else cls


def _log_mail_event(db_path: str, qid: int, step: str, email: str, channel: str, outcome: str, detail: str, is_test: bool):
    """Structured app log — strictly excludes license keys, API keys, SMTP passwords, and email body."""
    ts = datetime.now(timezone.utc).isoformat()
    domain = _recipient_domain(email)
    safe_detail = _REDACT_PAT.sub("[REDACTED]", str(detail))[:120]
    line = (
        f"[MAIL] ts={ts} queue_id={qid} step={step} domain={domain} "
        f"channel={channel} outcome={outcome} detail={safe_detail} is_test={int(bool(is_test))}"
    )
    print(line, flush=True)
    if outcome == "failed":
        try:
            err_log = os.path.join(os.path.dirname(os.path.abspath(db_path)), "errors.log")
            with open(err_log, "a", encoding="utf-8") as f:
                f.write(line + "\n")
        except Exception:
            pass


def _send_via_brevo_api(api_key: str, sender_email: str, to_email: str, subject: str, text_body: str, timeout: int = 10) -> int:
    payload = json.dumps({
        "sender": {"name": DEFAULT_SENDER_NAME, "email": sender_email},
        "to": [{"email": to_email}],
        "subject": subject,
        "textContent": text_body,
    }).encode("utf-8")
    req = urllib.request.Request(
        BREVO_API_URL,
        data=payload,
        headers={
            "api-key": api_key,
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": "MCPGuard/2.3",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return int(getattr(resp, "status", 201))


def _send_via_smtp(sender_email: str, to_email: str, subject: str, text_body: str, timeout: int = 10) -> str:
    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = f"{DEFAULT_SENDER_NAME} <{sender_email}>"
    msg["To"] = to_email
    msg.set_content(text_body)
    host = os.environ["SMTP_HOST"]
    port = int(os.environ.get("SMTP_PORT", "587"))
    with smtplib.SMTP(host, port, timeout=timeout) as s:
        s.starttls()
        if os.environ.get("SMTP_USER"):
            s.login(os.environ["SMTP_USER"], os.environ.get("SMTP_PASS", ""))
        s.send_message(msg)
    return f"SMTP_OK:{port}"


class EmailSequenceManager:
    def __init__(self, db_path, outbox_dir=None):
        self.db_path = db_path
        self.outbox_dir = outbox_dir or os.path.join(os.path.dirname(os.path.abspath(db_path)), "email_outbox")
        os.makedirs(self.outbox_dir, exist_ok=True)
        with sqlite3.connect(self.db_path) as c:
            c.execute("""
                CREATE TABLE IF NOT EXISTS email_queue (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    email TEXT NOT NULL,
                    lang TEXT NOT NULL,
                    step TEXT NOT NULL,
                    subject TEXT NOT NULL,
                    body TEXT NOT NULL,
                    send_after TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'queued',
                    only_if_unpaid INTEGER NOT NULL DEFAULT 0,
                    is_test INTEGER NOT NULL DEFAULT 0,
                    retry_count INTEGER NOT NULL DEFAULT 0,
                    error_msg TEXT DEFAULT '',
                    sent_at TEXT DEFAULT ''
                )
            """)
            c.execute("""
                CREATE TABLE IF NOT EXISTS paid_emails (
                    email TEXT PRIMARY KEY,
                    tier TEXT NOT NULL,
                    is_test INTEGER NOT NULL DEFAULT 0,
                    paid_at TEXT NOT NULL
                )
            """)
            try:
                c.execute("ALTER TABLE email_queue ADD COLUMN retry_count INTEGER NOT NULL DEFAULT 0")
            except Exception:
                pass

    def enqueue_sequence(self, email, repo_name, report_url, checkout_url, deadline, lang="en", is_test=False, token_check_url=None):
        lang = "zh" if lang == "zh" else "en"
        now = datetime.now(timezone.utc)
        ctx = {
            "repo_name": repo_name,
            "report_url": report_url,
            "checkout_url": checkout_url,
            "early_bird_deadline": deadline,
            "token_check_url": token_check_url or "https://mcpguard-production-1e3e7264.up.railway.app/token-check?utm_source=email_report",
        }
        plan = [
            ("email_1", now, 0),
            ("email_2", now + timedelta(hours=48), 1),
            ("email_3", now + timedelta(days=5), 1),
        ]
        ids = []
        with sqlite3.connect(self.db_path) as c:
            for step, sched, only_unpaid in plan:
                subj_t, body_t = TEMPLATES[lang][step]
                cur = c.execute(
                    """INSERT INTO email_queue (email, lang, step, subject, body, send_after, status, only_if_unpaid, is_test)
                       VALUES (?, ?, ?, ?, ?, ?, 'queued', ?, ?)""",
                    (email.strip().lower(), lang, step, subj_t.format(**ctx), body_t.format(**ctx), sched.isoformat(), only_unpaid, int(bool(is_test))),
                )
                ids.append(cur.lastrowid)
        res = self.process_due(force_smtp_fail=False)
        return {"queued_ids": ids, "immediate_dispatch": res}

    def enqueue_license_delivery(self, email, tier, license_key, support_email=DEFAULT_SENDER_EMAIL, is_test=False):
        """Queue and immediately dispatch Ed25519 Pro/Team license delivery email (including test orders)."""
        now = datetime.now(timezone.utc).isoformat()
        subj = f"Your MCPGuard {tier} License Key"
        body = (
            f"Thank you for purchasing MCPGuard {tier}.\n\n"
            f"Your offline Ed25519 license key:\n{license_key}\n\n"
            "How to activate offline:\n"
            "1. Install the open-source CLI: pipx install mcpguard-cli\n"
            f"2. Activate offline: mcpguard license --activate {license_key}\n\n"
            "License verification runs 100% offline using MCPGuard's embedded public key and contains no personal data.\n"
            f"7-day full refund policy & support: {support_email}\n\n— MCPGuard"
        )
        with sqlite3.connect(self.db_path) as c:
            cur = c.execute(
                """INSERT INTO email_queue (email, lang, step, subject, body, send_after, status, only_if_unpaid, is_test)
                   VALUES (?, 'en', 'license_delivery', ?, ?, ?, 'queued', 0, ?)""",
                (email.strip().lower(), subj, body, now, int(bool(is_test))),
            )
            qid = cur.lastrowid
        res = self.process_due(force_smtp_fail=False)
        return {"queued_id": qid, "dispatch": res}

    def mark_paid(self, email, tier="PRO", is_test=False):
        em = email.strip().lower()
        now = datetime.now(timezone.utc).isoformat()
        with sqlite3.connect(self.db_path) as c:
            c.execute("INSERT OR REPLACE INTO paid_emails (email, tier, is_test, paid_at) VALUES (?, ?, ?, ?)", (em, tier, int(bool(is_test)), now))
            c.execute("UPDATE email_queue SET status='cancelled_paid' WHERE email=? AND only_if_unpaid=1 AND status='queued'", (em,))

    def retry_failed(self, queue_id=None):
        """Re-queue failed deliveries (specific queue_id or all failed rows) and attempt immediate send."""
        now_iso = datetime.now(timezone.utc).isoformat()
        with sqlite3.connect(self.db_path) as c:
            if queue_id is not None:
                c.execute(
                    "UPDATE email_queue SET status='queued', send_after=?, retry_count=retry_count+1 WHERE id=? AND status='failed'",
                    (now_iso, int(queue_id)),
                )
            else:
                c.execute(
                    "UPDATE email_queue SET status='queued', send_after=?, retry_count=retry_count+1 WHERE status='failed'",
                    (now_iso,),
                )
        return self.process_due(now_iso=now_iso)

    def list_queue_summary(self, limit=50):
        """Safe admin overview (never exposes email body or license keys)."""
        with sqlite3.connect(self.db_path) as c:
            rows = c.execute(
                "SELECT id, step, email, status, retry_count, error_msg, is_test, sent_at FROM email_queue ORDER BY id DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [
            {
                "id": r[0], "step": r[1], "recipient_domain": _recipient_domain(r[2]),
                "status": r[3], "retry_count": r[4], "error_msg": r[5],
                "is_test": bool(r[6]), "sent_at": r[7],
            }
            for r in rows
        ]

    def send_sequence_self_test(
        self,
        to_email: str,
        repo_name: str = "oriesmith152-ops/mcpguard",
        report_url: str = "https://mcpguard-production-1e3e7264.up.railway.app/report/ea3281f7ea981fe2",
        checkout_url: str = "https://afdian.com/item/fadbabc8028711f28415525400c8052f",
        deadline: str = "72h-early-bird",
        lang: str = "zh",
        token_check_url: str = "https://mcpguard-production-1e3e7264.up.railway.app/token-check?utm_source=email_report",
    ) -> dict:
        """Send all 3 sequence emails (report, +48h, day5) immediately via Brevo API for production verification.
        Tagged is_test=1 and never writes to email_leads or utm_events (zero pollution of real metrics).
        """
        lang = "zh" if lang == "zh" else "en"
        now_iso = datetime.now(timezone.utc).isoformat()
        ctx = {
            "repo_name": repo_name,
            "report_url": report_url,
            "checkout_url": checkout_url,
            "early_bird_deadline": deadline,
            "token_check_url": token_check_url,
        }
        steps = [
            ("email_1", "[SELF-TEST 1/3 Report] "),
            ("email_2", "[SELF-TEST 2/3 +48h] "),
            ("email_3", "[SELF-TEST 3/3 Day5] "),
        ]
        qids = []
        with sqlite3.connect(self.db_path) as c:
            for step, prefix in steps:
                subj_t, body_t = TEMPLATES[lang][step]
                cur = c.execute(
                    """INSERT INTO email_queue (email, lang, step, subject, body, send_after, status, only_if_unpaid, is_test)
                       VALUES (?, ?, ?, ?, ?, ?, 'queued', 0, 1)""",
                    (to_email.strip().lower(), lang, step, prefix + subj_t.format(**ctx), body_t.format(**ctx), now_iso),
                )
                qids.append(cur.lastrowid)

        dispatch = self.process_due(now_iso=now_iso, force_real_transport=True, only_ids=qids)
        with sqlite3.connect(self.db_path) as c:
            placeholders = ",".join("?" for _ in qids)
            rows = c.execute(
                f"SELECT id, step, status, error_msg, sent_at, is_test FROM email_queue WHERE id IN ({placeholders}) ORDER BY id ASC",
                qids,
            ).fetchall()
        results = [
            {
                "queue_id": r[0], "step": r[1], "status": r[2],
                "error_msg": r[3], "sent_at": r[4], "is_test": bool(r[5]),
            }
            for r in rows
        ]
        return {
            "ok": dispatch["failed"] == 0 and dispatch["dispatched"] == 3,
            "recipient_domain": _recipient_domain(to_email),
            "lang": lang,
            "is_test": True,
            "pollutes_real_data": False,
            "dispatch": dispatch,
            "results": results,
        }

    def process_due(self, now_iso=None, force_smtp_fail=False, force_real_transport=False, only_ids=None):
        now_iso = now_iso or datetime.now(timezone.utc).isoformat()
        brevo_key = os.environ.get("BREVO_API_KEY", "").strip()
        smtp_enabled = os.environ.get("SMTP_ENABLED") == "1" and bool(os.environ.get("SMTP_HOST"))
        sender_email = os.environ.get("SMTP_FROM", "").strip() or DEFAULT_SENDER_EMAIL

        sent = skipped = failed = 0
        with sqlite3.connect(self.db_path) as c:
            if only_ids:
                placeholders = ",".join("?" for _ in only_ids)
                rows = c.execute(
                    f"SELECT id, email, step, subject, body, only_if_unpaid, is_test FROM email_queue WHERE status='queued' AND send_after <= ? AND id IN ({placeholders})",
                    [now_iso, *only_ids],
                ).fetchall()
            else:
                rows = c.execute(
                    "SELECT id, email, step, subject, body, only_if_unpaid, is_test FROM email_queue WHERE status='queued' AND send_after <= ?",
                    (now_iso,),
                ).fetchall()
            for qid, email, step, subj, body, only_unpaid, is_test in rows:
                if only_unpaid:
                    paid = c.execute("SELECT 1 FROM paid_emails WHERE email=?", (email,)).fetchone()
                    if paid:
                        c.execute("UPDATE email_queue SET status='cancelled_paid' WHERE id=?", (qid,))
                        skipped += 1
                        continue

                # Determine transport: Brevo HTTPS API first -> SMTP fallback -> local outbox
                # Note: license_delivery & explicit admin self-tests ALWAYS use real transport when configured
                use_real_transport = (not is_test) or (step == "license_delivery") or bool(force_real_transport)
                if brevo_key and use_real_transport:
                    channel = "brevo_api"
                elif smtp_enabled and use_real_transport:
                    channel = "smtp"
                else:
                    channel = "outbox"

                try:
                    if force_smtp_fail:
                        raise RuntimeError("Simulated mail transport error")
                    if channel == "brevo_api":
                        http_status = _send_via_brevo_api(brevo_key, sender_email, email, subj, body)
                        mode = "sent_brevo_api"
                        _log_mail_event(self.db_path, qid, step, email, channel, "sent", f"HTTP_{http_status}", bool(is_test))
                    elif channel == "smtp":
                        smtp_info = _send_via_smtp(sender_email, email, subj, body)
                        mode = "sent_smtp"
                        _log_mail_event(self.db_path, qid, step, email, channel, "sent", smtp_info, bool(is_test))
                    else:
                        out_file = os.path.join(self.outbox_dir, f"{qid}_{step}_{email.replace('@','_at_')}.json")
                        with open(out_file, "w", encoding="utf-8") as f:
                            json.dump({"id": qid, "to": email, "step": step, "subject": subj, "body": body, "is_test": bool(is_test)}, f, ensure_ascii=False, indent=2)
                        mode = "queued_outbox"
                        _log_mail_event(self.db_path, qid, step, email, channel, "sent", "outbox_saved", bool(is_test))
                    c.execute("UPDATE email_queue SET status=?, error_msg='', sent_at=? WHERE id=?", (mode, now_iso, qid))
                    sent += 1
                except Exception as e:
                    err_str = _sanitize_err(e)
                    c.execute("UPDATE email_queue SET status='failed', error_msg=? WHERE id=?", (err_str, qid))
                    _log_mail_event(self.db_path, qid, step, email, channel, "failed", err_str, bool(is_test))
                    failed += 1
        return {"dispatched": sent, "skipped_paid": skipped, "failed": failed}

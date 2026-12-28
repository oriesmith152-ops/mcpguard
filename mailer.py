#!/usr/bin/env python3
"""MCPGuard Automated 3-Email Sequence Engine (0h Report, +48h Early-Bird, +5d Unpaid-Only).
Safe by default: writes to local SQLite queue & outbox unless SMTP_ENABLED=1 AND SMTP_HOST is set."""
import json
import os
import smtplib
import sqlite3
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage

TEMPLATES = {
    "en": {
        "email_1": (
            "Your MCPGuard report for {repo_name} is ready",
            "Hi,\n\nYour full MCPGuard report is ready: {report_url}\n\n"
            "It includes the line-by-line Security findings, Capability disclosures, per-tool schema token cost, "
            "and the fixes worth doing first. Remember that Capability means \"this permission exists,\" not \"this tool is malicious,\" "
            "and static analysis cannot prove runtime safety.\n\n"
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
            "如果你经常安装 MCP Server 或 Skill，Pro 可以提供跨 Agent 批量扫描，并通过本地 Rug-Pull 基线在已安装工具被静默修改时发出告警。"
            "72 小时早鸟价为 ¥199，截止时间为 {early_bird_deadline}：{checkout_url}\n\n"
            "如果发现误报，直接回复公开仓库链接即可。真实误报案例比夸奖更能帮助我改进规则。\n\n— MCPGuard",
        ),
        "email_2": (
            "一次扫描抓不到的 MCP 风险",
            "你好，\n\n一次扫描只能告诉你：这个 MCP Server 或 Skill 今天包含什么。它无法告诉你，同一个工具下周会不会被静默修改。\n\n"
            "这正是 MCPGuard Pro 要补的缺口：它在本地保存 SQLite 基线，当已安装内容偏离你审查过的版本时发出告警。"
            "同时，它支持跨 Agent 批量扫描和完整报告导出，授权验证也完全离线。\n\n"
            "早鸟价 ¥199 还剩 24 小时，将于 {early_bird_deadline} 恢复为正式价：{checkout_url}\n\n"
            "如果免费 CLI 已经满足你的工作流，继续用免费版就好。只有当重复检查和静默篡改开始成为问题时，Pro 才值得购买。\n\n— MCPGuard",
        ),
        "email_3": (
            "一个问题：你为什么没有购买？",
            "你好，我看到你获取了 MCPGuard 报告，但没有购买 Pro。主要原因是什么：价格、缺功能、不信任，还是根本不需要？"
            "回复一句话就够了，它会直接决定我下一步优先修什么。",
        ),
    },
}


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

    def enqueue_sequence(self, email, repo_name, report_url, checkout_url, deadline, lang="en", is_test=False):
        lang = "zh" if lang == "zh" else "en"
        now = datetime.now(timezone.utc)
        ctx = {
            "repo_name": repo_name,
            "report_url": report_url,
            "checkout_url": checkout_url,
            "early_bird_deadline": deadline,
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
        # Immediately process due email_1 into outbox (or real SMTP only if explicitly enabled)
        res = self.process_due(force_smtp_fail=False)
        return {"queued_ids": ids, "immediate_dispatch": res}

    def enqueue_license_delivery(self, email, tier, license_key, support_email="oriesmith152@gmail.com", is_test=False):
        """Queue and immediately dispatch Ed25519 Pro/Team license delivery email."""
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

    def process_due(self, now_iso=None, force_smtp_fail=False):
        now_iso = now_iso or datetime.now(timezone.utc).isoformat()
        smtp_enabled = os.environ.get("SMTP_ENABLED") == "1" and bool(os.environ.get("SMTP_HOST"))
        sent = skipped = failed = 0
        with sqlite3.connect(self.db_path) as c:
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
                try:
                    if force_smtp_fail:
                        raise RuntimeError("Simulated SMTP connection refused")
                    if smtp_enabled and not is_test:
                        msg = EmailMessage()
                        msg["Subject"] = subj
                        msg["From"] = os.environ.get("SMTP_FROM", os.environ.get("SMTP_USER", "noreply@mcpguard.dev"))
                        msg["To"] = email
                        msg.set_content(body)
                        with smtplib.SMTP(os.environ["SMTP_HOST"], int(os.environ.get("SMTP_PORT", "587")), timeout=10) as s:
                            s.starttls()
                            if os.environ.get("SMTP_USER"):
                                s.login(os.environ["SMTP_USER"], os.environ.get("SMTP_PASS", ""))
                            s.send_message(msg)
                        mode = "sent_smtp"
                    else:
                        # Safe local outbox rendering (never sends externally without SMTP_ENABLED=1)
                        out_file = os.path.join(self.outbox_dir, f"{qid}_{step}_{email.replace('@','_at_')}.json")
                        with open(out_file, "w", encoding="utf-8") as f:
                            json.dump({"id": qid, "to": email, "step": step, "subject": subj, "body": body, "is_test": bool(is_test)}, f, ensure_ascii=False, indent=2)
                        mode = "queued_outbox"
                    c.execute("UPDATE email_queue SET status=?, sent_at=? WHERE id=?", (mode, now_iso, qid))
                    sent += 1
                except Exception as e:
                    c.execute("UPDATE email_queue SET status='failed', error_msg=? WHERE id=?", (str(e)[:200], qid))
                    failed += 1
        return {"dispatched": sent, "skipped_paid": skipped, "failed": failed}

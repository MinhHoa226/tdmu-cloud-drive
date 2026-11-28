import sqlite3
import os
from datetime import datetime, timezone
from app.config import Config


def get_db():
    os.makedirs(os.path.dirname(Config.DB_PATH), exist_ok=True)
    conn = sqlite3.connect(Config.DB_PATH, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA foreign_keys=ON;")
    return conn


def init_db():
    conn = get_db()
    try:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL DEFAULT 'operator',
                totp_secret TEXT,
                mfa_enabled INTEGER NOT NULL DEFAULT 0,
                failed_attempts INTEGER NOT NULL DEFAULT 0,
                locked_until TEXT,
                last_totp_step INTEGER DEFAULT NULL,
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS audit_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                actor TEXT NOT NULL,
                source_ip TEXT NOT NULL,
                target_server TEXT NOT NULL,
                action TEXT NOT NULL,
                target_value TEXT,
                reason TEXT,
                status TEXT NOT NULL,
                detail TEXT
            );
            CREATE TABLE IF NOT EXISTS user_notes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL, UNFORMATTED TEXT, UPDATED_AT TEXT
            );
        """)

        # TV2-06: Backward-compatible MFA migration.
        conn.execute("BEGIN IMMEDIATE")

        columns = {
            row[1]
            for row in conn.execute(
                "PRAGMA table_info(users)"
            ).fetchall()
        }

        if "last_totp_step" not in columns:
            conn.execute(
                "ALTER TABLE users "
                "ADD COLUMN last_totp_step INTEGER DEFAULT NULL"
            )

        conn.commit()
    finally:
        conn.close()


def write_audit(
    source_ip: str,
    target_server: str,
    action: str,
    target_value: str,
    reason: str,
    status: str,
    detail: str,
    actor: str
):
    def clean(value, limit):
        text = str(value if value is not None else "")
        text = "".join(
            c if c.isprintable() else " "
            for c in text
        )
        return text.strip()[:limit]

    source_ip = clean(source_ip, 64) or "unknown"
    target_server = clean(target_server, 64) or "unknown"
    action = clean(action, 64) or "unknown"
    target_value = clean(target_value, 256)
    reason = clean(reason, 250)
    status = clean(status, 16).upper()
    detail = clean(detail, 500)
    actor = clean(actor, 128) or "unknown"

    if status not in ("SUCCESS", "FAILED", "DENIED"):
        raise ValueError("Invalid audit status")

    ts = datetime.now(timezone.utc).astimezone().isoformat(
        timespec="seconds"
    )

    conn = get_db()

    try:
        if status == "DENIED":
            conn.execute("BEGIN IMMEDIATE")

            previous = conn.execute(
                """
                SELECT id FROM audit_logs
                WHERE actor = ?
                  AND source_ip = ?
                  AND action = ?
                  AND target_value = ?
                  AND status = 'DENIED'
                  AND julianday(timestamp) >=
                      julianday('now', '-60 seconds')
                ORDER BY id DESC LIMIT 1
                """,
                (actor, source_ip, action, target_value)
            ).fetchone()

            if previous:
                conn.commit()
                return

        conn.execute(
            """
            INSERT INTO audit_logs (
                timestamp, actor, source_ip,
                target_server, action, target_value,
                reason, status, detail
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                ts, actor, source_ip, target_server,
                action, target_value, reason, status,
                detail
            )
        )

        conn.commit()

    finally:
        conn.close()

def get_audit_logs(limit: int = 100) -> list:
    conn = get_db()
    try:
        cur = conn.execute("SELECT * FROM audit_logs ORDER BY id DESC LIMIT ?", (limit,))
        return [dict(r) for r in cur.fetchall()]
    finally:
        conn.close()

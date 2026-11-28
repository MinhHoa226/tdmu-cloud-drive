import pyotp
import secrets
import re
from datetime import datetime, timedelta, timezone
from werkzeug.security import generate_password_hash, check_password_hash
from app.db import get_db

MAX_FAILED_ATTEMPTS = 5
LOCKOUT_MINUTES = 15

def _now_utc():
    return datetime.now(timezone.utc)

def get_user(username: str):
    conn = get_db()
    try:
        row = conn.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()

def create_or_reset_admin(username: str, password: str, role: str = "admin") -> dict:
    pw = generate_password_hash(password)
    conn = get_db()
    try:
        if conn.execute("SELECT id FROM users WHERE username = ?", (username,)).fetchone():
            conn.execute("UPDATE users SET password_hash=?, failed_attempts=0, locked_until=NULL WHERE username=?", (pw, username))
        else:
            conn.execute("INSERT INTO users (username, password_hash, role, totp_secret, mfa_enabled, created_at) VALUES (?,?,?,?,0,?)", (username, pw, role, pyotp.random_base32(), _now_utc().isoformat()))
        conn.commit()
    finally:
        conn.close()
    return get_user(username)

def _match_totp_step(secret, code, now, last_step=None):
    code = (code or "").strip().replace(" ", "")

    if not secret or not re.fullmatch(r"[0-9]{6}", code):
        return None

    totp = pyotp.TOTP(secret)
    current = int(now.timestamp()) // totp.interval

    for step in (current, current - 1, current + 1):
        expected = totp.generate_otp(step)

        if secrets.compare_digest(expected, code):
            if last_step is None or step > last_step:
                return step

    return None


def _account_locked(conn, user, now):
    until = user.get("locked_until")

    if not until:
        return False

    if datetime.fromisoformat(until) > now:
        return True

    conn.execute(
        """UPDATE users
           SET failed_attempts=0, locked_until=NULL
           WHERE id=?""",
        (user["id"],)
    )

    user["failed_attempts"] = 0
    user["locked_until"] = None

    return False


def _record_failure(conn, user, now):
    failed = int(user["failed_attempts"]) + 1

    locked = (
        (now + timedelta(minutes=LOCKOUT_MINUTES)).isoformat()
        if failed >= MAX_FAILED_ATTEMPTS
        else None
    )

    conn.execute(
        """UPDATE users
           SET failed_attempts=?, locked_until=?
           WHERE id=?""",
        (failed, locked, user["id"])
    )

    conn.commit()


def toggle_mfa(username: str, enabled: bool, code: str = "") -> tuple:
    if type(enabled) is not bool:
        return False, "Invalid MFA state"

    conn = get_db()

    try:
        conn.execute("BEGIN IMMEDIATE")

        row = conn.execute(
            "SELECT * FROM users WHERE username=?",
            (username,)
        ).fetchone()

        if not row:
            return False, "User not found"

        user = dict(row)
        now = _now_utc()

        if _account_locked(conn, user, now):
            return False, "Account temporarily locked"

        current = bool(user["mfa_enabled"])

        if current == enabled:
            conn.commit()
            return False, "MFA is already in the requested state"

        step = _match_totp_step(
            user["totp_secret"],
            code,
            now,
            user.get("last_totp_step")
        )

        if step is None:
            _record_failure(conn, user, now)
            return False, "Invalid, expired or already used MFA code"

        if enabled:
            conn.execute(
                """UPDATE users
                   SET mfa_enabled=1,
                       last_totp_step=?,
                       failed_attempts=0,
                       locked_until=NULL
                   WHERE id=?""",
                (step, user["id"])
            )
        else:
            conn.execute(
                """UPDATE users
                   SET mfa_enabled=0,
                       totp_secret=?,
                       last_totp_step=NULL,
                       failed_attempts=0,
                       locked_until=NULL
                   WHERE id=?""",
                (pyotp.random_base32(), user["id"])
            )

        conn.commit()

        return True, "MFA enabled" if enabled else "MFA disabled"

    finally:
        conn.close()


def verify_login(username: str, password: str, otp_code: str = "") -> tuple:
    conn = get_db()

    try:
        conn.execute("BEGIN IMMEDIATE")

        row = conn.execute(
            "SELECT * FROM users WHERE username=?",
            (username,)
        ).fetchone()

        if not row:
            return False, "Invalid username or password", None

        user = dict(row)
        now = _now_utc()

        if _account_locked(conn, user, now):
            return False, "Account temporarily locked", None

        if not check_password_hash(user["password_hash"], password):
            _record_failure(conn, user, now)
            return False, "Invalid username or password", None

        step = user.get("last_totp_step")

        if int(user["mfa_enabled"]) == 1:
            clean = (otp_code or "").strip().replace(" ", "")

            if not clean:
                conn.commit()
                return False, "MFA_REQUIRED", None

            step = _match_totp_step(
                user["totp_secret"],
                clean,
                now,
                user.get("last_totp_step")
            )

            if step is None:
                _record_failure(conn, user, now)
                return False, "Invalid, expired or already used MFA code", None

        conn.execute(
            """UPDATE users
               SET failed_attempts=0,
                   locked_until=NULL,
                   last_totp_step=?
               WHERE id=?""",
            (step, user["id"])
        )

        conn.commit()

        return True, "OK", user

    finally:
        conn.close()

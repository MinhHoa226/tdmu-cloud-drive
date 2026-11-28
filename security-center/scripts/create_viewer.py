#!/usr/bin/env python3

import getpass
import os
import re
import sys
import warnings
import sqlite3
from pathlib import Path
from datetime import datetime, timezone

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE))

import pyotp

from werkzeug.security import generate_password_hash
from app.db import get_db


def main():

    if os.geteuid() == 0:
        raise SystemExit(
            "Run this script as secui, not root."
        )

    if not sys.stdin.isatty():
        raise SystemExit(
            "Interactive terminal required."
        )

    warnings.simplefilter(
        "error", getpass.GetPassWarning
    )

    username = input(
        "Viewer username: "
    ).strip().lower()

    if not re.fullmatch(
        r"[a-z][a-z0-9_-]{2,31}", username
    ):
        raise SystemExit(
            "Invalid username format."
        )

    if username == "admin":
        raise SystemExit(
            "Reserved username."
        )

    conn = get_db()

    try:
        existing = conn.execute(
            "SELECT id FROM users WHERE username = ?",
            (username,)
        ).fetchone()

        if existing:
            raise SystemExit(
                "Username already exists. No changes made."
            )

    finally:
        conn.close()

    password = getpass.getpass(
        "Viewer password: "
    )

    confirm = getpass.getpass(
        "Confirm password: "
    )

    if password != confirm:
        raise SystemExit(
            "Passwords do not match."
        )

    if not 12 <= len(password) <= 128:
        raise SystemExit(
            "Password must contain 12-128 characters."
        )

    password_hash = generate_password_hash(password)
    totp_secret = pyotp.random_base32()

    del password
    del confirm

    created_at = datetime.now(
        timezone.utc
    ).isoformat()

    conn = get_db()

    try:
        conn.execute("BEGIN IMMEDIATE")

        conn.execute("""
            INSERT INTO users (
                username,
                password_hash,
                role,
                totp_secret,
                mfa_enabled,
                failed_attempts,
                locked_until,
                created_at,
                last_totp_step
            )
            VALUES (?, ?, 'viewer', ?, 0, 0, NULL, ?, NULL)
        """, (
            username,
            password_hash,
            totp_secret,
            created_at
        ))

        conn.commit()

    except sqlite3.IntegrityError:
        conn.rollback()

        raise SystemExit(
            "Account creation rejected. No changes made."
        )

    finally:
        conn.close()

    print()
    print("VIEWER ACCOUNT CREATED")
    print("Username:", username)
    print("Role: viewer")
    print("MFA: Not enrolled")
    print("Failed attempts: 0")


if __name__ == "__main__":
    main()

import getpass
from app.db import init_db
from app.services.auth import create_or_reset_admin

init_db()
u = input("Admin username [admin]: ").strip() or "admin"
p = getpass.getpass("Admin password (min 10 chars): ").strip()
if len(p) < 10:
    raise SystemExit("Password must be at least 10 characters")
info = create_or_reset_admin(u, p)
print(f"OK! User '{info['username']}' saved. TOTP Secret (for Google Authenticator): {info['totp_secret']}")

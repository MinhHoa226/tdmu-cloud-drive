import os


def load_env_file(path: str):
    if not os.path.isfile(path):
        return
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip())


load_env_file(os.environ.get("SECUI_ENV_FILE", "/var/lib/secui/data/.env"))


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "")
    DATA_DIR = os.environ.get("DATA_DIR", "/var/lib/secui/data")
    DB_PATH = os.environ.get("DB_PATH", "/var/lib/secui/data/secui.db")
    OPS_WRAPPER = os.environ.get("OPS_WRAPPER", "/usr/local/sbin/secui-ops-wrapper.py")
    APP_HOST = os.environ.get("APP_HOST", "10.10.20.10")
    APP_USER = os.environ.get("APP_USER", "secui")
    SSH_KEY_PATH = os.environ.get("SSH_KEY_PATH", "/var/lib/secui/.ssh/id_ed25519")
    SSH_KNOWN_HOSTS = os.environ.get("SSH_KNOWN_HOSTS", "/var/lib/secui/.ssh/known_hosts")
    SESSION_TIMEOUT_MINUTES = int(os.environ.get("SESSION_TIMEOUT_MINUTES", "30"))

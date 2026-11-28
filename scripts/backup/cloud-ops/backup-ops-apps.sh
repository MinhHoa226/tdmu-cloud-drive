#!/bin/bash
set -euo pipefail
umask 077

test "$(hostname)" = "cloud-ops"

export PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin

BASE=/opt/cloud/backups/ops-apps-daily
STAMP=$(date +%Y%m%d-%H%M%S)

DIR="$BASE/$STAMP"
TMP="$BASE/.partial-$STAMP"

install -d -m 700 "$BASE"

exec 9>/run/lock/ops-apps-backup.lock

if ! flock -n 9; then
    echo "Another backup is already running"
    exit 1
fi

test ! -e "$DIR"
mkdir -m 700 "$TMP"

export BACKUP_DIR="$TMP"

echo "[$(date -Is)] OPS backup started"

/usr/bin/python3 - <<'PY'
import sqlite3
import os
from pathlib import Path

directory = Path(os.environ["BACKUP_DIR"])

databases = [
    (
        "Security Center",
        "/var/lib/secui/data/secui.db",
        "secui.db"
    ),
    (
        "Uptime Kuma",
        "/opt/cloud/uptime-kuma/data/kuma.db",
        "kuma.db"
    )
]

for name, source, filename in databases:
    src = sqlite3.connect(
        f"file:{source}?mode=ro",
        uri=True,
        timeout=10
    )

    dst = sqlite3.connect(directory / filename)

    try:
        src.backup(dst)

        result = dst.execute(
            "PRAGMA integrity_check"
        ).fetchone()[0]

        if result != "ok":
            raise RuntimeError(f"{name}: integrity failure")

        print(f"PASS | {name} | integrity_check={result}")

    finally:
        dst.close()
        src.close()
PY

cp /opt/cloud/uptime-kuma/compose.yaml \
"$TMP/kuma-compose.yaml"

cd "$TMP"

sha256sum \
secui.db \
kuma.db \
kuma-compose.yaml \
> SHA256SUMS

sha256sum -c SHA256SUMS

chmod 600 "$TMP"/*

cd "$BASE"

mv "$TMP" "$DIR"

echo "[$(date -Is)] OPS backup completed"

echo "BACKUP DIRECTORY: $DIR"

du -sh "$DIR"

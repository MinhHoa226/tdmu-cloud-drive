#!/bin/bash
set -euo pipefail
umask 077

test "$(hostname)" = "cloud-app"

export PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin

BACKUP_DIR="/opt/cloud/backups/nextcloud-db"
STAMP=$(date +%Y%m%d-%H%M%S)
FILE="$BACKUP_DIR/nextcloud-db-$STAMP.sql.gz"

install -d -m 700 "$BACKUP_DIR"

exec 9>/run/lock/nextcloud-db-backup.lock

if ! flock -n 9; then
    echo "Another backup is already running"
    exit 1
fi

test ! -e "$FILE"

trap 'rm -f "$FILE.tmp" "$FILE.sha256.tmp"' EXIT

echo "[$(date -Is)] Backup started"

cd /opt/cloud/nextcloud

docker compose exec -T db sh -c '
export MYSQL_PWD="$MARIADB_ROOT_PASSWORD"

exec mariadb-dump \
    -u root \
    --single-transaction \
    --quick \
    --routines \
    --triggers \
    --events \
    "$MARIADB_DATABASE"
' | gzip -c > "$FILE.tmp"

gzip -t "$FILE.tmp"

mv "$FILE.tmp" "$FILE"

cd "$BACKUP_DIR"

NAME=$(basename "$FILE")

sha256sum "$NAME" > "$FILE.sha256.tmp"

mv "$FILE.sha256.tmp" "$FILE.sha256"

sha256sum -c "$FILE.sha256"

echo "[$(date -Is)] Backup completed: $FILE"

echo "Backup size: $(du -h "$FILE" | cut -f1)"

echo "Retention is managed separately after verification"

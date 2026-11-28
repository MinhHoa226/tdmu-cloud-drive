#!/bin/bash
set -euo pipefail
umask 077

test "$(hostname)" = "cloud-app"

ID="TV2-09-FULL-20261128-02"
DIR="/opt/cloud/backups/tv2-09/full/$ID"
VOL="/var/lib/docker/volumes/nextcloud_nextcloud_data/_data"

cd /opt/cloud/nextcloud

exec 9>/run/lock/nextcloud-db-backup.lock
flock -n 9

test ! -e "$DIR"
install -d -m 700 "$DIR"

printf '%s\n' "$ID" > "$DIR/BACKUP_ID"
hostname > "$DIR/HOSTNAME"
date -Is > "$DIR/BACKUP_STARTED_AT"

recover_app() {
    echo "Backup interrupted. Attempting recovery..."

    docker compose start app || return 1

    for i in $(seq 1 60); do
        if docker exec -u www-data nextcloud-app-1 \
            php occ maintenance:mode --off; then

            docker compose start cron
            return $?
        fi
        sleep 2
    done

    echo "MANUAL RECOVERY REQUIRED" >&2
    return 1
}

trap 'rc=$?; if [ "$rc" -ne 0 ]; then recover_app || true; fi' EXIT

echo "=== ENABLE MAINTENANCE ==="

docker exec -u www-data nextcloud-app-1 \
php occ maintenance:mode --on

echo "=== STOP WRITERS ==="

docker compose stop -t 15 cron
docker compose stop -t 30 app

for name in nextcloud-app-1 nextcloud-cron-1
do
    test "$(docker inspect -f '{{.State.Running}}' "$name")" = false
done

echo "=== DATABASE BACKUP ==="

docker exec nextcloud-db-1 sh -c '
export MYSQL_PWD="$MARIADB_ROOT_PASSWORD"
exec mariadb-dump \
-u root \
--single-transaction \
--quick \
--routines \
--triggers \
--events \
"$MARIADB_DATABASE"
' </dev/null | gzip -c > "$DIR/database.sql.gz.tmp"

gzip -t "$DIR/database.sql.gz.tmp"

zcat "$DIR/database.sql.gz.tmp" |
grep -E '^-- Dump completed on '

mv "$DIR/database.sql.gz.tmp" "$DIR/database.sql.gz"

echo "DATABASE BACKUP: PASS"

echo "=== APPLICATION BACKUP ==="

tar --numeric-owner -czf \
"$DIR/nextcloud-html.tar.gz" \
-C "$VOL" .

echo "APPLICATION BACKUP: PASS"

echo "=== CONFIGURATION BACKUP ==="

tar -czf "$DIR/nextcloud-config.tar.gz" \
-C "$VOL" config

tar -czf "$DIR/nextcloud-compose.tar.gz" \
-C /opt/cloud/nextcloud compose.yaml .env

tar -czf "$DIR/app-security-wrapper.tar.gz" \
-C / \
usr/local/sbin/secui-app-wrapper.py \
opt/cloud/secui-monitor/infra_monitor.py

tar -czf "$DIR/backup-config.tar.gz" \
-C / \
opt/cloud/scripts/backup-nextcloud-db.sh \
etc/cron.d/nextcloud-db-backup

echo "=== IMAGE INFORMATION ==="

for name in nextcloud-app-1 nextcloud-db-1 nextcloud-redis-1 nextcloud-cron-1
do
    docker inspect "$name" \
    --format '{{.Name}} Image={{.Config.Image}} ImageID={{.Image}}'
done > "$DIR/image-info.txt"

date -Is > "$DIR/BACKUP_FINISHED_AT"

echo "=== ARCHIVE VERIFICATION ==="

for file in "$DIR"/*.tar.gz "$DIR/database.sql.gz"
do
    gzip -t "$file"
    echo "PASS | $(basename "$file")"
done

echo "=== SHA256 VERIFICATION ==="

cd "$DIR"

sha256sum \
BACKUP_ID \
HOSTNAME \
BACKUP_STARTED_AT \
BACKUP_FINISHED_AT \
database.sql.gz \
nextcloud-html.tar.gz \
nextcloud-config.tar.gz \
nextcloud-compose.tar.gz \
app-security-wrapper.tar.gz \
backup-config.tar.gz \
image-info.txt \
> SHA256SUMS

sha256sum -c SHA256SUMS

chmod 600 "$DIR"/*

du -sh "$DIR"

trap - EXIT

echo "====================================="
echo "APP FULL BACKUP COMPLETED"
echo "NEXTCLOUD REMAINS STOPPED"
echo "CONTINUE GARAGE BACKUP ON CLOUD-OPS"
echo "====================================="

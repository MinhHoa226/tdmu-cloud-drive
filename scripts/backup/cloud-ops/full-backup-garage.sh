#!/bin/bash
set -euo pipefail
umask 077

test "$(hostname)" = "cloud-ops"

ID="TV2-09-FULL-20261128-02"
DIR="/opt/cloud/backups/tv2-09/full/$ID"

mountpoint -q /srv/garage

test ! -e "$DIR"
install -d -m 700 "$DIR"

printf '%s\n' "$ID" > "$DIR/BACKUP_ID"
hostname > "$DIR/HOSTNAME"
date -Is > "$DIR/BACKUP_STARTED_AT"

echo "=== GARAGE INFORMATION ==="

docker exec garaged /garage status \
</dev/null > "$DIR/garage-status.txt"

docker exec garaged /garage bucket list \
</dev/null > "$DIR/garage-buckets.txt"

docker inspect garaged \
--format 'Image={{.Config.Image}} ImageID={{.Image}}' \
> "$DIR/image-info.txt"

echo "=== STOP GARAGE ==="

trap 'systemctl start garage-s3 || echo "GARAGE RECOVERY FAILED" >&2' EXIT

systemctl stop garage-s3

test "$(systemctl is-active garage-s3 || true)" = inactive
test "$(docker inspect -f '{{.State.Running}}' garaged)" = false

echo "=== GARAGE STORAGE BACKUP ==="

tar --numeric-owner -czf \
"$DIR/garage-storage.tar.gz" \
-C /srv/garage meta data

echo "=== CONFIGURATION BACKUP ==="

tar -czf "$DIR/garage-config.tar.gz" \
-C /opt/cloud/garage compose.yaml garage.toml

tar -czf "$DIR/garage-service-config.tar.gz" \
-C / \
etc/systemd/system/garage-s3.service \
etc/systemd/system/garage-s3.service.d \
opt/cloud/scripts/wait-tailscale.sh \
opt/cloud/scripts/check-garage-s3.sh

cp /etc/fstab "$DIR/fstab.reference"

date -Is > "$DIR/BACKUP_FINISHED_AT"

echo "=== START GARAGE ==="

systemctl start garage-s3
systemctl is-active --quiet garage-s3

trap - EXIT

CODE=$(curl -sS --max-time 10 \
-o /dev/null -w '%{http_code}' \
http://100.64.0.20:3900/)

test "$CODE" = 403

echo "GARAGE API READY"

echo "=== VERIFY ARCHIVES ==="

for file in "$DIR"/*.tar.gz
do
    gzip -t "$file"
    echo "PASS | $(basename "$file")"
done

cd "$DIR"

sha256sum \
BACKUP_ID \
HOSTNAME \
BACKUP_STARTED_AT \
BACKUP_FINISHED_AT \
garage-status.txt \
garage-buckets.txt \
image-info.txt \
garage-storage.tar.gz \
garage-config.tar.gz \
garage-service-config.tar.gz \
fstab.reference \
> SHA256SUMS

sha256sum -c SHA256SUMS

chmod 600 "$DIR"/*

du -sh "$DIR"

echo "====================================="
echo "OPS GARAGE FULL BACKUP COMPLETED"
echo "GARAGE SERVICE READY"
echo "CONTINUE NEXTCLOUD RECOVERY"
echo "====================================="

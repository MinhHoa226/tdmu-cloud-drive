#!/bin/bash
set -eu

for i in $(seq 1 30); do
    CODE=$(curl -s --connect-timeout 2 --max-time 3 \
        -o /dev/null -w '%{http_code}' \
        http://100.64.0.20:3900/ || true)

    if [ "$CODE" = "403" ]; then
        echo "Garage S3 API ready"
        exit 0
    fi
    sleep 2
done

echo "Garage S3 API not ready" >&2
exit 1

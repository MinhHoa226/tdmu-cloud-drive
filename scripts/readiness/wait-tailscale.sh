#!/bin/bash
set -eu

for i in $(seq 1 60); do
    if ip -4 addr show dev tailscale0 2>/dev/null |
        grep -q '100\.84\.180\.44/'; then
        echo "Tailscale IP ready"
        exit 0
    fi
    sleep 2
done

echo "Tailscale IP not ready" >&2
exit 1

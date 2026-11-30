#!/bin/bash
set -eu
# Wait for an IPv4 address on the local interface; the deployment guide separately
# checks that IP-dependent service configs match the assigned Tailscale address.
for i in $(seq 1 60); do
    if ip -4 -o addr show dev tailscale0 2>/dev/null | grep -q ' inet '; then
        echo "Tailscale IP ready"
        exit 0
    fi
    sleep 2
done
echo "Tailscale IP not ready" >&2
exit 1

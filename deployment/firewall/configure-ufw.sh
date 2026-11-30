#!/bin/bash
set -euo pipefail
# Reference for NEW guests. Default: display commands only. Never resets or enables UFW.
# Review with local console available; use --apply to add rules and set defaults.
usage() { echo "Usage: $0 app|ops [--apply]"; exit 2; }
ROLE=${1:-}; MODE=${2:-}
[[ $# -le 2 && ( "$ROLE" == app || "$ROLE" == ops ) ]] || usage
[[ -z "$MODE" || "$MODE" == --apply ]] || usage
APP_PRIVATE=${APP_PRIVATE:-10.10.20.10}
OPS_PRIVATE=${OPS_PRIVATE:-10.10.20.20}
NAT_IF=${NAT_IF:-eth0}
PRIVATE_IF=${PRIVATE_IF:-eth1}
KUMA_BRIDGE=${KUMA_BRIDGE:-br-c7280ccb25aa}
KUMA_IP=${KUMA_IP:-172.18.0.2}
APP_VPN=${APP_VPN:-}
OPS_VPN=${OPS_VPN:-}
TV1_VPN=${TV1_VPN:-}
valid_ip() { python3 -c 'import ipaddress,sys; ipaddress.IPv4Address(sys.argv[1])' "$1"; }
valid_ip "$APP_PRIVATE"; valid_ip "$OPS_PRIVATE"
if [[ "$ROLE" == ops ]]; then
    valid_ip "$APP_VPN"; valid_ip "$OPS_VPN"; valid_ip "$KUMA_IP"
    [[ -z "$TV1_VPN" ]] || valid_ip "$TV1_VPN"
fi
run() { printf '%q ' ufw "$@"; printf '\n'; if [[ "$MODE" == --apply ]]; then ufw "$@"; fi; }
if [[ "$MODE" == --apply ]]; then
    [[ $EUID -eq 0 ]] || { echo 'Run as root from a recovery-capable console.' >&2; exit 1; }
    command -v ufw >/dev/null
    ip link show tailscale0 >/dev/null
    ip link show "$NAT_IF" >/dev/null
    if [[ "$ROLE" == app ]]; then ip link show "$PRIVATE_IF" >/dev/null; else
        ip link show "$KUMA_BRIDGE" >/dev/null
        ip -4 -o addr show tailscale0 | grep -Fq " $OPS_VPN/"
    fi
fi
# Permit management before setting default policies. Existing rules are preserved.
run allow in on tailscale0 to any port 22 proto tcp
run allow in on "$NAT_IF" to any port 41641 proto udp
if [[ "$ROLE" == app ]]; then
    run allow in on "$PRIVATE_IF" from "$OPS_PRIVATE" to "$APP_PRIVATE" port 22 proto tcp
else
    run allow in on tailscale0 to any port 8443 proto tcp
    run allow in on tailscale0 from "$APP_VPN" to any port 3900 proto tcp
    if [[ -n "$TV1_VPN" ]]; then run allow in on tailscale0 from "$TV1_VPN" to any port 3900 proto tcp; fi
    run allow in on "$KUMA_BRIDGE" from "$KUMA_IP" to "$OPS_VPN" port 8443 proto tcp
    run allow in on "$KUMA_BRIDGE" from "$KUMA_IP" to "$OPS_VPN" port 3900 proto tcp
    run allow in on tailscale0 to "$OPS_VPN" port 8082 proto tcp
fi
run default deny incoming
run default allow outgoing
run default deny routed
echo 'Review all existing rules, Docker/Tailscale filtering and SSH reachability before manually enabling UFW.'

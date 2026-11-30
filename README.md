# TDMU Cloud Drive

A self-hosted cloud storage and security monitoring project for a university Cloud Computing course. Nextcloud uses Garage S3 as primary object storage; MariaDB stores metadata and Redis supports caching and locking. A separate operations VM provides security management, monitoring and backup automation.

## Architecture

| VM | vCPU | RAM | Services |
| --- | ---: | ---: | --- |
| CLOUD-APP | 2 | 3 GiB | Nextcloud 35.0.3, MariaDB 11.4, Redis 7 |
| CLOUD-OPS | 2 | 1.5 GiB | Garage 2.3.0, Flask/Gunicorn Security Center, Nginx, Uptime Kuma 2.5.12 |

Both Ubuntu Server 22.04 LTS guests run on Hyper-V Server 2019 inside VMware on one physical laptop. See [architecture](docs/ARCHITECTURE.md) and [network flow](docs/diagrams/TV1_NETWORK_FLOW.md). The single physical host and single Garage node are not highly available.

## Rebuild from the repository

1. Prepare two fresh VMs, NAT/private networking, Docker Compose and Tailscale.
2. Provision and mount the dedicated Garage data disk; initialize Garage and a restricted S3 bucket/key.
3. Prepare Nextcloud's private environment and primary object storage configuration **before first installation**.
4. Deploy Security Center with dedicated service accounts, restricted wrappers and SSH host verification.
5. Configure firewall rules, Kuma monitoring, Nginx and Cloudflare Tunnel/Access.
6. Install backup timers and startup dependencies, then execute the verification checklist.

Follow the command-by-command [Deployment Guide](docs/DEPLOYMENT_GUIDE.md) and [Rebuild Checklist](docs/REBUILD_CHECKLIST.md). The Compose files and templates are references requiring site-specific values. This is not a one-command installer; a complete fresh rebuild has not been independently executed. Never apply the examples directly to a populated installation.

## Public and private access

| Service | Example hostname | Access |
| --- | --- | --- |
| Cloud Drive | drive.example.com | HTTPS, Nextcloud account |
| Public Status | status.example.com | HTTPS, selected status indicators only |
| Security Center | security.example.com | HTTPS, Cloudflare Access then application authentication/RBAC |
| Administration | Tailscale VPN | SSH and approved internal ports |

These names and VPN IPs are illustrative, not active endpoints. See [Cloudflare deployment](docs/CLOUDFLARE_DEPLOYMENT.md) and [Tailscale policy](deployment/tailscale/README.md).

## Features and evidence

- File upload/download, sharing and user quota configuration.
- Garage primary object storage, infrastructure and S3 metrics.
- Admin/Viewer roles, TOTP, CSRF, Fail2ban operations and audit records.
- Four Kuma monitors and a restricted public status page.
- Persistent daily backup timers, retention, coordinated full backup, component recovery and manual off-host copies.
- Automatic VM startup (OPS before APP) and successful backup catch-up observed on 2026-11-29.
- All three HTTPS services published; selected unauthenticated and blocked-port checks recorded.

## Documentation

- [Deployment guide](docs/DEPLOYMENT_GUIDE.md) / [rebuild checklist](docs/REBUILD_CHECKLIST.md)
- [Hyper-V network](docs/HYPER_V_NETWORK.md) / [TV1 deployment update](docs/TV1_DEPLOYMENT_UPDATE.md)
- [Security](docs/SECURITY.md) / [monitoring](docs/MONITORING.md)
- [Backup and restore](docs/BACKUP_RESTORE.md) / [operations](docs/OPERATIONS_GUIDE.md)
- [Integration tests](docs/INTEGRATION_TEST.md) / [cold boot](docs/COLD_BOOT_TEST.md) / [final security tests](docs/FINAL_SECURITY_TEST.md)
- [Known limitations](docs/KNOWN_LIMITATIONS.md) / [demo](docs/DEMO_GUIDE.md) / [team responsibilities](docs/TEAM_HANDOVER.md)

## Repository and secrets

`deployment/` holds Compose, firewall, network and service references; `scripts/` holds backup, monitoring and readiness code; `security-center/` holds the application; `docs/` holds technical guidance and evidence. Generate new credentials locally and keep them outside the checkout. Never commit actual environment files, S3 credentials, TLS private keys, SSH keys, databases, tokens or backup archives. Example VPN addresses and hostnames must be adapted. Scan both files and Git history before publication.

The operational lab has been validated within the recorded scope. Full disaster recovery, controlled quota overflow, intentional outage notifications and an independent clean rebuild remain separate verification tasks. See [known limitations](docs/KNOWN_LIMITATIONS.md).

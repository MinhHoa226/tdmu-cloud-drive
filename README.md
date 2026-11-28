# TDMU Cloud Drive

A self-hosted cloud storage and security monitoring project
built for a university Cloud Computing course.

## Overview

The project provides a private cloud storage platform using
Nextcloud, Garage S3, MariaDB, Redis, Docker and Hyper-V.

A dedicated operations server provides security management,
infrastructure monitoring, service availability monitoring
and backup automation.

## Main Features

- Cloud file upload, download and internal sharing.
- User groups and storage quotas.
- S3-compatible primary object storage.
- Remote administration through Tailscale.
- Public Cloud Drive access through Cloudflare Tunnel.
- Security Center with Admin and Viewer roles.
- TOTP multi-factor authentication.
- Fail2Ban monitoring and administrative controls.
- Infrastructure and Garage S3 monitoring.
- Security and administrative audit logs.
- Uptime Kuma service monitoring.
- Restricted public status page.
- Automated database backups and retention.
- Component-level restore verification.
- Off-host backup through SSH and SCP.

## Technology Stack

| Component | Technology |
|---|---|
| Virtualization | Hyper-V Server 2019 |
| Operating system | Ubuntu Server 22.04 LTS |
| Cloud storage application | Nextcloud 35.0.3 |
| Object storage | Garage 2.3.0 |
| Database | MariaDB 11.4 |
| Cache | Redis 7 |
| Containers | Docker Compose |
| Security Center | Python, Flask, SQLite, Gunicorn |
| Reverse proxy | Nginx |
| Monitoring | Uptime Kuma 2.5.12 |
| Remote access | Tailscale |
| Public access | Cloudflare Tunnel |
| Backup scheduling | Systemd timers |

## Infrastructure

| VM | vCPU | RAM | Responsibility |
|---|---:|---:|---|
| CLOUD-APP | 2 | 3 GiB | Nextcloud, MariaDB, Redis |
| CLOUD-OPS | 2 | 1.5 GiB | Garage, Security Center, Uptime Kuma |

## Repository Structure

```text
security-center/    Security Center source code
deployment/         Deployment configuration references
scripts/            Backup, monitoring and readiness scripts
docs/               Technical documentation
```

## Documentation

- [Architecture](docs/ARCHITECTURE.md)
- [Deployment Guide](docs/DEPLOYMENT_GUIDE.md)
- [Security](docs/SECURITY.md)
- [Monitoring](docs/MONITORING.md)
- [Backup and Restore](docs/BACKUP_RESTORE.md)
- [Integration Testing](docs/INTEGRATION_TEST.md)
- [Operations Guide](docs/OPERATIONS_GUIDE.md)
- [Known Limitations](docs/KNOWN_LIMITATIONS.md)
- [Demo Guide](docs/DEMO_GUIDE.md)
- [Team Handover](docs/TEAM_HANDOVER.md)

## Security Notice

This repository contains sanitized source code and
configuration references.

Production credentials, databases, private keys, tokens
and backup archives are intentionally excluded.

Example IP addresses, hostnames and domains must be
replaced before deployment.

## Project Status

Core application integration and functional security
testing have been completed.

Full cold boot verification and publication of the
Security Center and Status Page through dedicated
public domains remain pending.

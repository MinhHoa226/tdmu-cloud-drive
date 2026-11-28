# System Architecture

## Virtualization

The system uses two Ubuntu Server 22.04 LTS virtual machines
running on Hyper-V Server 2019.

CLOUD-APP hosts the cloud storage application.
CLOUD-OPS hosts storage and operational services.

## Network Design

| Network | Purpose |
|---|---|
| 10.10.10.0/24 | Internal NAT service network |
| 10.10.20.0/24 | Private inter-VM network |
| Tailscale | Remote administration and restricted S3 traffic |

Example Tailscale addresses:

- CLOUD-APP: 100.64.0.10
- CLOUD-OPS: 100.64.0.20

These addresses are illustrative and must be replaced.

## Architecture Diagram

```mermaid
flowchart TD
    U[Cloud Users] --> CF[Cloudflare Tunnel]
    CF --> NC[Nextcloud - CLOUD-APP]
    NC --> DB[MariaDB]
    NC --> R[Redis]
    NC --> S3[Garage S3 - CLOUD-OPS]
    S3 --> DISK[Dedicated Storage Disk]
    A[Remote Administrator] --> TS[Tailscale]
    TS --> SSH[SSH Administration]
    TS --> NG[Nginx]
    NG --> SC[Security Center]
    NG --> SP[Restricted Status Page]
    SP --> UK[Uptime Kuma]
    SC --> S3
    SC --> WR[Restricted Security Wrappers]
    WR --> NC
    UK -. Monitoring .-> NC
    UK -. Monitoring .-> S3
```

## Data Flow

Nextcloud handles file management and user access.

MariaDB stores application metadata, while Garage stores
primary file objects through its S3-compatible API.

Redis supports caching and application locking.

The Security Center collects information through restricted
local and remote command wrappers.

Uptime Kuma independently checks service availability.

## Storage

Garage uses a dedicated 30 GiB virtual disk mounted
at /srv/garage.

The Nextcloud bucket has a configured quota of 25 GiB.

The Garage deployment uses one storage node with
replication factor 1. This is not a highly available cluster.

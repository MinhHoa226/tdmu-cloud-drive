# System Architecture

Two Ubuntu Server 22.04 LTS guests run on nested Hyper-V Server 2019 on a single laptop. CLOUD-APP serves Nextcloud; CLOUD-OPS provides Garage storage, security management and monitoring.

| Network | Purpose |
| --- | --- |
| 10.10.10.0/24 | Internal NAT service network |
| 10.10.20.0/24 | Private inter-VM network |
| Tailscale | Remote administration and restricted S3 traffic |

Example VPN addresses: APP 100.64.0.10, OPS 100.64.0.20. Replace them with assigned addresses.

```mermaid
flowchart TD
    U[Web users] --> CF[Cloudflare HTTPS]
    CF --> T1[APP tunnel]
    CF --> T2[OPS tunnel: status]
    CF --> AC[Cloudflare Access]
    AC --> T3[OPS tunnel: JWT validation and origin TLS]
    T1 --> NC[Nextcloud APP:8080 loopback]
    NC --> DB[MariaDB]
    NC --> R[Redis]
    NC -->|S3 TCP 3900 via VPN| S3[Garage OPS]
    S3 --> DISK[Dedicated storage disk]
    T2 --> SP[Nginx status:8082]
    SP --> UK[Kuma:3001 loopback]
    T3 --> NG[Nginx TLS:8443]
    NG --> SC[Security Center:8090 loopback]
    A[Authorized administrators] --> TS[Tailscale]
    TS -->|SSH TCP 22| APP[APP management]
    TS -->|SSH TCP 22| OPS[OPS management]
    TS --> NG
    TS --> SP
    SC -->|Local wrapper| S3
    SC -->|Restricted SSH via private network| APP
    UK -. Availability checks .-> NC
    UK -. Availability checks .-> S3
```

MariaDB stores application metadata while Garage stores primary file objects. Redis supports caching and locking. Security Center uses restricted local and remote wrappers. Kuma monitors availability from the OPS VM; it is not independent of host failure.

Garage uses a dedicated 30 GiB virtual disk mounted at `/srv/garage`; the Nextcloud bucket quota is 25 GiB. The single storage node uses replication factor 1. This is not a highly available cluster.

See [detailed network flow](diagrams/TV1_NETWORK_FLOW.md), [Cloudflare deployment](CLOUDFLARE_DEPLOYMENT.md) and [Hyper-V networking](HYPER_V_NETWORK.md).

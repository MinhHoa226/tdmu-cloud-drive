# Deployment diagrams (sanitized)

The diagrams are maintained as Mermaid source so that GitHub can render them and future changes remain reviewable. They document the recorded architecture, not a high-availability cluster.

## Virtualization and services

```mermaid
flowchart TB
    laptop[Physical laptop - 16 GB RAM] --> vmware[VMware Workstation]
    vmware --> hv[Hyper-V Server 2019]
    hv --> app["CLOUD-APP: Ubuntu 22.04 / 2 vCPU / 3 GiB RAM"]
    hv --> ops["CLOUD-OPS: Ubuntu 22.04 / 2 vCPU / 1.5 GiB RAM"]
    app --> nc[Nextcloud / MariaDB / Redis / cron]
    ops --> storage[Garage S3 / separate ext4 disk]
    ops --> security[Security Center / Nginx / Gunicorn]
    ops --> kuma[Uptime Kuma / Status proxy]
    nc -->|S3 over Tailscale TCP 3900| storage
```

## Access and inter-node traffic

```mermaid
flowchart LR
    browser[Web browser] -->|HTTPS| cf[Cloudflare DNS / Tunnel]
    cf -->|drive.example.com| app["APP connector / Nextcloud 8080"]
    cf -->|status.example.com| status["OPS connector / Nginx 8082 / Kuma 3001"]
    cf -->|security.example.com| access[Cloudflare Access]
    access -->|JWT at tunnel| sec["OPS connector / TLS 8443 / Gunicorn 8090"]
    admins[TV1 / TV2] -->|SSH| vpn[Tailscale VPN]
    vpn -->|TCP 22| appnode["CLOUD-APP / 100.64.0.10"]
    vpn -->|TCP 22| opsnode["CLOUD-OPS / 100.64.0.20"]
    appnode -->|S3 TCP 3900 via VPN| opsnode
    opsnode -->|Forced SSH TCP 22 via Cloud-Data| appnode
```

APP and OPS addresses shown here are placeholders. Private network: APP `10.10.20.10`, OPS `10.10.20.20`. NAT network: APP `10.10.10.30`, OPS `10.10.10.40`, gateway `10.10.10.1`. The diagrams separate public HTTPS from VPN management. No SSH flow traverses Cloudflare; the private forced-command path and the S3 VPN path are distinct. RPC 3901 and Garage Admin 3903 remain on loopback.

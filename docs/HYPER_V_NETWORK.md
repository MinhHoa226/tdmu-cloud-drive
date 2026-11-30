# Hyper-V and network deployment reference

TV1 prepared the nested virtualization environment and the network used by both project nodes. The configuration described here is the recorded deployment, not an automated installer. The Linux guests run Ubuntu Server 22.04 LTS.

| Layer | Recorded configuration |
| --- | --- |
| Physical host | Laptop, 16 GB RAM; VMware Workstation |
| Nested hypervisor | Hyper-V Server 2019 |
| CLOUD-APP | Generation 2, 2 vCPU, 3 GiB configured RAM |
| CLOUD-OPS | Generation 2, 2 vCPU, 1.5 GiB configured RAM |
| Storage | Separate ext4 disk mounted at `/srv/garage` on OPS; approximately 30G filesystem |

The root filesystem measurements are not VHDX provisioned sizes. Verify VHDX sizes and the nested host's vCPU allocation with the inventory script before publishing exact values.

## Virtual switches and routes

| Network | Type | Subnet | APP | OPS |
| --- | --- | --- | --- | --- |
| Ubuntu-NAT | Internal | 10.10.10.0/24 | 10.10.10.30 | 10.10.10.40 |
| Cloud-Data | Private | 10.10.20.0/24 | 10.10.20.10 | 10.10.20.20 |
| Tailscale | VPN overlay | Assigned by tailnet | 100.64.0.10* | 100.64.0.20* |

*Illustrative VPN addresses, not live addresses. The NAT gateway is `10.10.10.1`, on `vEthernet (Ubuntu-NAT)`; the NAT object is `UbuntuNAT`. The private subnet does not provide a separate Internet gateway.

The application accesses Garage S3 over Tailscale TCP 3900. The Security Center OPS-to-APP monitoring path uses the private network TCP 22 with a restricted SSH forced command. Internet web requests use Cloudflare Tunnel, while TV1/TV2 remote SSH uses Tailscale separately.

## Read-only verification

Run [inspect-project-network.ps1](../deployment/hyper-v/inspect-project-network.ps1) on the Hyper-V host with authorized administrative access. This reference script packages inventory commands and has not been executed as a standalone script on the host. It neither creates nor changes virtual switches, VMs, or disks. Review raw output locally rather than publishing device identifiers.

For startup configuration and post-boot evidence, see [COLD_BOOT_TEST.md](COLD_BOOT_TEST.md). For the access policy, see [Tailscale reference](../deployment/tailscale/README.md).

## Design limitations

The two nodes separate roles, not physical failure domains. Both depend on one laptop, and Garage has one node. NAT and the private switch provide connectivity/segmentation; neither is evidence of a separate hypervisor firewall. Do not alter unrelated LAB 4 VMs or networking to reproduce the examples.

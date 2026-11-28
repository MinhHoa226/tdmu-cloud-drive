# Deployment Guide

## Important

This is a deployment reference derived from the working
laboratory environment, not a verified one-command installer.

Replace example hostnames, addresses, secrets and storage
identifiers before deploying.

## 1. Prepare Infrastructure

- Provision CLOUD-APP and CLOUD-OPS.
- Install Ubuntu Server 22.04 LTS.
- Configure the service and private networks.
- Install Docker and Docker Compose.
- Install and authenticate Tailscale.
- Configure restricted network access.

## 2. Configure Garage

Use the Garage Compose configuration and TOML template
under deployment/cloud-ops/garage.

Create a dedicated storage filesystem and mount it at
/srv/garage before starting Garage.

Generate unique RPC and administrative credentials.

Configure the Garage node layout, create the Nextcloud
bucket and provision a restricted S3 access key.

Do not expose the Garage administrative API publicly.

## 3. Configure Nextcloud

Use deployment/cloud-app/compose.yaml and its environment
template.

Create a private .env file with unique credentials.

Start MariaDB, Redis, Nextcloud and the cron container.

Configure Nextcloud primary object storage with the
Garage endpoint, bucket and restricted S3 credentials.

Do not switch an existing populated installation to
primary object storage without a migration plan.

## 4. Deploy Security Center

Review the Security Center source and environment template.

Create a dedicated service account and Python environment.

Install the required Python dependencies.

Configure the runtime directory, database and environment
file with restricted permissions.

Install the root-owned command wrappers and monitoring
modules at the paths expected by the application.

Configure narrowly scoped sudo permissions and a restricted
SSH forced command for cross-VM operations.

Create the initial Admin using the provisioning script.

Review service paths before enabling the systemd service.

## 5. Deploy Monitoring

Use the Uptime Kuma Compose reference.

Configure four monitors:

- Cloud Drive.
- Security Center.
- Garage S3 endpoint.
- CLOUD-APP connectivity.

Expose only the selected status page through Nginx.
Keep the administrative interface bound to loopback.

## 6. Configure Public Access

Configure Cloudflare Tunnel with credentials generated
for the deployment environment.

Publish Cloud Drive using its HTTPS domain.

Review authentication and TLS trust before publishing
Security Center or the public status page.

Never include tunnel credentials in this repository.

## 7. Configure Backup Automation

Install the backup and retention scripts on their
corresponding VMs.

Review hostname guards, absolute paths and backup IDs.

Install the corresponding systemd services and timers.

Run a manual backup and verify SHA256 before enabling
automated retention.

## 8. Verify

Follow INTEGRATION_TEST.md and OPERATIONS_GUIDE.md.

Perform a separate cold boot and recovery rehearsal.

A fresh deployment from these sanitized files has not
yet been independently verified.

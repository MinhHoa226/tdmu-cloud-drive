# Deployment Guide — fresh two-VM lab

This guide reconstructs the topology of the working laboratory using sanitized repository references. The commands below are proposed rebuild instructions, not a transcript of a completed clean install. Do not run them against the current production VMs. Back up existing systems first; do not erase disks, volumes or databases to resolve a configuration error.

## 1. Provision and prepare the nodes

On the Hyper-V host, provision two Generation 2 Ubuntu Server 22.04 LTS guests named CLOUD-APP (2 vCPU, 3 GiB RAM) and CLOUD-OPS (2 vCPU, 1.5 GiB RAM); allocate OS disks sized for the installation and a separate 30 GiB data disk to OPS. The reference host uses VMware nested virtualization. Verify hardware virtualization support before provisioning. See [Hyper-V network](HYPER_V_NETWORK.md) and the PowerShell scripts under `deployment/hyper-v/`.

The network plan is NAT 10.10.10.0/24, gateway 10.10.10.1; APP .30, OPS .40; Private Cloud-Data 10.10.20.0/24, APP .10, OPS .20 with no default gateway on the private interface. Use the actual interface names from `ip -br addr`. Apply guest networking from the console and verify both routes and DNS. The scripts are inspection/startup references, not VM creation automation. Configure the VM startup order only after successful provisioning: OPS 30 s, APP 120 s, graceful shutdown; delays are not readiness guarantees.

On both guests, install the base packages:

```bash
sudo apt update
sudo apt install -y ca-certificates curl gnupg git openssh-server ufw fail2ban rsyslog python3 openssl sqlite3
sudo timedatectl set-timezone Asia/Ho_Chi_Minh
sudo timedatectl set-ntp true
sudo systemctl enable --now ssh rsyslog fail2ban
```

Install Docker Engine and the Compose plugin using the official Ubuntu instructions (APT repository, signed keyring): https://docs.docker.com/engine/install/ubuntu/. Install Tailscale using https://tailscale.com/kb/1031/install-linux and authenticate each node with `sudo tailscale up`. Configure the sshd Fail2ban jail with `enabled = true` in a local jail file, confirm its log backend is available, and check `sudo fail2ban-client status sshd`. Do not disable password authentication until key-based access and console recovery have been verified.

```bash
sudo systemctl enable --now docker tailscaled
sudo docker compose version
tailscale ip -4
ip -br addr
```

Clone the repository on a trusted workstation or each guest, then use the repo root as the source directory. In later command blocks, run in a root shell (`sudo -i`) and set `REPO` to the absolute path to the checkout. Keep `/opt/cloud` and privileged scripts owned by root. Do not grant the application service account Docker-group membership.

```bash
# Run in each root shell; adapt the path first.
REPO=/path/to/tdmu-cloud-drive
install -d -m 0755 /opt/cloud /opt/cloud/scripts /opt/cloud/secui-monitor
```

## 2. Adapt networking and firewall before publishing services

Assign Tailscale access grants using `deployment/tailscale/grants.example.jsonc`. Replace illustrative VPN addresses and email identities; retain unrelated existing grants. APP needs S3 TCP 3900 to OPS; administrators need SSH TCP 22 to both; authorized users may access OPS 8443/8082. Do not publish database, cache, Gunicorn, Kuma admin or Garage RPC/admin ports. Confirm Tailscale access and private APP/OPS connectivity before restricting SSH.

The example VPN IPs 100.64.0.10, 100.64.0.20 and 100.64.0.30 must not be copied unchanged. Set shell variables `APP_VPN` and `OPS_VPN` to actual values on each node; `TV1_VPN` is optional for the lab S3 API test. Replace the example addresses in the copied runtime configs (Garage, Nginx, readiness probe, firewall). Change `eth0` and `eth1` if necessary. Check hostname guards in the backup scripts against `hostname`.

Review `deployment/firewall/cloud-*-reference.txt`. The new command generator defaults to display-only; it does not reset or enable UFW. Run APP rules before enabling APP firewall; OPS bridge-specific rules after Kuma creates its bridge. Until then, keep all services private and restrict temporary access to the expected sources. Do not assume UFW overrides every Docker/Tailscale rule.

```bash
# CLOUD-APP: preview, then optionally apply from the console
bash "$REPO/deployment/firewall/configure-ufw.sh" app
# Only after confirming interface names and console access:
bash "$REPO/deployment/firewall/configure-ufw.sh" app --apply
# Review existing rules and verify SSH recovery before enabling:
ufw status verbose
ufw enable
```

For OPS, wait until step 5 to apply the complete rule set. If early firewall enabling is necessary, use the reference to allow SSH over tailscale0 and S3 only from APP; do not enable the firewall without a console recovery path. Never reset an existing firewall remotely.

## 3. CLOUD-OPS — Garage storage

Identify the dedicated disk using `lsblk -f`. Prepare ext4 on the verified new, empty data disk using an appropriate partitioning/formatting tool. No automatic formatting command is included: selecting the wrong device destroys data. Mount by filesystem UUID at `/srv/garage`, record the entry in `/etc/fstab` (reference: `defaults,noatime,nofail 0 2`), and verify `mountpoint -q /srv/garage` and `df -h /srv/garage`. Do not place Garage data on the root filesystem by accident.

```bash
mountpoint -q /srv/garage || exit 1
install -d -m 0700 /srv/garage/meta /srv/garage/data
install -d -m 0700 /opt/cloud/garage
install -m 0644 "$REPO/deployment/cloud-ops/garage/compose.yaml" /opt/cloud/garage/compose.yaml
install -m 0600 "$REPO/deployment/cloud-ops/garage/garage.toml.example" /opt/cloud/garage/garage.toml
```

Privately generate three unique values (`openssl rand -hex 32` for RPC and random admin/metrics tokens). Edit the TOML using a local editor; set RPC secret and tokens, actual OPS Tailscale address, and keep RPC/admin loopback. Verify that the Garage container can read the bind-mounted configuration with its expected runtime UID. Do not print the generated credentials in shared logs. Keep the source checkout sanitized.

The initial layout must be created before using the readiness-managed service. Temporarily start Compose directly on a **new** node, with no public route:

```bash
cd /opt/cloud/garage
docker compose config --quiet
docker compose up -d
docker exec garaged /garage status
docker exec garaged /garage layout show
```

Copy the actual new node ID from the status output. For an empty single-node layout, set a capacity below the real available disk space; 28G is illustrative for a 30 GiB data disk. Review the staged layout before applying version 1; an existing layout requires its next version, not this bootstrap sequence.

```bash
# Replace NODE_ID before executing.
NODE_ID=REPLACE_WITH_NEW_NODE_ID
docker exec garaged /garage layout assign -z dc1 -c 28G "$NODE_ID"
docker exec garaged /garage layout show
docker exec garaged /garage layout apply --version 1
docker exec garaged /garage bucket create nextcloud
docker exec garaged /garage key create nextcloud-key
docker exec garaged /garage bucket allow --read --write nextcloud --key nextcloud-key
docker exec garaged /garage bucket info nextcloud
```

The key creation command outputs a secret: capture it privately for APP; do not paste or screenshot it into the repository. Configure a 25 GiB bucket limit using the Garage version's `bucket set-quotas --help` and check the resulting bucket info. Verify permissions and capacity. Use a dedicated bucket with no other object writers. If the S3 client needs additional permission for a supported operation, review its exact requirement instead of granting global access. See https://garagehq.deuxfleurs.fr/ and the image's `/garage --help` for version-specific options.

Install the management service and readiness scripts after adapting the sample endpoint in `check-garage-s3.sh` to the actual OPS VPN IP:

```bash
install -m 0755 "$REPO/scripts/readiness/wait-tailscale.sh" /opt/cloud/scripts/wait-tailscale.sh
install -m 0755 "$REPO/scripts/readiness/check-garage-s3.sh" /opt/cloud/scripts/check-garage-s3.sh
# Edit the installed check-garage-s3.sh to use the real OPS VPN address.
install -m 0644 "$REPO/deployment/systemd/cloud-ops/garage-s3.service" /etc/systemd/system/garage-s3.service
install -D -m 0644 "$REPO/deployment/systemd/cloud-ops/garage-s3.service.d/readiness.conf" /etc/systemd/system/garage-s3.service.d/readiness.conf
docker compose stop
systemctl daemon-reload
systemctl enable --now garage-s3
systemctl status garage-s3 --no-pager
```

An unsigned request to `http://ACTUAL_OPS_VPN:3900/` should return 403. This is only an availability check. Test the restricted APP credential by performing an actual Nextcloud upload/download in step 4.

## 4. CLOUD-APP — Nextcloud with S3 primary storage

Only use this procedure for a fresh installation and empty dedicated bucket. Changing the primary store of a populated Nextcloud installation can make files inaccessible; migration and coordinated restore require separate planning.

```bash
install -d -m 0700 /opt/cloud/nextcloud
install -m 0644 "$REPO/deployment/cloud-app/compose.yaml" /opt/cloud/nextcloud/compose.yaml
install -m 0644 "$REPO/deployment/cloud-app/compose.s3.yaml" /opt/cloud/nextcloud/compose.s3.yaml
install -m 0600 "$REPO/deployment/cloud-app/.env.example" /opt/cloud/nextcloud/.env
cd /opt/cloud/nextcloud
```

Privately edit `.env`: fill every password field, the actual OPS VPN IP, the Garage access key and secret. Change trusted domains in the copied base Compose file to the actual Cloud Drive domain. For proxy HTTPS use correct trusted proxy/overwrite settings according to the Nextcloud Docker documentation; do not blindly trust arbitrary forwarded client headers.

The base Compose uses moving image tags. For reproducibility, verify and pin available compatible image tags/digests before the first pull (lab observations: Nextcloud 35.0.3, MariaDB 11.4, Redis 7); keep app and cron on the same Nextcloud image. Do not treat a newer tag as the tested version. Verify the image supports the documented `OBJECTSTORE_S3_*` variables. The supplied S3 override is a rebuild reference, not the original production setup. Use **both** Compose files consistently, or merge the override into the private runtime Compose before starting. The backup and wrapper scripts use `docker compose` from the runtime directory: set `COMPOSE_FILE=compose.yaml:compose.s3.yaml` in the private `.env` for consistent operation. Do not install the optional PHP example in addition to the environment method.

```bash
# Ensure all private values are nonempty before these commands.
docker compose -f compose.yaml -f compose.s3.yaml config --quiet
docker compose -f compose.yaml -f compose.s3.yaml pull
docker compose -f compose.yaml -f compose.s3.yaml up -d db redis app
# After Nextcloud installation has finished:
docker compose -f compose.yaml -f compose.s3.yaml exec -T -u www-data app php occ status
docker compose -f compose.yaml -f compose.s3.yaml exec -T -u www-data app php occ config:system:get objectstore class
docker compose -f compose.yaml -f compose.s3.yaml up -d cron
curl -fsS http://127.0.0.1:8080/status.php
```

Confirm installed=true, maintenance=false, needsDbUpgrade=false and S3 object-store class. Do not run a command displaying the entire object-store configuration because it contains secrets. Verify login, a small upload/download hash, bucket object count and sharing. The optional `garage-primary.config.php.example` shows the corresponding PHP configuration if a manual fresh-install method is used instead. Sources: https://github.com/nextcloud/docker and https://docs.nextcloud.com/server/stable/admin_manual/configuration_files/primary_storage.html.

## 5. CLOUD-OPS — Kuma and firewall

```bash
install -d -m 0700 /opt/cloud/uptime-kuma /opt/cloud/uptime-kuma/data
install -m 0644 "$REPO/deployment/cloud-ops/uptime-kuma/compose.yaml" /opt/cloud/uptime-kuma/compose.yaml
cd /opt/cloud/uptime-kuma
docker network ls
# Review bridge/subnet collisions first; adapt the copied Compose and UFW together.
docker compose config --quiet
docker compose up -d
docker ps
```

Review the available image version/digest; the lab used 2.5.12, whereas the Compose tag `:2` is moving. From a trusted workstation open `ssh -N -L 127.0.0.1:3001:127.0.0.1:3001 YOUR_ADMIN@ACTUAL_OPS_VPN`, browse http://127.0.0.1:3001 and create an administrator with a unique password. Configure four monitors with the endpoints, intervals and status codes listed in [MONITORING.md](MONITORING.md). Configure slug `tdmu-cloud`, show only Cloud Drive and Cloud Storage S3 publicly. Do not expose port 3001.

Once bridge/network are ready, preview and apply OPS firewall rules using actual IPs (set `APP_VPN`, `OPS_VPN` first). Replace `KUMA_BRIDGE`, `KUMA_IP`, and `NAT_IF` if different. TV1 access to S3 is optional.

```bash
export APP_VPN OPS_VPN
bash "$REPO/deployment/firewall/configure-ufw.sh" ops
# Console/recovery access and correct variables are required:
bash "$REPO/deployment/firewall/configure-ufw.sh" ops --apply
ufw status verbose
ufw enable
```

Test SSH from a new authorized session before closing the console. Verify Kuma can reach OPS :8443/3900 and APP :22 through the actual Docker/Tailscale path; the Cloud Drive monitor should work after publication. Check denied ports from an authorized test client. Verify effective Docker and Tailscale filtering; this script is a reference, not a proof of independent hypervisor firewall enforcement.

## 6. Security Center — both nodes

Create a dedicated `secui` account on both hosts with no usable password; a shell is required for SSH forced commands on APP. Do not grant interactive administration to this service identity. Use an admin/root console to configure the account. Commands assume a new host with no conflicting secui account:

```bash
getent passwd secui || useradd --system --user-group --home-dir /var/lib/secui --shell /bin/bash secui
passwd -l secui
install -d -o secui -g secui -m 0700 /var/lib/secui
install -d -o secui -g secui -m 0700 /var/lib/secui/.ssh
```

APP:

```bash
install -o root -g root -m 0755 "$REPO/security-center/scripts/secui-app-wrapper.py" /usr/local/sbin/secui-app-wrapper.py
install -o root -g root -m 0644 "$REPO/scripts/monitoring/cloud-app/infra_monitor.py" /opt/cloud/secui-monitor/infra_monitor.py
visudo -cf "$REPO/security-center/deploy/sudoers-secui-app.example"
install -o root -g root -m 0440 "$REPO/security-center/deploy/sudoers-secui-app.example" /etc/sudoers.d/secui-app
visudo -c
```

OPS:

```bash
apt install -y python3-venv nginx ssl-cert
install -d -o root -g secui -m 0750 /opt/cloud/security-center
cp -r "$REPO/security-center/app" "$REPO/security-center/scripts" /opt/cloud/security-center/
install -m 0644 "$REPO/security-center/requirements.txt" "$REPO/security-center/run.py" "$REPO/security-center/create_admin.py" /opt/cloud/security-center/
cd /opt/cloud/security-center
python3 -m venv venv
venv/bin/pip install -r requirements.txt
chown -R root:secui /opt/cloud/security-center
chmod -R g-w,o-rwx /opt/cloud/security-center
# Ensure the service group can traverse directories and read source and venv files.
chmod -R g+rX /opt/cloud/security-center
install -d -o secui -g secui -m 0700 /var/lib/secui/data
install -o secui -g secui -m 0600 "$REPO/security-center/.env.example" /var/lib/secui/data/.env
install -o root -g root -m 0755 "$REPO/security-center/scripts/secui-ops-wrapper.py" /usr/local/sbin/secui-ops-wrapper.py
install -o root -g root -m 0644 "$REPO/scripts/monitoring/cloud-ops/infra_monitor.py" /opt/cloud/secui-monitor/infra_monitor.py
install -o root -g root -m 0644 "$REPO/scripts/monitoring/cloud-ops/garage_monitor.py" /opt/cloud/secui-monitor/garage_monitor.py
visudo -cf "$REPO/security-center/deploy/sudoers-secui.example"
install -o root -g root -m 0440 "$REPO/security-center/deploy/sudoers-secui.example" /etc/sudoers.d/secui-ops
visudo -c
```

Fill the private Security Center `.env` with a unique `SECRET_KEY` (generate locally with `openssl rand -hex 32`); set the actual APP private IP and key paths. Configure the OPS-to-APP key using `sudo -u secui ssh-keygen -t ed25519 -f /var/lib/secui/.ssh/id_ed25519` on OPS (dedicated unattended key, no passphrase; file 0600, no reuse for other accounts). Transfer only its public key to APP and insert it in the corrected `authorized_keys-forced-command.example` line in `/var/lib/secui/.ssh/authorized_keys`, mode 0600 owner secui, replacing the source IP if needed. Verify APP host-key fingerprint through a trusted console and install that host key in OPS secui's `known_hosts` (0600); do not disable StrictHostKeyChecking. Check the account is permitted by sshd/PAM and the restricted key can invoke the allowlisted `health` command, not a shell. The forced command passes the original request as a single quoted argument; the root-owned wrapper validates actions and arguments. Do not broaden sudo rules.

On OPS, initialize a unique admin from the trusted console, then install the service:

```bash
cd /opt/cloud/security-center
sudo -u secui venv/bin/python create_admin.py
install -m 0644 "$REPO/deployment/systemd/cloud-ops/secui.service" /etc/systemd/system/secui.service
install -D -m 0644 "$REPO/deployment/systemd/cloud-ops/secui.service.d/security-hardening.conf" /etc/systemd/system/secui.service.d/security-hardening.conf
systemctl daemon-reload
systemctl enable --now secui
curl -fsS http://127.0.0.1:8090/login >/dev/null
```

The admin script prints enrollment material; keep it private. Create a Viewer using `sudo -u secui venv/bin/python scripts/create_viewer.py` and enroll MFA for administrators. Ensure database ownership remains secui and root wrappers/monitoring code and all parent directories cannot be modified by secui. Confirm health, infrastructure and Garage monitoring, role restrictions and audit logging.

## 7. Nginx and Cloudflare

On OPS, ensure the snakeoil certificate has the actual node's DNS name in its SAN (or provision a dedicated private certificate with the correct SAN). Check validity and private key permissions; trust the public certificate/CA in the tunnel, not the private key. Adapt the example VPN listen addresses in both copied Nginx sites. Do not expose 8090 or 3001.

```bash
install -m 0644 "$REPO/deployment/nginx/secui" /etc/nginx/sites-available/secui
install -m 0644 "$REPO/deployment/nginx/tdmu-status" /etc/nginx/sites-available/tdmu-status
# Edit both files: replace the example OPS VPN IP before enabling them.
ln -s /etc/nginx/sites-available/secui /etc/nginx/sites-enabled/secui
ln -s /etc/nginx/sites-available/tdmu-status /etc/nginx/sites-enabled/tdmu-status
install -D -m 0644 "$REPO/deployment/systemd/cloud-ops/nginx.service.d/tailscale-ready.conf" /etc/systemd/system/nginx.service.d/tailscale-ready.conf
nginx -t && systemctl daemon-reload && systemctl enable --now nginx && systemctl reload nginx
curl -sSI http://127.0.0.1:8082/
```

Verify relative Location and 403 for `/dashboard`, and verify TLS locally with `curl --cacert` plus `--resolve` using actual certificate SAN, VPN IP and port 8443. Install cloudflared from https://developers.cloudflare.com/cloudflare-one/connections/connect-networks/downloads/ and use a separate remotely managed connector on each VM. Authenticate/install using the dashboard-provided private command, not a stored token. Configure Cloudflare DNS and the three routes using [Cloudflare deployment](CLOUDFLARE_DEPLOYMENT.md) and `deployment/cloudflare/`. Create the allowlisted Access application with email OTP before publishing Security Center; set matching audience/team and certificate trust settings. Public status remains intentionally unauthenticated, with only selected endpoints. Confirm browser HTTPS and Access redirects; the VPN direct path is governed by its own policy and app login.

## 8. Backups and startup dependencies

Install scripts and unit files on their matching node. Inspect and adapt hostname guards to the actual hostname and confirm all runtime paths. Existing full backup scripts use a fixed historical backup ID; treat them as references, choose a new coordinated ID on both nodes for each run, and never blindly run both at once. The procedure requires an explicit maintenance window and no other S3 writers. Do not restore into a live volume. Daily timer installation does not require running the full backup scripts.

```bash
# On APP only:
install -m 0700 "$REPO/scripts/backup/cloud-app/backup-nextcloud-db.sh" /opt/cloud/scripts/backup-nextcloud-db.sh
install -m 0700 "$REPO/scripts/backup/cloud-app/backup-retention.py" /opt/cloud/scripts/backup-retention.py
install -m 0644 "$REPO/deployment/systemd/cloud-app/nextcloud-db-backup.service" /etc/systemd/system/
install -m 0644 "$REPO/deployment/systemd/cloud-app/nextcloud-db-backup.timer" /etc/systemd/system/
install -D -m 0644 "$REPO/deployment/systemd/cloud-app/nextcloud-db-backup.service.d/retention.conf" /etc/systemd/system/nextcloud-db-backup.service.d/retention.conf
# Adapt the installed script hostname guards before starting.
systemctl daemon-reload
systemctl start nextcloud-db-backup.service
systemctl show nextcloud-db-backup.service -p Result -p ExecMainStatus
systemctl enable --now nextcloud-db-backup.timer
```

```bash
# On OPS only:
install -m 0700 "$REPO/scripts/backup/cloud-ops/backup-ops-apps.sh" /opt/cloud/scripts/backup-ops-apps.sh
install -m 0700 "$REPO/scripts/backup/cloud-ops/backup-retention.py" /opt/cloud/scripts/backup-retention.py
install -m 0644 "$REPO/deployment/systemd/cloud-ops/ops-apps-backup.service" /etc/systemd/system/
install -m 0644 "$REPO/deployment/systemd/cloud-ops/ops-apps-backup.timer" /etc/systemd/system/
install -D -m 0644 "$REPO/deployment/systemd/cloud-ops/ops-apps-backup.service.d/retention.conf" /etc/systemd/system/ops-apps-backup.service.d/retention.conf
# Adapt hostname guards; verify Kuma's health status and secui service first.
systemctl daemon-reload
systemctl start ops-apps-backup.service
systemctl show ops-apps-backup.service -p Result -p ExecMainStatus
systemctl enable --now ops-apps-backup.timer
```

Verify new archives and SHA256 manifests (see [BACKUP_RESTORE.md](BACKUP_RESTORE.md)); inspect retention using the Python script without `--apply`. The timers already use retention drop-ins, so verify backup directories contain only intended lab backups before the first run. Install the `logrotate.service.d/fail2ban-ready.conf` on each matching node with `install -D -m 0644`, run `systemctl daemon-reload`, verify Fail2ban ping and manually run logrotate in a suitable maintenance window. Keep both VMs' time synchronized. Perform a coordinated host shutdown/start only after backups and with the host administrator present.

## 9. Acceptance

Follow [REBUILD_CHECKLIST.md](REBUILD_CHECKLIST.md) on the new installation. Compare expected behavior with [INTEGRATION_TEST.md](INTEGRATION_TEST.md), [COLD_BOOT_TEST.md](COLD_BOOT_TEST.md) and [FINAL_SECURITY_TEST.md](FINAL_SECURITY_TEST.md), without treating earlier lab results as evidence for the new installation. Store actual evidence privately and commit only sanitized summaries.

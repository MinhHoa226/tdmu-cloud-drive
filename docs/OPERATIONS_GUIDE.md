# Operations Guide

## Routine Checks (both VMs)

```bash
hostname
uptime
free -h
df -h
sudo systemctl --failed --no-pager
sudo docker ps
sudo ufw status verbose
```

## Nextcloud

```bash
sudo docker exec -u www-data nextcloud-app-1 php occ status
curl -fsS http://127.0.0.1:8080/status.php
```

Confirm maintenance is off and no database upgrade is required. Do not print full application configuration because it contains secrets.

## Garage

```bash
findmnt /srv/garage
sudo systemctl status garage-s3 --no-pager
sudo docker exec garaged /garage status
sudo docker exec garaged /garage bucket info nextcloud
```

Do not start Garage against a missing storage mount. Keep output containing key identifiers private.

## Monitoring Services (OPS)

```bash
sudo systemctl status secui nginx --no-pager
sudo docker ps
sudo nginx -t
```

Check the private Security Center and public status page. Use authorized SSH forwarding for Kuma administration.

## Backup Timers

```bash
sudo systemctl list-timers --all --no-pager
```

Check the corresponding backup service journal and SHA256 manifest. Run `backup-retention.py` without `--apply` to inspect candidates without deleting files.

## Startup and Shutdown

Start OPS before APP; stop APP writes before stopping Garage. Hyper-V startup delays are OPS 30 s and APP 120 s. The host-assisted boot on 2026-11-29 confirmed ordering and backup catch-up; logrotate was fixed and manually checked afterward. See [Cold Boot Test](COLD_BOOT_TEST.md). These delays alone do not guarantee readiness.

## Incident Handling

Inspect logs and dependencies before restarting components. Do not delete Docker volumes, Garage data or databases during routine troubleshooting. Avoid changing firewall rules during remote access without a console recovery path. Use the [deployment guide](DEPLOYMENT_GUIDE.md) for a fresh rebuild, not for blind replacement of production configs.

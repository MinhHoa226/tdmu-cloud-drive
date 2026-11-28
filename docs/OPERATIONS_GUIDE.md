# Operations Guide

## Routine Checks

On both VMs:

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

Confirm maintenance mode is disabled and no database
upgrade is required.

## Garage

```bash
findmnt /srv/garage
sudo systemctl status garage-s3 --no-pager
sudo docker exec garaged /garage status
sudo docker exec garaged /garage bucket info nextcloud
```

Do not start Garage against a missing storage mount.

## Monitoring Services

```bash
sudo systemctl status secui nginx --no-pager
sudo docker ps
sudo nginx -t
```

## Backup Timers

```bash
sudo systemctl list-timers --all
```

Check the corresponding backup service journal for failures.

Run backup-retention.py without --apply to inspect
retention candidates without deleting files.

## Startup and Shutdown

Start the storage server before the application server.

For planned shutdowns, stop application writes before
stopping Garage.

Hyper-V automatic startup ordering and full cold boot
behavior must be verified with the host administrator.

## Incident Handling

Inspect logs and service dependencies before restarting
components.

Do not delete Docker volumes, Garage data or databases
as a routine troubleshooting measure.

Avoid changing firewall rules during remote access
without a recovery path.

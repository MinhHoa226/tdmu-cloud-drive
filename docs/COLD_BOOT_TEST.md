# Hyper-V cold boot and startup validation

## Scope

TV1 carried out the Hyper-V startup-order change and post-boot checks, building on the service-readiness and backup automation prepared by TV2. The observations below are from the November 28–29, 2026 project sessions. The host was a nested Hyper-V Server 2019 instance in VMware Workstation. The test did not simulate physical power loss of the laptop.

This document records the observed results; it does not claim that a fresh deployment from this repository has been tested. Hostnames, public domains and VPN addresses are intentionally omitted or represented by role names, consistent with the sanitized repository.

## 1. Startup configuration

The previous settings were exported to a CSV before changing the two project VMs.

| VM | Previous delay | Updated delay | Start action | Stop action |
| --- | ---: | ---: | --- | --- |
| CLOUD-OPS | 90 s | 30 s | Start | ShutDown |
| CLOUD-APP | 30 s | 120 s | Start | ShutDown |

OPS starts first because APP uses its Garage S3 storage. Startup delays provide ordering preference, not a guarantee that the storage service has reached application-level readiness.

The actual commands applied by TV1 were:

```powershell
Set-VM -Name CLOUD-OPS -AutomaticStartAction Start -AutomaticStartDelay 30 -AutomaticStopAction ShutDown
Set-VM -Name CLOUD-APP -AutomaticStartAction Start -AutomaticStartDelay 120 -AutomaticStopAction ShutDown
Get-VM -Name CLOUD-APP,CLOUD-OPS |
    Format-Table Name,State,Uptime,AutomaticStartAction,AutomaticStartDelay,AutomaticStopAction
```

The reference script [configure-vm-autostart.ps1](../deployment/hyper-v/configure-vm-autostart.ps1) packages these commands with a CSV backup and a read-only default. It was prepared for this repository after the test; the original commands, rather than the packaged script, were executed during the test. It is not necessary to rerun the script on an already configured host.

## 2. Recorded post-boot results

After the controlled Hyper-V host restart, both project VMs automatically reached the Running state. The same Get-VM output showed:

| VM | State | Uptime at observation |
| --- | --- | --- |
| CLOUD-OPS | Running | 102.341 seconds |
| CLOUD-APP | Running | 12.503 seconds |

The observed uptime difference was approximately 89.84 seconds. The unrelated LAB4 test VM remained off. The vmms, vmcompute and WinRM services were Running.

The Hyper-V console was configured for Pacific Time, while Ubuntu used Asia/Ho_Chi_Minh. The uptime difference above comes from one observation, rather than a comparison of timestamps from different clocks.

### Service checks

| Check | Observed result |
| --- | --- |
| SSH to both VMs, Security Center and Status Page TCP ports | 4/4 reachable from TV1 |
| Cloud Drive status.php | HTTP 200 |
| Security Center internal login | HTTP 200 (curl with certificate verification disabled for this particular check) |
| Status Page | HTTP 200 |
| Status Page dashboard | HTTP 403 |
| Nextcloud Compose | app, cron, DB and Redis running; DB and Redis healthy |
| Nextcloud occ status | installed; maintenance off; no DB upgrade required |
| OPS services | Docker, Tailscale, cloudflared, Garage, Nginx, secui and Fail2ban active |
| Uptime Kuma | Healthy |
| Garage | Healthy node, /srv/garage mounted, anonymous S3 request HTTP 403 |

These checks establish service availability at the time of observation. They do not replace an end-to-end file-integrity test after boot or a TLS validation test.

## 3. Persistent backup timers

Both backup timers were enabled and active. After the missed scheduled run, the November 29 logs recorded the following catch-up results (Vietnam time):

| Node | Scheduled daily time | Catch-up backup | Service result | Valid backups |
| --- | --- | --- | --- | ---: |
| CLOUD-APP | 02:00 | 08:18:03 | success / exit 0 | 6 |
| CLOUD-OPS | 02:15 | 08:16:38 | success / exit 0 | 4 |

Retention reported zero invalid backups and zero eligible deletions at that point. This demonstrates catch-up for the observed boot, not a guarantee of one backup for every missed calendar day.

## 4. Logrotate and Fail2ban startup race

Both VMs initially reported a failed logrotate.service. The boot journal identified the Fail2ban postrotate command failing because its Unix socket was not available yet. Fail2ban subsequently became active and answered ping.

TV1 installed the same systemd drop-in on both nodes:

- [CLOUD-APP drop-in](../deployment/systemd/cloud-app/logrotate.service.d/fail2ban-ready.conf)
- [CLOUD-OPS drop-in](../deployment/systemd/cloud-ops/logrotate.service.d/fail2ban-ready.conf)

On each Ubuntu VM the installed path is `/etc/systemd/system/logrotate.service.d/fail2ban-ready.conf`. The drop-in requests and orders Fail2ban before logrotate and requires a successful Fail2ban ping before logrotate runs. TV1 ran daemon-reload and started logrotate again. The observed result on both VMs was `Result=success`, `ExecMainStatus=0`, and zero failed systemd units.

The fix has a single readiness probe, not a retry loop. A subsequent cold boot with this fix was not recorded. If the race recurs, review a bounded readiness wait instead of bypassing the pre-check.

## 5. Operations notes

For a planned maintenance window, coordinate shutdown of APP before OPS, and confirm backups are not running. Do not restart the host solely to apply a repository change. After any future boot, verify service health, backup catch-up and access to existing and newly uploaded test files. Keep production backup archives, credentials and raw configuration outside Git.

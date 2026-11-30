# Monitoring

Security Center reports CPU, RAM, swap, disk, uptime, containers and services for both VMs. Infrastructure data refreshes approximately every 30 seconds while the view is active. Garage monitoring refreshes approximately every 60 seconds and reports node/layout, bucket use, object count, disk use and S3 request/error counters. Counters are cumulative since process start, not successful requests only.

## Uptime Kuma

| Monitor | Method | Interval | Accepted result |
| --- | --- | ---: | --- |
| Cloud Drive | Public HTTPS `/status.php` | 60 s | 200–299, verify certificate |
| Security Center | OPS VPN HTTPS :8443/login | 60 s | 200–299; lab self-signed origin exception |
| Cloud Storage S3 | OPS VPN HTTP :3900/ | 60 s | 403 only |
| CLOUD-APP Connectivity | APP VPN TCP :22 | 120 s | TCP connect |

All four monitors were UP during integration testing. S3 403 checks endpoint availability, not object integrity. Configure retries (2) and retry intervals of 30 seconds for HTTP checks and 60 seconds for TCP; use a 15-second HTTP timeout. Adapt the Kuma bridge and firewall together.

## Public status page

Only Cloud Drive and Cloud Storage S3 appear on slug `tdmu-cloud`. The public hostname was published on 2026-11-29 via Nginx :8082. The administration UI remains loopback :3001, accessed through authorized SSH forwarding. Selected protected routes returned 403. See [final security test](FINAL_SECURITY_TEST.md).

Controlled outages and notification delivery are not asserted as tested. Kuma shares the OPS VM and physical host, so whole-host failure can interrupt monitoring itself.

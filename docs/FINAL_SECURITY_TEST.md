# TV1 deployment validation — 2026-11-29

This record supplements TV2's original integration test documentation. It describes observed results only. Public domains and VPN IP addresses are sanitized in repository examples. No new live tests were performed while preparing this file.

## Public Status Page

| Path | Observed HTTP status |
| --- | --- |
| `/` | 302 |
| `/status/tdmu-cloud` | 200 |
| `/api/status-page/tdmu-cloud` | 200 |
| `/api/status-page/heartbeat/tdmu-cloud` | 200 |
| `/dashboard` | 403 |
| `/login` | 403 |
| `/socket.io/` | 403 |

All seven selected checks matched expectations. The local root redirect returned `Location: /status/tdmu-cloud` after the Nginx fix. This is not a comprehensive proxy bypass or URI normalization test.

## Security Center

- Origin curl with explicit CA and hostname resolution: TLS verify result 0, HTTP 200.
- Browser access through the published HTTPS hostname: TV1 Admin reached the dashboard and both nodes showed Online.
- Four unauthenticated HTTPS paths (`/`, `/login`, `/api/infrastructure/status`, `/api/garage/status`) returned HTTP 302. The root response redirected to the Cloudflare Access login service. This verifies edge interception for those paths, not independent JWT rejection at the tunnel.
- Database integrity check: `ok`; four accounts (two admin, two viewer). Two original accounts had MFA on, two newly created TV1 accounts had MFA off at this observation. The new Viewer account was created, but its domain login was not independently confirmed in this record.

## VPN TCP reachability

From the TV1 laptop, the following TCP connections could not be established using the bounded connection test. The result is limited to that source, destination and time; a timeout or refusal alone does not identify which filtering layer blocked it.

| Destination | Port | Observation |
| --- | ---: | --- |
| APP MariaDB | 3306 | Not reachable |
| APP Redis | 6379 | Not reachable |
| APP Nextcloud origin | 8080 | Not reachable |
| OPS Gunicorn | 8090 | Not reachable |
| OPS Kuma admin | 3001 | Not reachable |
| OPS Garage RPC | 3901 | Not reachable |
| OPS Garage Admin | 3903 | Not reachable |

The permitted SSH ports on both VMs, OPS 8443 and OPS 8082 were reachable in the post-boot check. TV1's S3 access on TCP 3900 is intentional for the lab and was not included in this deny test.

## Host audit

Both VM firewalls were active and Fail2ban listed the sshd jail. Both reported zero failed systemd units after the logrotate fix. Effective global SSH output at the audit: public-key and password authentication enabled, empty passwords disabled, root password authentication prohibited, MaxAuthTries 6. Root key access may still be permitted. Per-user Match blocks were not independently tested.

The reviewed Tailscale grants did not grant all ports. They retained LAB 4 rules. See [policy reference](../deployment/tailscale/README.md). UFW default policy, netfilter ordering and an independent hypervisor/router firewall were not fully verified.

## Scope of further acceptance

Independent outside-VPN/4G checks, an unapproved Access email, invalid/expired JWT, TV1 Viewer login, controlled quota overflow, controlled DOWN/UP and notification delivery, file-integrity tests after boot, and integrated restore require separate evidence. Do not turn these into passing results merely by recording expected behavior. Rotate previously exposed credentials before real-world use; this documentation does not claim rotation or full penetration testing.

# End-to-End Integration Testing

Test date: 2026-11-28. This matrix records the original integration scope, not a fresh repository deployment.

| ID | Test | Result |
|---|---|---|
| INT-01 | System connectivity | 8/8 PASS |
| INT-02 | Nextcloud and Garage integration | 6/6 PASS |
| INT-03 | User, group and quota configuration | PASS |
| INT-04 | File sharing and read-only access | PASS |
| INT-05 | Sharing revocation | PASS |
| INT-06 | Security Center Admin | 8/8 PASS |
| INT-07 | Security Center Viewer | 7/7 PASS |
| INT-08 | MFA authentication | PASS |
| INT-09 | Administrative audit logs | PASS |
| INT-10 | Infrastructure monitoring | 3/3 PASS |
| INT-11 | Garage monitoring | 4/4 PASS |
| INT-12 | Uptime Kuma monitors | 4/4 UP |
| INT-13 | Restricted status page | 3/3 PASS |
| INT-14 | Endpoint access control | 10/10 PASS |
| INT-15 | Internal TCP port restrictions | 8/8 PASS |
| INT-16 | Firewall and service audit | PASS |

## File Integrity Test

A randomly generated 10 MiB file was uploaded and downloaded through Nextcloud. Garage's Nextcloud bucket increased from approximately 10.4 MiB to 20.4 MiB, with object count 98 to 99. The original and downloaded SHA256 checksums matched.

## Security Verification

Unauthenticated protected APIs returned HTTP 401; restricted Kuma routes returned HTTP 403. Eight selected internal service ports were not reachable from the remote test client. Both VMs reported active UFW and no failed systemd units at the time of this test.

## Subsequent Validation (2026-11-29)

Host-assisted VM startup and backup catch-up, origin certificate trust with explicit CA/SAN, public status route restrictions, Cloudflare Access redirects and seven TV1 TCP reachability checks were recorded separately in [Cold Boot Test](COLD_BOOT_TEST.md) and [Final Security Test](FINAL_SECURITY_TEST.md). The latter does not independently verify invalid/expired JWT rejection or an unapproved Access email.

## Test Limitations

Quota overflow, pre-sharing privacy as a separate test, deliberate outages and notification delivery, file integrity after cold boot, and full integrated disaster recovery are outside the recorded evidence. The sanitized repository has not been independently redeployed and subjected to the complete matrix. See [rebuild checklist](REBUILD_CHECKLIST.md).

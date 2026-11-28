# End-to-End Integration Testing

Test date: 2026-11-28.

## Integration Test Matrix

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

A randomly generated 10 MiB file was uploaded through
Nextcloud and downloaded to the client.

The Garage Nextcloud bucket increased from approximately
10.4 MiB to 20.4 MiB.

The object count increased from 98 to 99.

The SHA256 checksums of the original and downloaded files
matched.

## Security Verification

Unauthenticated protected APIs returned HTTP 401.

Restricted Uptime Kuma routes returned HTTP 403.

Eight tested internal service ports were inaccessible
directly from the remote test client.

Both VMs reported active UFW and zero failed systemd units.

## Test Limitations

These are observed results from the laboratory environment.

Quota enforcement beyond the configured storage limit,
pre-sharing privacy as a separate test, trusted certificate
validation for Security Center and deliberate service outage
testing remain unverified.

The sanitized repository has not been independently
redeployed and subjected to the complete test matrix.

Full cold boot testing remains pending.

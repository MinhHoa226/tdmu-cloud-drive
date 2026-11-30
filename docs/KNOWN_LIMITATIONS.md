# Known Limitations

- One physical laptop, one Garage node (replication factor 1); no HA. Resources and storage are limited.
- Full two-VM disaster recovery and restore directly from off-host archives have not been rehearsed; off-host transfer is manual.
- The 2026-11-29 cold boot confirmed VM startup and persistent backup catch-up. Logrotate readiness was fixed and manually rechecked; a second cold boot of that fix is not recorded.
- The three HTTPS hostnames were published. The Security Center origin certificate verification and selected Access redirects were observed. Unauthorized-email and invalid/expired JWT tests are separate checks.
- Previously exposed deployment credentials require rotation; two new TV1 accounts had MFA off at the last audit. SSH passwords were still enabled. Audit logs are not tamper-proof. No comprehensive penetration test or independent outer firewall verification is claimed.
- Intentional service outage/recovery alerts and notification delivery remain unverified. Unsigned S3 HTTP 403 proves endpoint reachability only.
- Sanitized templates require adaptation. A complete fresh deployment from this repository has not been independently verified. Moving image tags and environment-specific backup IDs/paths must be reviewed before reuse.
- Quota settings were verified, but controlled quota overflow was not tested. Post-boot application file-integrity testing requires separate evidence.

Evidence: [Cold boot](COLD_BOOT_TEST.md), [final security checks](FINAL_SECURITY_TEST.md), [integration tests](INTEGRATION_TEST.md).

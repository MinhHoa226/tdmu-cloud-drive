# Rebuild verification checklist

This is an acceptance procedure for a fresh deployment. The original laboratory observations are in the integration, cold boot and final security test records; checkboxes below are not pre-marked as passing.

| Area | Verification and expected result |
| --- | --- |
| VM and network | Two guests, correct addresses/routes, private link and authorized VPN SSH; OPS starts before APP |
| Storage | `/srv/garage` mounted on the dedicated disk; layout healthy; intended bucket quota and least-privilege key |
| Nextcloud | `occ status` installed, maintenance off, no pending DB upgrade; S3 class configured; DB/Redis healthy |
| Integrity | Upload/download a new test file; compare SHA256; confirm Garage objects increase |
| Users | Confirm groups, quotas and sharing; test read-only share and revocation; controlled quota overflow separately |
| Access | Public drive/status HTTPS; unauthenticated Security Center requests intercepted by Access; denied identity and approved identity tests |
| Origin TLS | Verify the configured certificate trust and SAN without `-k`; do not disable TLS verification |
| Roles | Admin and Viewer accounts have expected backend permissions; MFA and audit evidence checked |
| Network controls | UFW active, grants scoped, expected SSH reachable; internal ports 3306/6379/8080/8090/3001/3901/3903 not reachable from selected unauthorized sources |
| Monitoring | Four monitors UP, two displayed publicly; metrics refresh and protected status routes denied |
| Failure | Controlled, agreed outage and recovery only in a safe environment; record detection and notifications separately |
| Backup | Manual daily backup success, manifests valid, retention dry run, timer enabled and active |
| Restore | Restore into isolated resources; compare data and verify application-level consistency before any production recovery |
| Startup | Controlled host boot, correct guest ordering, service recovery, persistent timer catch-up, no failed units |
| Secrets | No live .env, S3 config, tokens, private keys, databases or backup archives in Git; scan directory and history |

## Repository verification (Windows / PowerShell)

From the repository root with Git and Gitleaks installed:

```powershell
git status --short
git diff --check
gitleaks dir . --redact=100 --no-banner --exit-code 1
# Stop if the scan reports a finding. Review without exposing its value.
gitleaks git . --redact=100 --no-banner --exit-code 1
# Run history scan again after committing and before pushing.
```

Check the exit code of each command. Review actual changes before commit; do not add secret scan reports or backup files. Both contributors already appear in repository history. A successful scanner result is not proof that all secrets are absent. Any previously exposed production credentials require rotation; deleting a file from Git does not revoke credentials.

## Scope

The repository contains references and commands for reconstruction. This checklist does not certify a clean deployment, complete disaster recovery, a penetration test, or availability outside the original laboratory conditions. Record new observations only after performing the corresponding test.

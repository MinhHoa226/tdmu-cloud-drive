# Security Design

## Network Security

- UFW is enabled on both VMs.
- Remote SSH access is restricted through Tailscale.
- Internal database and cache ports are not published.
- Garage S3 access is restricted to authorized sources.
- Garage RPC and administrative interfaces use loopback.
- Gunicorn and Uptime Kuma administration use loopback.
- Nginx limits access to selected status page routes.

## Security Center Roles

| Capability | Admin | Viewer |
|---|---|---|
| Dashboard | Yes | Yes |
| Infrastructure monitoring | Yes | Yes |
| Garage monitoring | Yes | Yes |
| Fail2Ban status | Yes | Yes |
| Unban and brute-force reset | Yes | No |
| Nextcloud and OPS logs | Yes | No |
| Administrative audit logs | Yes | No |

Authorization is enforced in the backend as well as
the user interface.

## Authentication

The Security Center uses password hashing and TOTP MFA.

Authentication includes failed-login handling,
temporary account locking, TOTP replay protection
and session expiration.

## Command Execution

Administrative operations use restricted command wrappers,
fixed command arguments and SSH forced-command restrictions.

Production wrappers are owned by root and must not be
writable by the application service account.

SSH host verification is required.

## Application Security

- CSRF validation for protected requests.
- Role-based authorization.
- Output escaping in log rendering.
- Restricted response caching.
- Administrative audit logging.
- Trusted reverse-proxy handling.

## Audit Logs

Audit records include actor, action, target, source,
timestamp, result and additional details.

Logs assist accountability but are not a tamper-proof
external audit system.

## Credential Handling

Never publish real passwords, S3 secrets, tunnel tokens,
private SSH keys, MFA secrets or application databases.

Previously exposed deployment credentials must be
rotated before real-world use.

## Verification Scope

Functional authorization and endpoint restrictions
were tested. This does not constitute a comprehensive
penetration test or formal security certification.

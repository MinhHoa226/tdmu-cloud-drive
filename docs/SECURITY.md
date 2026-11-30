# Security Design

## Network Security

- UFW is enabled on both VMs; Tailscale grants restrict VPN access.
- SSH administration uses Tailscale; Security Center uses private inter-VM SSH for restricted commands.
- Database/cache ports are not published. Garage S3 is restricted to authorized sources; RPC/admin, Gunicorn and Kuma administration use loopback.
- Nginx exposes selected status page routes only.

## Public access

Cloud Drive and the restricted status page use Cloudflare HTTPS and Tunnel. Security Center uses Cloudflare Access with an email allow policy, JWT validation configured at the tunnel, and origin TLS with trusted CA and matching SAN. The direct Tailscale path to port 8443 remains subject to VPN grants and application login, not Cloudflare Access. The origin trust check and unauthenticated redirects were observed; denial of an unapproved email and invalid/expired JWT require separate tests. See [Cloudflare deployment](CLOUDFLARE_DEPLOYMENT.md).

## Security Center Roles

| Capability | Admin | Viewer |
|---|---|---|
| Dashboard | Yes | Yes |
| Infrastructure monitoring | Yes | Yes |
| Garage monitoring | Yes | Yes |
| Fail2ban status | Yes | Yes |
| Unban and brute-force reset | Yes | No |
| Nextcloud and OPS logs | Yes | No |
| Administrative audit logs | Yes | No |

Authorization is enforced in the backend and interface.

## Authentication and application security

Password hashing, optional TOTP, failed-login handling, temporary account locking, replay protection and session expiration are implemented. CSRF validation, output escaping, restricted caching, administrative audit logging and trusted reverse-proxy handling support application security. Two original accounts had MFA enabled; two newly created TV1 accounts had MFA off at the last audit. Direct VPN login does not inherit the Cloudflare Access gate.

## Command Execution

Restricted wrappers use allowlisted actions and arguments and SSH forced-command restrictions. Production wrappers and their parent directories must not be writable by the application account. SSH host verification is required. The service account must not have Docker group membership or unrestricted sudo. See [deployment guide](DEPLOYMENT_GUIDE.md).

## Audit Logs and credentials

Audit records include actor, action, target, source, timestamp, result and detail. They are not a tamper-proof external audit system. Never publish passwords, S3 secrets, tunnel tokens, private keys, MFA secrets, databases or backup archives. Previously exposed credentials require rotation before real-world use.

## Verification scope

Functional authorization and endpoint restrictions were tested. Outer hypervisor/router firewall verification, Docker/Tailscale netfilter ordering, and comprehensive penetration testing are not claimed. See [final security test](FINAL_SECURITY_TEST.md) for observed results.

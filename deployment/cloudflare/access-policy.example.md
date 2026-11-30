# Security Center Access policy (sanitized reference)

| Setting | Recorded design |
| --- | --- |
| Application | TDMU Security Center |
| Type | Self-hosted |
| Destination | security.example.com (entire hostname) |
| Policy | TDMU Security Access |
| Action | Allow |
| Include | Explicitly approved email identities only |
| Login method | One-time PIN (email) |
| Policy/application session | 24 hours |
| Instant authentication | On |
| Tunnel JWT validation | Protect with Access enabled, matching team and AUD |

Use the actual approved identities; personal emails are not stored in Git. Do not use Everyone or Bypass. Confirm email delivery and access authorization for each intended administrator or viewer. The application's own username/password, RBAC and enrolled TOTP remain separate from Cloudflare email OTP. The project did not enable the separate Cloudflare MFA feature at the recorded configuration point.

Unauthenticated requests from TV1 to four selected paths were redirected to the Access login endpoint. The TV1 Admin successfully reached the application dashboard. The result does not independently validate denial of an unapproved email, expired or incorrect JWT, or every possible origin access path. The Tailscale HTTPS route is separate and does not pass through Cloudflare Access.

Do not delete the Access application while leaving the administrative hostname published. If removing the service, remove/disable its published route first and verify the exposure has ended. Keep actual tunnel tokens, team details and private keys outside this repository.

# Tailscale access policy reference

The [example policy](grants.example.jsonc) records the policy reviewed by TV1 on 2026-11-29. It is a sanitized snapshot, not a request to change a running tailnet. Placeholder addresses follow the repository convention: APP `100.64.0.10`, OPS `100.64.0.20`, TV1 `100.64.0.30`. They are illustrative, not assigned addresses. Replace them and the example email identities with values from the actual tailnet in a private working copy.

- Existing LAB 4 management rules are retained: admin HTTPS/RDP, operator/viewer HTTPS.
- Admin and shared users can reach SSH on both project VMs and ports 8443/8082 on OPS. Admin also reaches APP HTTPS.
- Garage S3 TCP 3900 is granted to APP and the TV1 laptop only. No direct grant to shared users for S3.
- The `ssh` section represents the pre-existing Tailscale SSH policy; normal OpenSSH on the VMs is distinct. This does not assert Tailscale SSH is enabled.
- `autogroup:shared` is not a named TV2-only identity. Review machine sharing recipients. TV2 has authorized OS sudo access; network grants do not restrict all actions available to an OS administrator.
- Existing Funnel permission is retained, but the project uses Cloudflare Tunnel for public web access. Permission does not establish that Funnel is active.
- Direct VPN access to OPS HTTPS bypasses the Cloudflare Access edge. Application authentication and RBAC still apply.

Do not remove unrelated LAB rules or disable password authentication before validating alternate access. Review and test any actual policy change in the Tailscale editor. The example itself was not applied to production.

# Demonstration Guide

1. Explain two VMs, the NAT/private networks and separate Cloudflare and Tailscale paths.
2. Sign in to Cloud Drive with a test account; upload/download a test file, compare SHA256, demonstrate read-only sharing and revocation.
3. Show Garage node, bucket usage and object count; explain that file content is stored as objects and metadata in MariaDB.
4. Demonstrate Cloudflare Access, application Admin authentication (use an enrolled MFA account), and monitoring/logs. Show a separate Viewer with restricted operations.
5. Present four Kuma monitors and the public status page showing only two services. Explain why the admin dashboard is private.
6. Show backup timers, checksums and isolated component recovery results. Present the recorded cold boot, backup catch-up and logrotate fix rather than interrupting production during the demo.
7. Explain known limitations and distinguish observed test evidence from expected behavior.

Never expose passwords, tokens, private keys or TOTP secrets in demonstrations. Use [rebuild checklist](REBUILD_CHECKLIST.md) and [known limitations](KNOWN_LIMITATIONS.md) for acceptance context.

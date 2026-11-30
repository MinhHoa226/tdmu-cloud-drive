# Changelog

## 2026-11-30 — Repository finalization

- Synchronized baseline documentation with the TV1 deployment evidence.
- Added fresh-install S3 Compose override and optional PHP configuration reference.
- Added firewall command reference with dry-run default, APP sudoers and restricted SSH key example.
- Improved portable Tailscale readiness and documented safe rebuild order and validation.
- Preserved historical test scope; no new production changes or complete rebuild are asserted.

## 2026-11-29 — Infrastructure validation (TV1 and TV2)

- Set OPS startup delay to 30 seconds and APP to 120 seconds; observed correct startup order.
- Verified persistent backup timer catch-up on both VMs.
- Added logrotate/Fail2ban readiness drop-ins and confirmed successful manual re-run.
- Published Status Page and Security Center; configured Access and trusted origin certificate settings.
- Corrected public status redirect and recorded HTTP/TCP access checks.

## 2026-11-28 — Initial operational release

- Added Garage and infrastructure monitoring, Admin/Viewer monitoring access, MFA replay protection, CSRF, log filtering, audit logging and Viewer provisioning.
- Deployed Uptime Kuma with four monitors, restricted Nginx status routes and stable Docker networking.
- Created coordinated APP/Garage backups, verified isolated MariaDB and Garage sample recovery, checked SQLite databases, configured persistent timers and retention, verified off-host SHA256.
- Verified Nextcloud upload/download, sharing/revocation, Admin/Viewer behavior and endpoint/port restrictions.

See [known limitations](docs/KNOWN_LIMITATIONS.md) for remaining verification scope.

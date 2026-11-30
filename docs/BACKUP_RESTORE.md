# Backup and Recovery

## Backup Policy

| Data | Schedule | Retention |
|---|---|---|
| MariaDB | Daily 02:00 | 7 verified backups |
| Security Center and Kuma databases | Daily 02:15 | 7 verified sets |
| Coordinated APP and Garage backup | Manual | Preserved |
| Off-host backup | Manual | Preserved |

Schedules use Asia/Ho_Chi_Minh time. Systemd timers use Persistent=true. Both timers caught up successfully after the 2026-11-29 host-assisted boot; see [Cold Boot Test](COLD_BOOT_TEST.md).

## Backup Integrity

The workflow uses readiness checks, locks, database integrity checks where applicable, archive validation, SHA256 manifests and retention of seven verified daily sets. Invalid candidates are preserved for review; retention does not remove coordinated full backups.

## Coordinated Full Backup

Stop application writes before backing up MariaDB and Nextcloud configuration. Stop Garage before creating its storage archive. Restart Garage and confirm readiness before restoring normal Nextcloud service. This assumes no independent S3 writers modify storage during the window. The full backup scripts retain a historical fixed ID and hostname/path guards; review and adapt them to each new coordinated backup, never execute them blindly.

## Recovery Order

1. Verify backup manifests and archive integrity.
2. Prepare an isolated recovery environment.
3. Restore Garage storage and metadata; verify layout and bucket access.
4. Restore MariaDB in a separate database instance.
5. Restore Nextcloud files/configuration and adapt credentials/connectivity.
6. Verify application consistency before enabling writes.
7. Restore Security Center and Kuma databases; run functional checks.

This is a recovery procedure, not an assertion that a full two-VM recovery has been rehearsed.

## Verified Recovery Results (2026-11-28)

| Test | Result |
|---|---|
| Coordinated backup checksums | 22/22 PASS |
| MariaDB restore | 140 tables verified |
| Garage bucket listing | 98 Nextcloud objects + 1 public-docs object |
| Garage sample object reads | 2/2 PASS |
| Security Center SQLite integrity | PASS |
| Uptime Kuma SQLite integrity | PASS |
| Off-host archive checksums | 7/7 PASS |

Restore tests used isolated resources. SQLite was verified at the database level; full application recovery was not tested. A separate Windows computer held the seven exported archives. Protect them with restricted access and encryption at rest; never commit them to Git.

## Remaining Verification

- Full two-VM disaster recovery rehearsal.
- Recovery directly from off-host archives.
- Automated periodic off-host transfer.

See [rebuild checklist](REBUILD_CHECKLIST.md) and [known limitations](KNOWN_LIMITATIONS.md).

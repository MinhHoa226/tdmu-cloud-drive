# Backup and Recovery

## Backup Policy

| Data | Schedule | Retention |
|---|---|---|
| MariaDB | Daily 02:00 | 7 verified backups |
| Security Center and Kuma databases | Daily 02:15 | 7 verified sets |
| Coordinated APP and Garage backup | Manual | Preserved |
| Off-host backup | Manual | Preserved |

Schedules use Asia/Ho_Chi_Minh time.

Systemd timers use Persistent=true to support catch-up
after missed schedules.

## Backup Integrity

The backup workflow includes:

- Service readiness checks.
- Locking against concurrent backups.
- Database integrity checks where applicable.
- Archive validation.
- SHA256 manifests.
- Retention of seven verified daily backup sets.
- Preservation of invalid backup candidates for review.

Retention does not remove coordinated full backups.

## Coordinated Full Backup

Stop application writes before backing up MariaDB
and Nextcloud configuration.

Stop Garage before creating its storage archive.

Restart Garage and confirm readiness before restoring
normal Nextcloud service.

The process assumes that independent S3 writers are
not modifying the storage during the backup window.

## Recovery Order

1. Verify backup manifests and archive integrity.
2. Prepare an isolated recovery environment.
3. Restore the Garage storage and metadata.
4. Verify the Garage layout and bucket access.
5. Restore MariaDB into a separate database instance.
6. Restore Nextcloud files and configuration.
7. Reconfigure deployment credentials and connectivity.
8. Verify application consistency before enabling writes.
9. Restore Security Center and Kuma databases.
10. Run functional integration tests.

This is the recommended recovery order, not an assertion
that a complete two-VM recovery has already been rehearsed.

## Verified Recovery Results

| Test | Result |
|---|---|
| Coordinated backup checksums | 22/22 PASS |
| MariaDB restore | 140 tables verified |
| Garage bucket listing | 98 Nextcloud objects + 1 public-docs object |
| Garage sample object reads | 2/2 PASS |
| Security Center SQLite integrity | PASS |
| Uptime Kuma SQLite integrity | PASS |
| Off-host archive checksums | 7/7 PASS |

Restore tests were isolated from production workloads.

SQLite restoration was verified at the database level;
full application recovery was not tested.

## Off-host Backup

A separate Windows computer holds a verified copy of
the seven exported backup archives.

Backup archives contain sensitive information and must
never be committed to the source repository.

Protect them with restricted access and encryption at rest.

## Remaining Verification

- Full two-VM disaster recovery rehearsal.
- Recovery directly from off-host archives.
- Actual missed-schedule catch-up after cold boot.
- Automated periodic off-host transfer.

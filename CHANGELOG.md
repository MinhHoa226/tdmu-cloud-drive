# Changelog

## 2026-11-28

### Security Center

- Added Garage S3 monitoring.
- Added APP and OPS infrastructure monitoring.
- Implemented shared monitoring access for Admin and Viewer.
- Hardened authentication, MFA replay protection and CSRF.
- Improved Nextcloud and OPS log filtering.
- Improved administrative audit logging.
- Added Viewer account provisioning.

### Availability Monitoring

- Deployed Uptime Kuma.
- Configured four service monitors.
- Implemented a restricted status page through Nginx.
- Configured stable Docker networking for monitoring.

### Backup and Recovery

- Created a coordinated APP and Garage backup set.
- Tested MariaDB restoration in an isolated container.
- Tested Garage metadata restoration and sample object reads.
- Verified Security Center and Uptime Kuma SQLite backups.
- Configured persistent systemd backup timers.
- Implemented retention for seven verified daily backups.
- Verified off-host backup using SHA256.

### Integration Testing

- Verified Nextcloud upload and download through Garage.
- Verified file sharing and access revocation.
- Verified Admin and Viewer functionality.
- Verified endpoint access restrictions.
- Verified internal service port restrictions.

### Pending

- Full cold boot verification.
- Final public-domain configuration for operations websites.
- Clean-environment deployment rehearsal.

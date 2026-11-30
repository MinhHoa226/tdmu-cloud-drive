# Team Responsibilities and Handover

| Member | Responsibilities |
| --- | --- |
| TV1 (`PLprvno1`) | Physical host, Hyper-V, network, initial Nextcloud/Garage infrastructure, Tailscale policy, Cloudflare publication, origin TLS/Access, coordinated cold boot and final checks |
| TV2 (`MinhHoa226`) | Remote VM operations, Security Center development and hardening, monitoring, restricted status page, backup automation, component restore, integration tests and initial repository |

## Technical records

TV2's initial release contains application code and configuration references. TV1's subsequent commits add Hyper-V startup, logrotate fixes, network/access references, Cloudflare documentation and validation records. Both contributors are represented in the Git history.

TV2-01 through TV2-07: operational features implemented. TV2-08: host-assisted startup and backup catch-up observed on November 29, with logrotate manually rechecked after the fix. TV2-09: component recovery and backup integrity verified within documented scope. TV2-10: functional integration checks recorded. TV2-11: sanitized repository published; this documentation update improves rebuild guidance. TV2-12: report and demonstration activities are outside this technical record.

## Operational handover procedure

Provide repository access, explain the deployment and recovery guide, transfer credentials only through an authorized private channel, and protect off-host backups with restricted access and encryption at rest. Verify manifests before use. Do not store production secrets or archives in Git. Confirm ownership of administrative accounts and recovery access separately.

See [TV1 update](TV1_DEPLOYMENT_UPDATE.md), [backup and recovery](BACKUP_RESTORE.md) and [rebuild checklist](REBUILD_CHECKLIST.md).

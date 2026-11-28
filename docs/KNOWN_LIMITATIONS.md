# Known Limitations

## Infrastructure

- All production VMs share one physical laptop.
- Garage has one node and replication factor 1.
- Host failure may interrupt the entire service.
- VM resources and storage capacity are limited.

## Recovery

- Full two-VM disaster recovery has not been rehearsed.
- Off-host copies were checksum verified but not restored.
- Off-host transfer is manual.
- Actual persistent-timer catch-up remains unverified.

## Security

- Full penetration testing has not been performed.
- Security Center certificate trust requires verification.
- Previously exposed deployment credentials require rotation.
- Audit logs are not tamper-proof external records.

## Monitoring

- Deliberate service outage and recovery alerts remain untested.
- S3 availability monitoring does not verify object integrity.

## Deployment

- Cold boot verification is pending.
- Public domains for the operations websites are pending.
- Sanitized configuration templates require adaptation.
- Full deployment from this repository remains unverified.
- Full backup scripts contain environment-specific paths
  and backup identifiers that require review.

## Functional Testing

- Storage quota configuration was verified, but exceeding
  the configured limit was not tested.

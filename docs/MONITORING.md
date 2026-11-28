# Monitoring

## Infrastructure Monitoring

The Security Center collects information from both VMs:

- CPU usage.
- RAM and swap usage.
- Disk usage.
- Uptime.
- Container and service state.

Infrastructure data refreshes approximately every 30 seconds
when the monitoring interface is active.

## Garage Monitoring

The Garage monitoring module reports:

- Node and layout status.
- Bucket usage and object count.
- Storage filesystem usage.
- S3 request and error counters.

Garage information refreshes approximately every 60 seconds.

Request counters are cumulative process metrics and must
not be interpreted as successful requests only.

## Uptime Kuma

| Monitor | Purpose |
|---|---|
| Cloud Drive | Public HTTPS application check |
| Security Center | Private HTTPS availability check |
| Cloud Storage S3 | Restricted S3 endpoint response |
| CLOUD-APP Connectivity | TCP SSH connectivity |

All four monitors were confirmed UP during integration testing.

The S3 monitor accepts HTTP 403 from an unsigned request.
It verifies endpoint availability, not authenticated
object reads or writes.

## Status Page

Only Cloud Drive and Cloud Storage S3 are displayed
on the restricted status page.

Security Center and APP connectivity remain internal.

The Kuma administration interface is accessible through
an authorized SSH tunnel rather than the status page proxy.

Public-domain publication of the status page is pending.

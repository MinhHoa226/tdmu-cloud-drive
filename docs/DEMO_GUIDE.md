# Demonstration Guide

## 1. Architecture

Introduce CLOUD-APP and CLOUD-OPS.

Explain the separation of application services,
object storage and operational monitoring.

## 2. Cloud Drive

Log in using a test user.

Create a folder and upload a test file.

Download the file and explain SHA256 verification.

Demonstrate internal sharing, read-only access
and sharing revocation.

## 3. Garage Storage

Show the healthy storage node.

Compare bucket usage and object count.

Explain that Nextcloud stores primary objects in Garage.

## 4. Security Center

Demonstrate Admin login with MFA.

Show infrastructure, Garage and security monitoring.

Show application logs and administrative audit logs.

Use a separate Viewer account to demonstrate role restrictions.

## 5. Service Monitoring

Show four active Uptime Kuma monitors.

Open the restricted status page containing two public-facing
service indicators.

Explain why the administration dashboard remains private.

## 6. Backup and Recovery

Show backup schedules and retention policy.

Present the verified component-level recovery results.

Explain the off-host backup and checksum verification.

## 7. Conclusion

Present successful integration tests.

Explain current limitations and pending cold boot verification.

Never display passwords, tokens, private keys or TOTP secrets
during the demonstration.

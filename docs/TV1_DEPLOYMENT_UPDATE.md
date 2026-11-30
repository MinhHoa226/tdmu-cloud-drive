# TV1 infrastructure and deployment update

This supplementary change set records work performed by TV1 during the project and the coordinated validation on November 28–29, 2026. It builds on TV2's Security Center, monitoring, backup/restore and repository preparation. The existing source and technical documents remain the baseline. This is a retrospective documentation/configuration contribution; it is not a claim that every packaged script was executed during the original deployment.

| Contribution | Repository material |
| --- | --- |
| Nested Hyper-V and virtual networking | [HYPER_V_NETWORK.md](HYPER_V_NETWORK.md), [inventory script](../deployment/hyper-v/inspect-project-network.ps1) |
| Startup order and recovery | [COLD_BOOT_TEST.md](COLD_BOOT_TEST.md), [startup script](../deployment/hyper-v/configure-vm-autostart.ps1) |
| Fail2ban/logrotate ordering | [APP drop-in](../deployment/systemd/cloud-app/logrotate.service.d/fail2ban-ready.conf), [OPS drop-in](../deployment/systemd/cloud-ops/logrotate.service.d/fail2ban-ready.conf) |
| Network access control | [Tailscale policy reference](../deployment/tailscale/README.md) |
| Public routes, Access and origin TLS | [CLOUDFLARE_DEPLOYMENT.md](CLOUDFLARE_DEPLOYMENT.md), [route settings](../deployment/cloudflare/tunnel-config.example.md), [Access policy](../deployment/cloudflare/access-policy.example.md) |
| Relative status redirect | [Nginx reference](../deployment/nginx/tdmu-status) |
| Security acceptance observations | [FINAL_SECURITY_TEST.md](FINAL_SECURITY_TEST.md) |
| Architecture and flow diagrams | [TV1_NETWORK_FLOW.md](diagrams/TV1_NETWORK_FLOW.md) |

## Change record (2026-11-29 deployment)

- Set CLOUD-OPS to start after 30 seconds and CLOUD-APP after 120 seconds; confirmed both running after the controlled host restart.
- Verified persistent backup timers caught up successfully on both guests.
- Resolved observed logrotate failure by ordering it after Fail2ban and adding a readiness probe; successful manual re-run was recorded.
- Published Status Page and Security Center, retained the existing Cloud Drive route, and corrected the status redirect.
- Configured Cloudflare Access and origin certificate verification; verified Admin dashboard access and selected unauthenticated redirects.
- Reviewed network policy and recorded blocked TCP connections from TV1.

## Safe reuse

All VPN addresses and public domain names in the added configuration examples are illustrative. Do not apply them to a running server without adapting and reviewing actual settings. The original deployment commands and results are distinguished from newly packaged reference scripts. Existing documents reflect the earlier baseline; this supplement records subsequent changes. No real credentials, personal email addresses, raw logs, databases, backup archives or private keys are included. Full acceptance and independent redeployment are outside the evidence recorded here.

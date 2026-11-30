# Cloudflare Tunnel routes (sanitized reference)

TV1 completed publication of the two OPS websites on 2026-11-29. The existing APP route was retained. These are Dashboard configuration values, not a cloudflared token or a runnable configuration file. `example.com` and the VPN addresses below are illustrative.

| Tunnel | Public hostname | Service URL |
| --- | --- | --- |
| cloud-app-tunnel | drive.example.com | http://127.0.0.1:8080 |
| cloud-ops-tunnel | status.example.com | http://127.0.0.1:8082 |
| cloud-ops-tunnel | security.example.com | https://100.64.0.20:8443 |

Set the route path to empty for each hostname. Use the OPS connector for both OPS routes. Do not publish Kuma's loopback admin port 3001 or Gunicorn port 8090 directly. Do not expose Garage RPC/Admin endpoints.

## Security route additional settings

| Setting | Reference value |
| --- | --- |
| Origin Server Name | cloud-ops (replace with actual certificate SAN) |
| CA Pool | `/etc/ssl/certs/ssl-cert-snakeoil.pem` on the OPS connector |
| Disable TLS certificate verification | Off |
| Match SNI to host | Off |
| Use HTTP/2 to origin | Off |
| Protect with Access | On |
| Team name | Actual Zero Trust team name (retrieve privately) |
| Application Audience (AUD) | Actual AUD for the Security Center application (retrieve privately) |

Create and confirm the Access application and allow policy **before** publishing the Security Center route. See [access policy](access-policy.example.md). Ensure the origin certificate is trusted by the connector and that the SAN matches the configured origin server name. The CA file is a public certificate, not its private key; no certificate/key material is included here. Never disable verification as a workaround for a mismatched SAN or trust failure.

## Status route

The status route points to Nginx 8082, not to the Kuma admin UI. TV1 added `absolute_redirect off;` to the status virtual host so the root redirect remains relative. The observed corrected location was `/status/tdmu-cloud`.

The repository's Nginx reference includes this directive. On an existing server it is sufficient to back up the current site configuration, add the directive in the appropriate server block, run `nginx -t`, reload only after validation, and verify the redirect. Do not deploy a sanitized file with placeholder VPN addresses to a live server.

# Public web deployment and origin verification

TV1 retained the Cloud Drive route and added Status Page and Security Center routes through the OPS connector. See the [route reference](../deployment/cloudflare/tunnel-config.example.md) and [Access policy reference](../deployment/cloudflare/access-policy.example.md).

## Connection paths

- Cloud Drive: browser HTTPS -> Cloudflare -> APP connector -> HTTP loopback 8080.
- Status Page: browser HTTPS -> Cloudflare -> OPS connector -> Nginx loopback 8082 -> Kuma loopback 3001 (selected public paths only).
- Security Center: browser HTTPS -> Cloudflare Access -> OPS connector with Access JWT validation -> Nginx HTTPS 8443 -> Gunicorn loopback 8090.
- SSH: authorized TV1/TV2 devices use Tailscale directly; this traffic does not traverse Cloudflare.

## Origin TLS check

The following reference command illustrates the method used by TV1; replace the sanitized hostname and VPN address with actual values before running on OPS. The certificate file must exist and match the origin.

```bash
curl -sS --max-time 10 \
  --cacert /etc/ssl/certs/ssl-cert-snakeoil.pem \
  --resolve cloud-ops:8443:100.64.0.20 \
  -o /dev/null -w 'TLS VERIFY: %{ssl_verify_result}\nHTTP: %{http_code}\n' \
  https://cloud-ops:8443/login
```

The actual origin check on 2026-11-29 returned TLS verify result 0 and HTTP 200. The origin uses a self-signed certificate explicitly trusted by the connector, not a public Let's Encrypt origin certificate. Public browser HTTPS and connector-to-origin TLS are distinct.

## Status redirect correction

A root request originally returned an absolute loopback URL. After backup, TV1 added `absolute_redirect off;` to the Nginx status server block, validated configuration and reloaded. A repeated check returned a relative Location header. Public status/API and deny-path results are recorded in [FINAL_SECURITY_TEST.md](FINAL_SECURITY_TEST.md).

## Account handling

TV1 created separate Admin and Viewer accounts using the existing account tools, leaving TV2 accounts intact. Run account utilities using the service identity and authorized local access, not as root executing writable application code. Use distinct passwords, keep TOTP seeds private, and enroll MFA on administrator accounts. Do not place account database files or credentials in Git.

Cloudflare Access controls entry via the public Security Center hostname. It does not replace application RBAC, does not apply to direct Tailscale HTTPS, and does not establish the identity of a local application account. The recorded audit source IP may represent the connector rather than the Internet client.

## Cloudflare DNS API Token Issue (525 SSL Handshake Failed)

A common cause of Cloudflare 525 SSL Handshake Failed errors when Caddy is set up for automatic TLS with Let's Encrypt using the Cloudflare DNS challenge is a missing or invalid `CADDY_CLOUDFLARE_API_TOKEN` environment variable.

**Symptoms:**
- `curl -I https://yourdomain.com` returns `HTTP/2 525`.
- Caddy logs (`journalctl -u caddy`) show errors like `API token '' appears invalid; ensure it's correctly entered and not wrapped in braces nor quotes` or `provision dns.providers.cloudflare: API token: unexpected end of JSON input`.

**Cause:**
Caddy uses the Cloudflare DNS API to prove domain ownership to Let's Encrypt for certificate issuance. If the `CADDY_CLOUDFLARE_API_TOKEN` environment variable is not set or contains an invalid token, Caddy cannot complete the DNS challenge, leading to SSL certificate acquisition/renewal failure.

**Resolution:**
1.  **Generate a Cloudflare API Token:**
    *   Go to Cloudflare Dashboard (https://dash.cloudflare.com/) -> My Profile (top right) -> API Tokens -> Create Token.
    *   Use the "Edit zone DNS" template for simplicity. Ensure it has at least `Zone / DNS / Edit` and `Zone / Zone Settings / Read` permissions for the relevant domain(s) (e.g., `privseai.com` and all subdomains).
2.  **Set Environment Variable:** Add or update the `CADDY_CLOUDFLARE_API_TOKEN` in your Caddy environment (e.g., in `/etc/default/caddy` for systemd, or in a `.env` file if Caddy is managed via Docker Compose) with the generated token.
    ```bash
    # Example for /etc/default/caddy (for systemd service)
    # CADDY_CLOUDFLARE_API_TOKEN="YOUR_ACTUAL_CLOUDFLARE_API_TOKEN"
    ```
3.  **Restart Caddy Service:** After setting the environment variable, restart Caddy to pick up the new token and re-attempt certificate provisioning.
    ```bash
    sudo systemctl restart caddy
    ```

**Verification:**
- Check Caddy logs for successful certificate issuance: Look for `certificate obtained successfully` and no `API token invalid` errors.
- Test the domain with `curl -I https://yourdomain.com` to ensure it returns `HTTP/2 200` (or `3xx` for redirects) and no 525 errors.

---


Quick debug sequence when a site behind Caddy + Cloudflare returns TLS/connection errors.

## 1. DNS Layer Check

```bash
# Public resolution (what the world sees)
dig +short @1.1.1.1 example.com
# → 188.114.96.3 = Cloudflare proxied (orange cloud)
# → 185.55.243.225 = direct unproxied (grey cloud)
# → 127.0.1.1 / other = local hosts override (check /etc/hosts)

# Nameservers
dig +short NS example.com

# Local resolution (what the server sees via /etc/hosts)
cat /etc/hosts | grep example
```

**Interpretation:**
- Cloudflare IPs (188.114.x.x, 104.x.x.x) = proxy ON → Cloudflare terminates TLS, connects to origin
- Server IP directly = proxy OFF → Caddy serves TLS directly to clients

## 2. TLS Certificate Check

```bash
# Via public (through Cloudflare)
echo | openssl s_client -connect example.com:443 -servername example.com 2>&1 | grep "subject=\|issuer="

# Direct to origin IP (bypasses Cloudflare)
echo | openssl s_client -connect SERVER_IP:443 -servername example.com 2>&1 | grep "subject=\|issuer="

# Full cert details
echo | openssl s_client -connect SERVER_IP:443 -servername example.com 2>&1 | openssl x509 -noout -text | grep -A2 "Subject:\|DNS:\|Not Before\|Not After"
```

**What to check:**
- **subject CN**: Does it match the domain being accessed?
- **SAN (DNS: entries)**: Is the domain in the Subject Alternative Names list?
- **Not Before / Not After**: Is the cert still valid?
- **Verify return code**: `0 (ok)` = TLS chain valid
- **Direct vs Cloudflare comparison**: If direct shows the correct cert but Cloudflare shows a different CN, Cloudflare is terminating TLS at edge (normal for proxied domains)

## 3. Caddy Site Block Check

```bash
# List ALL domain blocks across modular configs
grep -h "^[a-z].*\." /etc/caddy/Caddyfile.* 2>/dev/null | sort -u

# Check for a specific domain
grep -rn "^example.com " /etc/caddy/ 2>/dev/null
grep -rn "^example.com" /etc/caddy/Caddyfile.* 2>/dev/null

# Check active configs only (excluding .bak)
grep -hn "^[a-z]" /etc/caddy/Caddyfile.* 2>/dev/null | grep -v ".bak" | sort -u

# Check if a domain exists only in .bak files
grep -l "example.com" /etc/caddy/*.bak 2>/dev/null
```

**Common findings:**
- **Domain not in any active config**: Site block was deleted during refactoring. Check `.bak` files for previous config.
- **Domain only in `.bak`**: Previously worked, was replaced by a subdomain (e.g. `privseai.com` → `api.privseai.com`). Restore from backup or create a new block.
- **Domain with explicit `tls` directive**: May be serving wrong cert. Remove `tls` line to let Caddy auto-provision. See skill main doc for the explicit `tls` override pitfall.

## 4. Cloudflare API Zone Check

When DNS resolves to Cloudflare IPs but the domain might be in a DIFFERENT Cloudflare account than expected:

```bash
# List ALL DNS records in the zone (finds the actual zone)
curl -s -X GET "https://api.cloudflare.com/client/v4/zones/ZONE_ID/dns_records?per_page=100" \
  -H "Authorization: Bearer TOKEN" \
  -H "Content-Type: application/json" | python3 -c "
import sys, json
data = json.load(sys.stdin)
for r in data.get('result', []):
    proxied = '🟠' if r.get('proxied') else '⚪'
    print(f\"{proxied} {r['type']:5} {r['name']} -> {r['content']}\")
print(f'Total: {len(data.get(\"result\", []))} records')
"

# Search for a specific domain across all zones (if multiple zones)
for ZONE in ZONE_ID1 ZONE_ID2; do
  echo "=== Zone $ZONE ==="
  curl -s "https://api.cloudflare.com/client/v4/zones/$ZONE/dns_records?name=target.domain.com" \
    -H "Authorization: Bearer TOKEN" | python3 -c "import json,sys; d=json.load(sys.stdin); print(d if d.get('result') else 'Not found')"
done
```

**When to use:** When `dig` returns Cloudflare IPs but the expected Cloudflare API zone has no matching DNS record. The domain may be in a different Cloudflare account/zone with the same nameservers.

## 5. Root Domain Missing After Subdomain Refactoring

A common scenario: the config was restructured from a single `privseai.com` block (handling everything) into subdomain-specific files like `api.privseai.com`, `app.privseai.com`, etc. The bare `privseai.com` block gets deleted during this split and forgotten.

**Detection:**
```bash
# Bare domain not in grep output means no site block
grep "^privseai.com\b" /etc/caddy/Caddyfile.*

# Check .bak files for the old config
grep -A5 "^privseai.com" /etc/caddy/*.bak 2>/dev/null | head -10
```

**Fix option A — restore redirect to subdomain:**
```caddy
privseai.com {
    redir https://api.privseai.com{uri} 301
}
```

**Fix option B — serve same content as the subdomain:**
```caddy
privseai.com {
    root * /var/www/privseai/build/web
    file_server
}
```

**Fix option C — import shared routes:**
If the subdomain already handles all API routes, use `redir 301` to avoid duplicating route logic.

## Complete Debug Sequence (Template)

```bash
echo "=== DNS ==="
dig +short @1.1.1.1 $DOMAIN

echo "=== TLS via Cloudflare ==="
echo | openssl s_client -connect $DOMAIN:443 -servername $DOMAIN 2>&1 | grep "subject=" | head -1

echo "=== TLS direct to server ==="
echo | openssl s_client -connect $SERVER_IP:443 -servername $DOMAIN 2>&1 | grep "subject=" | head -1

echo "=== Caddy site block ==="
grep -rn "^$DOMAIN\\b" /etc/caddy/Caddyfile* 2>/dev/null | grep -v ".bak"

echo "=== Caddy logs ==="
journalctl -u caddy --since "5 minutes ago" --no-pager 2>&1 | grep -i "error\\|$DOMAIN" | tail -5

echo "=== HTTP test ==="
curl -s -o /dev/null -w "HTTP %{http_code}\\n" -k https://$DOMAIN/ 2>&1
```

### After Fixing the Config: Required Post-Fix Steps

If the issue was a **missing Caddyfile import** or **missing domain block**, simply reloading Caddy may not immediately restore the site. Three post-fix steps are needed:

1. **Wait for Let's Encrypt cert provisioning** — Check Caddy logs for:
   ```
   enabling automatic TLS certificate management
   serviced key authentication
   authorization finalized
   certificate obtained successfully
   ```
   This takes 5-15 seconds after `caddy reload`.

2. **Purge Cloudflare cache** — If the domain is proxied through Cloudflare (orange cloud), it cached the 525/502 error. The new cert is valid but Cloudflare still serves the stale error:
   ```bash
   CF_TOKEN="your-token"
   ZONE_ID="your-zone-id"
   curl -s -X POST "https://api.cloudflare.com/client/v4/zones/$ZONE_ID/purge_cache" \
     -H "Authorization: Bearer $CF_TOKEN" \
     -H "Content-Type: application/json" \
     -d '{"files":["https://yourdomain.com/"]}'
   ```

3. **Restart the upstream application container** — Especially if the app was running before the domain outage (e.g., Mastodon, OwnCast). Connection pooling may have stale connections:
   ```bash
   docker restart <app-container-name>
   ```

**Without step 2**, the user sees the same error for up to 24 hours (Cloudflare's default cache TTL for 5xx responses). **Without step 3**, the app may serve cached error pages or refuse new connections despite Caddy being correctly configured.

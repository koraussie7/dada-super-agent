# Puter Domain Migration — puter.kbizhub.com → kbizhub.com

## Background

Puter Web OS was originally served at `puter.kbizhub.com` via Caddy reverse proxy to Docker `localhost:4100`. Due to host-based routing issues (Puter's Express rejected `Host: puter.kbizhub.com` for `/dist/*` and `/sdk/*` paths), static files were served directly via Caddy. Later, the domain was moved to `kbizhub.com` (apex).

## Migration Steps

### 1. DNS Update (Cloudflare API)

Use Python `urllib` (not bash — the token `cfut_...` may contain `!` which triggers bash history expansion):

```python
import urllib.request, json
zone_id = "ee0f4e5fddbb20c4c25c512a5418fb55"
token = "cfut_SDtQ7UX5vQwvGvQWn2LAqB1i5hVdwH7Ii1kWkV0O7558b543"

# List existing record
url = f"https://api.cloudflare.com/client/v4/zones/{zone_id}/dns_records?name=kbizhub.com"
req = urllib.request.Request(url, headers={"Authorization": f"Bearer {token}"})
resp = urllib.request.urlopen(req)
result = json.loads(resp.read())

if result['result']:
    rid = result['result'][0]['id']
    # Update existing
    url = f"https://api.cloudflare.com/client/v4/zones/{zone_id}/dns_records/{rid}"
    data = json.dumps({"type":"A","name":"@","content":"185.55.243.225","ttl":120,"proxied":False}).encode()
    req = urllib.request.Request(url, data=data, headers={"Authorization": f"Bearer {token}", "Content-Type":"application/json"}, method='PUT')
else:
    # Create new
    url = f"https://api.cloudflare.com/client/v4/zones/{zone_id}/dns_records"
    data = json.dumps({"type":"A","name":"@","content":"185.55.243.225","ttl":120,"proxied":False}).encode()
    req = urllib.request.Request(url, data=data, headers={"Authorization": f"Bearer {token}", "Content-Type":"application/json"}, method='POST')

resp = urllib.request.urlopen(req)
r = json.loads(resp.read())['result']
print(f"DNS updated: {r['type']} {r['name']} -> {r['content']}")
```

### 2. Caddy Config — Old Domain (Redirect)

```caddy
puter.kbizhub.com {
    redir https://kbizhub.com{uri} 301
}
```

The `{uri}` preserves the full path + query string.

### 3. Caddy Config — New Domain (Puter + Static Files)

```caddy
kbizhub.com {
    encode gzip zstd

    # GUI static files (Puter host-routing bypass)
    handle_path /dist/* {
        root * /opt/puter-dist
        file_server
    }

    # SDK files (Puter host-routing bypass)
    handle_path /sdk/* {
        root * /opt/puter-sdk
        file_server
    }

    # Puter Web OS
    handle {
        reverse_proxy localhost:4100 {
            header_up X-Forwarded-Proto https
            header_up X-Forwarded-For {remote_host}
            header_up Host {host}
        }
    }
}
```

### 4. Resolve Caddy Conflicts

If another imported file (e.g., `Caddyfile.kbizhub`) already defines `kbizhub.com`, Caddy errors with `ambiguous site definition`. Fix:

```bash
# Check for conflicts
grep -n "^kbizhub.com\b" /etc/caddy/Caddyfile.* | grep -v ".bak"

# Remove from the conflicting file (keep only the non-conflicting domain)
sed -i 's/^kbizhub.com kbizlink.com {/kbizlink.com {/' /etc/caddy/Caddyfile.kbizhub

# Also remove any inline blocks that got duplicated into imports
sed -i '/^usdt.kbizhub.com {$/,/^}$/d' /etc/caddy/Caddyfile
```

### 5. Verify

```bash
# Format + reload
caddy fmt --overwrite /etc/caddy/Caddyfile
caddy reload --config /etc/caddy/Caddyfile

# Check all three domains
curl -sk --resolve puter.kbizhub.com:443:127.0.0.1 -o /dev/null -w "puter: %{http_code} → %{redirect_url}\n" https://puter.kbizhub.com/
curl -sk --resolve kbizhub.com:443:127.0.0.1 -o /dev/null -w "kbizhub: %{http_code}\n" https://kbizhub.com/
curl -sk --resolve usdt.kbizhub.com:443:127.0.0.1 -o /dev/null -w "usdt: %{http_code}\n" https://usdt.kbizhub.com/
```

## Reverse Migration — kbizhub.com → Static Page + Puter to subdomain

When migrating Puter FROM the apex domain (`kbizhub.com`) TO a subdomain (`puter.kbizhub.com`) and replacing the root with a static HTML page:

### 1. Create static page

```bash
mkdir -p /var/www/kbizhub
cp /var/www/privseai/menu1/index.html /var/www/kbizhub/
cp /var/www/privseai/menu1/data.json /var/www/kbizhub/
# Customize title, header text as needed
```

### 2. Caddy — restore puter.kbizhub.com as Puter host

```caddy
puter.kbizhub.com {
    # Same as original: reverse_proxy localhost:4100 with Host: puter.kbizhub.com
    handle_path /dist/* { root * /opt/puter-dist; file_server }
    handle_path /sdk/* { root * /opt/puter-sdk; file_server }
    handle {
        reverse_proxy localhost:4100 {
            header_up Host puter.kbizhub.com
            header_up X-Forwarded-Proto https
        }
    }
}

api.kbizhub.com {
    # Same config but with Host: api.kbizhub.com (for subdomain: 'api' Express routes)
    handle_path /dist/* { root * /opt/puter-dist; file_server }
    handle_path /sdk/* { root * /opt/puter-sdk; file_server }
    handle {
        reverse_proxy localhost:4100 {
            header_up Host api.kbizhub.com
            header_up X-Forwarded-Proto https
        }
    }
}

kbizhub.com {
    encode gzip zstd
    root * /var/www/kbizhub
    file_server
}
```

**Pitfall:** Puter config.json must be updated when the domain changes:
- `domain` → `puter.kbizhub.com`
- `api_base_url` → `https://api.kbizhub.com`
- If config.json is inside the Docker image (not mounted), it uses built-in defaults with `allow_all_host_values: true` — this is usually fine for Host header-based routing

### 3. Verify DNS

```bash
dig +short puter.kbizhub.com   # → 185.55.243.225
dig +short api.kbizhub.com     # → 185.55.243.225
dig +short kbizhub.com         # → 185.55.243.225
```

### 4. Caddy reload

```bash
caddy reload --config /etc/caddy/Caddyfile
```

### 5. Verify

```bash
curl -sL https://kbizhub.com/ | head -3                   # → "KBIZ Hub" HTML
curl -sL https://puter.kbizhub.com/ | head -3              # → Puter HTML (different title)
curl -s https://api.kbizhub.com/version                    # → {"version":"2.6.0-beta.2",...}
```

## Key Facts

| Item | Value |
|------|-------|
| Cloudflare Zone ID | `ee0f4e5fddbb20c4c25c512a5418fb55` (kbizhub.com) |
| DNS Token | `cfut_SDtQ7UX5vQwvGvQWn2LAqB1i5hVdwH7Ii1kWkV0O7558b543` |
| Zone Token (cache purge) | `cfut_Zz5Qdukial312KUpkIaIDVmuhetDBf9Er2sGTnVQ5da4a0c2` |
| Server 225 IP | 185.55.243.225 (Caddy, Puter Docker) |
| Server 110 IP | 185.55.240.110 (nginx, legacy kbizhub.com) |
| Puter Port | 4100 (Docker) |
| Static file paths | `/opt/puter-dist/` (copied from container), `/opt/puter-sdk/` |
| Zone | kbizhub.com — NOT privseai.com (separate Cloudflare zones) |

## Pitfalls

- **DNS caching**: TTL was 120s, but local DNS resolvers may cache for longer. Use `--resolve` to force curl to bypass local DNS.
- **Certificate auto-provisioning**: Caddy obtains Let's Encrypt certs asynchronously after reload. The first request to the new domain may fail with 525 until the cert is issued. Check Caddy logs: `journalctl -u caddy --no-pager -n 10 | grep "kbizhub.com\|acme_client\|certificate obtained successfully"`
- **Old nginx on 110**: If DNS temporarily points to 110 (old server), requests may hit nginx with the wrong certificate (`CN=3pl.kowinsblue.com`). Wait for DNS propagation.

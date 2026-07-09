# AURA Manifest Caddy Deployment

Serving `/.well-known/aura.json` via Caddy on the 225 server.

## Caddy Rule

The manifest is served from `/var/www/dada-nav/.well-known/aura.json` via a dedicated Caddy handler:

```caddy
@aura_manifest path /.well-known/aura.json
handle @aura_manifest {
    root * /var/www/dada-nav
    file_server
    header Cache-Control "public, max-age=3600"
    header Access-Control-Allow-Origin "*"
    header Content-Type "application/json"
}
```

This was added to `/etc/caddy/Caddyfile.part` inside the `api.privseai.com` block (but before the AionUi handlers to avoid path conflicts).

## Reload

```bash
caddy reload --config /etc/caddy/Caddyfile
```

## Verify

```bash
curl -s https://api.privseai.com/.well-known/aura.json | python3 -c "import json,sys;d=json.load(sys.stdin);print('Capabilities:',len(d.get('capabilities',{})))"
```

## File location

- Manifest source: `/root/aura-dada-manifest/aura.json`
- Served from: `/var/www/dada-nav/.well-known/aura.json`
- AURA source: `/root/aura/`
- Skill: `dada-aura-protocol`

## Validation

```bash
cd /root/aura/packages/aura-protocol
node dist/cli/aura-validate.js /root/aura-dada-manifest/aura.json
```

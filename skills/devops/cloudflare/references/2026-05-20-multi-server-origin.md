# 2026-05-20: Multi-Server Origin Debugging

## Situation
User reported kbizhub.com showing old cached page. Server had been recently reconfigured (nginx removed, Caddy direct serving, new DADA landing page deployed). But changes were NOT visible via Cloudflare.

## What Went Wrong

I spent 30+ minutes troubleshooting Cloudflare cache, SSL mode, browser cache TTL, and even removed nginx — but the user kept saying "same as before."

**Root Cause:** I was working on server 185.55.243.225 (225), but Cloudflare's DNS A record pointed to **15.204.211.233 (VPS3)** as the origin. All my changes were invisible to Cloudflare.

## How to Detect

```bash
# Compare Cloudflare response vs direct server response
TITLE_CF=$(curl -s https://example.com/page | grep -o '<title>.*</title>')
TITLE_DIRECT=$(curl -s http://185.55.243.225/page -H "Host: example.com" | grep -o '<title>.*</title>')

if [ "$TITLE_CF" != "$TITLE_DIRECT" ]; then
  echo "DIFFERENT! Cloudflare is NOT hitting this server!"
  echo "Check DNS A record origin IP"
fi
```

Also use `cf-ray` + `server` headers and compare content checksums.

## What to Do When You're on the Wrong Server

1. **Tell the user immediately** - Save them time by being direct
2. **Propose options**: Update DNS, copy files to origin server, or ask user to change DNS
3. **Don't keep fixing the wrong server** - No amount of cache purging will help

## Architecture (This Infrastructure)

- **225 Server** (185.55.243.225): Dev/working server - Caddy, DADA Astro pages, Hermes
- **VPS3** (15.204.211.233): Production origin for kbizhub.com - nginx still running old setup
- **110 Server** (185.55.240.110): Database, Matrix, Whisper

Cloudflare DNS: kbizhub.com A record → 15.204.211.233 (VPS3) — proxied (orange cloud)

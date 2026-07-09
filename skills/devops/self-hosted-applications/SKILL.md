---
name: self-hosted-applications
description: "Deployment guides for self-hosted open-source applications — Docker Compose stacks, domain configuration, Caddy reverse proxy, Cloudflare DNS, and application-specific troubleshooting."
version: 1.0.0
author: Hermes Agent (auto-curated)
license: MIT
metadata:
  hermes:
    tags: [self-hosted, docker, deployment, mastodon, sentry, peertube, puter, mail-server, mem0]
    related_skills: [server-ops, caddy-web-server, cloudflare]
---

# Self-Hosted Applications

Deployment guides for self-hosted open-source applications via Docker Compose, with Caddy reverse proxy and Cloudflare DNS.

## Reference Files

| Reference | Content |
|---|---|
| references/mastodon-selfhosting.md | Mastodon: Cloudflare ActivityPub fix, OIDC, HAML nav, locale patching, federation, NSFW config |
| references/self-hosted-mail-server.md | Postfix + Dovecot: virtual domains, IMAP, SPF/DKIM/DMARC, SMTP relay |
| references/self-hosted-video-platform.md | Loops/Pixelfed: HLS, Laravel APP_URL, Vite build, Docker, NSFW config, ActivityPub federation |
| references/selfhosted-ai-memory.md | Mem0: Docker, pgvector, CLI, agent mode |
| references/sentry-self-hosted.md | Sentry: ClickHouse, Kafka, nginx--Caddy migration |
| references/puter-selfhosting.md | Puter Web OS: Docker, Caddy proxy, health checks |
| references/peertube-ipfs-hybrid-hls.md | PeerTube + IPFS: HLS, P2P CDN, WebTorrent |
| references/self-hosted-docker-deployment.md | General Docker patterns: save/load, health checks, .env |

## Common Patterns

### Docker Compose
```bash
docker compose up -d              # Start
docker compose down               # Stop
docker compose logs <service>     # Logs
docker compose exec <service> sh  # Shell
```

### Caddy Reverse Proxy
```caddy
service.domain.com {
    tls admin@domain.com
    reverse_proxy localhost:PORT
}
```

### .env and Docker Pitfalls
- docker compose restart does NOT reload .env changes — use up -d
- Health check fix: extra_hosts for internal hostname resolution
- Image migration between servers: docker save/load + rsync

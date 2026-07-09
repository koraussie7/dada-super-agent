---
name: telegram-automation
description: "Telegram automation patterns — Telethon/MTProto file upload, video CDN proxy, Selenium Web automation, session management, tdata transfer, Tailscale geo-bypass, and remote agent control."
version: 1.0.0
author: Hermes Agent (auto-curated)
license: MIT
metadata:
  hermes:
    tags: [telegram, bot, telethon, selenium, upload, cdn, automation]
    related_skills: [background-service-worker, caddy-web-server]
---

# Telegram Automation

Four approaches for Telegram automation, from simple file upload to full remote agent control.

## Reference Files

The detail from the absorbed sibling skills is preserved in these references:

| Reference File | Content |
|---|---|
| `references/telethon-upload-pipeline.md` | Telethon login (QR/SMS/PTY), file upload, 2GB splitting, S3 integration, channel management |
| `references/video-cdn-proxy.md` | Telegram as free video CDN, token-secure proxy server, HLS streaming, Android ExoPlayer |
| `references/web-automation-selenium.md` | Selenium + Telegram Web A/K automation, login flows, upload automation, tdata session transfer |
| `references/remote-agent.md` | Cross-platform remote agent pattern (Windows/Linux), file sync, shell execution, HMAC-signed HTTP transfer |

## Quick Method Selection

| Method | When to Use | Speed | File Limit | Complexity |
|--------|------------|-------|-----------|------------|
| **Telethon (MTProto)** | Batch upload, cron, large files | Fast (API) | 2GB (free) / 4GB (premium) | Medium |
| **Bot API + CDN Proxy** | Free video CDN/storage, streaming | Fast (proxy) | 50MB (bot) / 2GB (Telethon) | High (proxy server setup) |
| **Telegram Web (Selenium)** | Short-lived tasks, QR/phone login | Slow (browser) | 2GB | High (anti-bot) |
| **tdata Transfer** | Fallback when phone flood-blocked | Instant (no re-auth) | 2GB | Medium |

## Common Pitfalls (Across All Methods)

- **Tailscale exit node breaks local networking** — ALL traffic routes through exit node. Disable immediately after login: `tailscale set --exit-node=""`
- **"Code previously shared" block** — Telegram detects code shared via Telegram chat and blocks login. Use QR login instead.
- **Session file ≠ authorized** — `.session` files are 28KB even before auth completes. Always check `is_user_authorized()`.
- **FloodWait** — Too many `send_code_request()` calls triggers rate limiting (30m-2h cooldown).
- **Exit node and OVH private networking** — OVH servers on same private network become unreachable with exit node active.

# Telegram Video Upload (Telethon)

Setup from session 2026-06-06. Uses MTProto API (Telethon) to upload videos >50MB that Bot API cannot handle.

## Credentials

- **api_id**: `34033840`
- **api_hash**: `1d8861118bf118b65599979bfb3f7e11`
- **Source**: https://my.telegram.org/apps (created with phone number)

## Script

`/root/scripts/tg_upload.py`

Uses `#!/usr/bin/python3` shebang (system Python 3.12). Telethon installed at system level.

## Usage

```bash
# First use: authenticate with phone number
TG_PHONE="+821012345678" /usr/bin/python3 /root/scripts/tg_upload.py --list-dialogs

# Upload video (requires TG_PHONE env var or --phone flag)
TG_PHONE="+821012345678" /usr/bin/python3 /root/scripts/tg_upload.py video.mp4 -c "제목"

# Upload to specific chat
TG_PHONE="+821012345678" /usr/bin/python3 /root/scripts/tg_upload.py video.mp4 -1001234567890
```

## First Run Flow

1. Script prompts for phone number
2. Telegram sends verification code via Telegram app (not SMS)
3. Enter code
4. Session saved at `~/.telegram_upload_session` — subsequent runs skip login

## Why Not Bot API

- Bot API: 50MB file limit
- Telethon (MTProto): 2GB limit (Telegram's native protocol)
- For drama episodes (1.6GB+), Bot API cannot handle them
- Telethon requires user account, not bot

## Automation (Cron)

If phone auth session is active (session file exists), the script runs without interaction. To re-authenticate after session expiry, delete `~/.telegram_upload_session` and re-run.

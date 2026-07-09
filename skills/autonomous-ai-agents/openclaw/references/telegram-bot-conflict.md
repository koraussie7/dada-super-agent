# Telegram Bot Conflict: OpenClaw + opencode-telegram-bot

## Diagnosis Transcript (2026-05-16)

### Symptoms
- OpenClaw gateway health endpoint returns `{"ok":true,"status":"live"}` — gateway is fine
- Telegram bot (`@Ooopencode_bot`) stops responding to messages
- Error log repeats every ~10 minutes:
  ```
  [health-monitor] [telegram:default] health-monitor: restarting (reason: disconnected)
  [telegram] [default] channel stop exceeded 5000ms after abort; continuing shutdown
  [telegram] [default] channel exited: Telegram ingress worker exited with code 1
  [telegram] [default] auto-restart attempt 1/10 in 5s
  [telegram] [default] starting provider (@Ooopencode_bot)
  ```
- Gateway's uptime keeps resetting (health monitor restarts Telegram channel, not the whole gateway)

### Discovery
Two PM2 processes were competing for the same Telegram bot:

| PM2 ID | Name | Bot | Token | Status |
|--------|------|-----|-------|--------|
| 0 | `opencode-telegram-bot` (v0.18.0) | `@Ooopencode_bot` | `8790279738:AAELxHTs...` | online |
| 2 | `openclaw-gateway` | `@Ooopencode_bot` | (same bot, stored internally) | online, but Telegram channel restarting |

### Root Cause
Telegram's Bot API only allows **one long-polling connection** per bot token. When two processes both call `getUpdates` on the same bot, one gets disconnected. OpenClaw's health monitor detects this and restarts the Telegram channel every ~10 minutes.

### Verification Commands
```bash
# 1. Check PM2 list for conflicting process
pm2 list | grep opencode-telegram-bot

# 2. Check which bot the opencode-telegram-bot uses
cat /root/opencode-telegram-bot/.env | grep TELEGRAM_BOT_TOKEN

# 3. Verify the token with Telegram API
TOKEN="8790279738:AAELxHTs-y4sy-30bz59Xa8k00orkUmhq1Q"
curl -s "https://api.telegram.org/bot$TOKEN/getMe"
# → {"ok":true,"result":{"id":8790279738,"first_name":"Open code","username":"Ooopencode_bot"}}

# 4. Check OpenClaw's Telegram state for bot ID
cat /root/.openclaw/telegram/update-offset-default.json
# → {"version":2,"lastUpdateId":549760985,"botId":"8481440741"}
# Note: stored botId may differ from actual API response — this is the local cache

# 5. Check OpenClaw gateway logs for Telegram activity
tail -30 /root/.pm2/logs/openclaw-gateway-out.log | grep -i "telegram"
tail -30 /root/.pm2/logs/openclaw-gateway-error.log | grep -i "telegram"
```

### Fix
```bash
# Option A: Stop only (survives PM2 daemon restart)
pm2 stop opencode-telegram-bot

# Option B: Delete permanently (recommended — one less process)
pm2 delete opencode-telegram-bot
pm2 save

# Then restart OpenClaw gateway to clear stale Telegram connection
pm2 restart openclaw-gateway
sleep 10
curl -s http://localhost:18789/health
```

### Post-Fix Verification
```bash
# Check gateway logs for successful Telegram startup
tail -5 /root/.pm2/logs/openclaw-gateway-out.log | grep "telegram"
# Expected: [telegram] [default] starting provider (@Ooopencode_bot)
# No more "health-monitor: restarting (reason: disconnected)" messages

# Test agent responds
timeout 20 openclaw agent --local -m "say hi" 2>&1 | tail -3
# Expected: "Hi!"

# Wait 10+ minutes and check no new disconnects
sleep 600
grep "disconnected" /root/.pm2/logs/openclaw-gateway-out.log | tail -3
# Expected: no new entries (or only old ones before fix)
```

### Key Takeaways
- **Don't run two Telegram bots with the same token** — Telegram's long-polling API is single-consumer per token
- `opencode-telegram-bot` (npm package `@grinev/opencode-telegram-bot`) and OpenClaw's native Telegram plugin both poll `getUpdates` — they WILL conflict
- If you need both, use different Telegram bots (different tokens) for each
- The disconnection cycle is exactly 600 seconds (10 minutes) — this is OpenClaw's default health-monitor interval

## Fresh Install: First-Time Telegram Setup

When setting up OpenClaw for the first time (or after a config reset), the Telegram plugin may auto-enable without a bot token. This causes "isolated polling ingress" mode — the bot LOOKS like it's running but never responds.

### Step-by-Step

```bash
# 1. Verify current Telegram status
openclaw channels status --channel telegram

# 2. Check if token is set (likely missing on fresh install)
python3 -c "
import json
d = json.load(open('/root/.openclaw/openclaw.json'))
tg = d.get('channels', {}).get('telegram', {})
print('botToken set:', 'botToken' in tg and bool(tg['botToken']))
print('Full channels config:', json.dumps(d.get('channels', {}), indent=2))
"

# 3. If no token — add one
openclaw channels add --channel telegram --token "<bot_token>"

# 4. Restart gateway
pm2 restart openclaw-gateway

# 5. Wait and verify
sleep 10
openclaw channels status --channel telegram
# Expected output includes: connected, mode:polling, token:config
```

### Verification (after setup completes)
```bash
# Check gateway log for successful Telegram connection
tail -5 /root/.pm2/logs/openclaw-gateway-out.log | grep "telegram"
# Expected: [telegram] [default] starting provider (@YourBot)

# Verify no diagnostic polling mode
grep "isolated polling" /root/.pm2/logs/openclaw-gateway-error.log | tail -1
# If this is from BEFORE the restart, that's fine
# If this is from AFTER the restart, token setup failed

# Quick agent test
timeout 20 openclaw agent --local -m "ping" 2>&1 | tail -3
# Expected: "Pong" or similar response
```

### Troubleshooting Fresh Install Issues

| Symptom | Cause | Fix |
|---------|-------|-----|
| `channels add` hangs | CLI spawns child process that blocks | Kill it (`pkill -f openclaw-channels`), use Direct Config Editing |
| `no channel "telegram" found` after add | Gateway hasn't reloaded config | `pm2 restart openclaw-gateway` |
| `isolated polling ingress` after restart | Token not persisted or config clobbered | Check `openclaw.json.last-good` → update it too |
| Web UI shows "Connecting..." on Control page | Gateway healthy but WebSocket auth mismatch | Check `gateway.auth.token` matches browser entry |
| Bot responds in DMs but not groups | `requireMention` setting | Set `"requireMention": false` or mention bot with `@` |

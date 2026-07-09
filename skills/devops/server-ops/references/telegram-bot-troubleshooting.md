# Telegram Bot Troubleshooting (PM2-managed)

## Quick Diagnostics

```bash
# 1. Check PM2 status
pm2 list                     # find openclaw-gateway, opencode-telegram-bot, dada-super-agent-bot
pm2 logs <name> --lines 30 --nostream   # check errors
pm2 show <name>              # restarts count, uptime, memory, script path

# 2. Check bot token via Telegram API
curl -s "https://api.telegram.org/bot<TOKEN>/getMe"
curl -s "https://api.telegram.org/bot<TOKEN>/getWebhookInfo"
```

## Common Issues

### 1. Corrupted Bot Token in Config

**Symptom:** Gateway starts but Telegram plugin doesn't connect. Config file has truncated token like `879027…hq1Q` (11 chars with ellipsis) instead of full `8790279738:AAEL...` (46 chars).

**Fix — Restore from backup:**
```bash
# Check backup files for the correct full token
grep -h botToken /root/.openclaw/openclaw.json.bak.*  # shows valid tokens

# Editable configs (PM2-managed):
#   openclaw.json (port 18789) — main agent gateway
#   openclaw-second.json (port 18791) — second instance
```

**Format check:** Valid token = `\d+:[a-zA-Z0-9_-]{35}` (NN digits, colon, ~35 alphanumeric chars). Length must be 46.

### 2. Ingress Handler Timeout

**Symptom:** Telegram messages get "Something went wrong" error. Log shows `handler-timeout` after long delay (e.g. 1500s).

**Cause:** The AI model provider response took too long (model timeout/overload).

**Fix — Clear stuck ingress and restart:**
```bash
# 1. Clear failed ingress spool
rm -f /root/.openclaw/telegram/ingress-spool-default/*.failed

# 2. Clear update offset (forces re-poll from last known position)
#    Check current offset first:
cat /root/.openclaw/telegram/update-offset-default.json

# 3. Restart via PM2
pm2 restart openclaw-gateway
```

**Verify fix:**
```bash
curl -s "https://api.telegram.org/bot<TOKEN>/getWebhookInfo"
# Look for: pending_update_count: 0, no last_error_message
```

### 3. Gateway Crash Loop (High Restart Count)

**Symptom:** `pm2 show` shows restarts >5. Gateway crashes shortly after starting.

**Common causes:**
- Missing/invalid config
- Port conflict (already in use)
- System lock from another gateway process

**Fix:**
```bash
# Check if port is actually free
ss -tlnp | grep 18789

# Kill any stale process
fuser -k 18789/tcp
pm2 restart openclaw-gateway
```

### 4. WebSocket Connection Errors (Non-Critical)

**Symptom:** Error log filled with `[ws] invalid handshake` / `closed before connect`.

**Cause:** Automated scanners/bots probing the gateway port. These are harmless — the gateway rejects invalid WebSocket frames.

**Action:** No action needed unless paired with actual service degradation.

### 5. Empty Bot Token or Plugin Not Starting

**Symptom:** Gateway logs show no `[telegram]` provider starting messages.

**Check config:**
```bash
# Verify Telegram is enabled
python3 -c "import json; c=json.load(open('/root/.openclaw/openclaw.json')); print(c.get('channels',{}).get('telegram',{}).get('enabled'))"
```

### 6. Standalone Python Telegram Bot — PM2 Silent Exit

**Symptom:** `pm2 start` shows status "online" for 0s, then "errored". `pm2 show` shows restarts=0 and uptime=0. Both stdout and stderr PM2 logs are empty.

**Root cause #1 — Missing `if __name__ == "__main__":` entry point:**
The Python script only defines a `run_bot()` async function but has NO `if __name__ == "__main__": asyncio.run(run_bot())` block. PM2 runs the .py file directly, which just loads the module (function definitions) and exits with code 0 immediately. No error is thrown.

```python
# ❌ WRONG — PM2 starts, exits with code 0, shows "errored"
async def run_bot():
    app = Application.builder().token(TOKEN).build()
    await app.run_polling()

# Nothing else — no __main__ block!

# ✅ CORRECT — add at the end of the file
if __name__ == "__main__":
    asyncio.run(run_bot())
```

**Root cause #2 — `server.py` shadows `server/` directory as a package:**
If a `server.py` file exists at the project root, Python's import system will find it as the `server` module instead of the `server/` directory package. This causes `from server.app.telegram_bot import run_bot` to fail with `ModuleNotFoundError: No module named 'server.app'; 'server' is not a package`.

```bash
# Reproduce
cd /root/dada-super-agent
python3 -c "import importlib; s=importlib.util.find_spec('server'); print(s.origin)"
# → /root/dada-super-agent/server.py  (WRONG — shadows server/ directory)

# Fix: either rename server.py, or explicitly add the subdirectory to sys.path:
# sys.path.insert(0, '/root/dada-super-agent/server')
# from app.telegram_bot import run_bot
```

**Fix flow for standalone Python Telegram bot with PM2:**
```bash
# 1. Verify the entry point exists
grep -n "__main__" server/app/telegram_bot.py

# 2. If missing, add at end of file:
patch --add "if __name__ == \"__main__\":\n    asyncio.run(run_bot())"

# 3. Delete the errored PM2 process and re-launch
pm2 delete dada-super-agent-bot
pm2 start ecosystem.config.js

# 4. Verify stable
sleep 5
pm2 show dada-super-agent-bot | grep -E "status|restarts|uptime"
# ✅ status=online, restarts=0, uptime > 5s

# 5. Save PM2 process list for reboot persistence
pm2 save
```

### 7. PM2 Process Not Persisting After Reboot

**Symptom:** After server reboot, the bot is not running. `pm2 list` shows the process but status is "stopped".

**Fix:**
```bash
pm2 save     # saves current process list to $PM2_HOME/dump.pm2
# Also ensure pm2 startup is configured:
pm2 startup   # generates systemd service for PM2 resurrection
```

## PM2 Lifecycle Notes

- OpenClaw gateway is managed by PM2 (`openclaw-gateway`, ID 6 on 225)
- Standalone DADA Telegram bot is PM2 (`dada-super-agent-bot`, ID 10 on 225) — ecosystem config at `/root/dada-super-agent/ecosystem.config.js`
- PM2 auto-restarts on crash (check `restarts` count)
- Config changes are hot-reloaded when the gateway writes to its config file
- Forcing a kill + manual restart can conflict with PM2's lock: use `pm2 restart` not `kill -9`
- The `opencode-telegram-bot` PM2 process is legacy/stopped — OpenClaw handles Telegram directly now

## Bot Info Reference

| Bot | Token | Config File | PM2 Name | Type |
|-----|-------|-------------|----------|------|
| @dadasuperaiagent_bot (OpenClaw) | 8659156861:AAEDcnCxOzS66X_uewiuSQ2kaJmGeHNtVNo | openclaw.json (port 18789) | `openclaw-gateway` | Hermes gateway |
| @dadasuperaiagent_bot (DADA) | 8849049650:AAHt-F-LIrPctrAXqIIC7jIZfetq8qhAjOA | `server/app/telegram_bot.py` via `.env` | `dada-super-agent-bot` | Standalone Python |
| @Superagidada_bot | 8790279738:AAELxHTs-y4sy-30bz59Xa8k00orkUmhq1Q | openclaw-second.json (port 18791) | (manual start) | Hermes gateway |

**Important:** @dadasuperaiagent_bot has TWO different instances:
- OpenClaw gateway (port 18789, OpenClaw/OpenCode agent)
- Standalone Python bot (PM2 `dada-super-agent-bot`, direct OpenCode API calls via `python-telegram-bot`)

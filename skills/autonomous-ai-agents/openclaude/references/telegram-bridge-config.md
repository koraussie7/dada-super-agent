# OpenClaude Telegram Bridge — Configuration

## Location

- **Bridge script:** `/root/openclaude-bridge/bridge.py`
- **PM2 process:** `openclaude-bridge` (started via `ecosystem.config.cjs`)
- **Bot:** @dadaopenclaude_bot
- **Log:** `/root/openclaude-bridge/bridge.log`

## PM2 Ecosystem Config

```js
// /root/openclaude-bridge/ecosystem.config.cjs
module.exports = {
  apps: [{
    name: "openclaude-bridge",
    script: "/root/openclaude-bridge/bridge.py",
    interpreter: "python3",
    env: {
      OPENCLAUDE_BOT_TOKEN: "8874850401:AAFiK_w69RzT_j5S6ZHkOHwtCXcelpZ1w-A"
    }
  }]
}
```

Important: The bot token MUST be passed via PM2 env (or ecosystem file), not via a separate .env file. Starting the script directly with `python3 bridge.py` will fail with `KeyError: 'OPENCLAUDE_BOT_TOKEN'`.

## Bot Command Menu

Set via Telegram API `setMyCommands`:

```
/start   🤖 시작 / 정보
/new     🔄 새 대화 시작 (히스토리 초기화)
/status  📊 상태 확인
/help    ❓ 도움말
```

These commands appear in the Telegram menu button (bottom-left on mobile) when the user types `/`.

## NPM Bot Token

The bot token is also embedded in the npm-based `opencode-telegram-bot` at `/root/opencode-telegram-bot/.env`:

```
TELEGRAM_BOT_TOKEN=8790279738:AAELxHTs-y4sy-30bz59Xa8k00orkUmhq1Q
AUTHORIZED_TELEGRAM_USER_ID=655998421
OPENCODE_MODEL_PROVIDER=opencode
OPENCODE_MODEL_ID=deepseek-v4-flash
OPENCODE_API_URL=http://localhost:4096
```

This is a separate bot (@Ooopencode_bot) for the OpenCode agent, NOT OpenClaude.

## How It Works (v2 Interactive)

The bridge polls Telegram updates via long-polling, maintains per-user conversation history, and feeds each message to OpenClaude as a one-shot prompt via `-p` + stdin pipe.

**Permission handling (v2):**
- `--permission-mode acceptEdits` covers Edit tool + filesystem Bash (auto)
- General Bash (curl, git, npm) triggers Telegram inline keyboard [Approve]/[Deny]
- Line-by-line stdout reader detects permission prompts via regex
- Callback handler sends "y\n"/"n\n" to stdin

See `references/telegram-bridge-auto-approve.md` for the full interactive approval architecture.

## run_openclaude() — v2 Implementation

```python
# Hybrid approach: acceptEdits auto-handles file ops, interactive for bash
proc = await asyncio.create_subprocess_exec(
    "/bin/bash", "-c",
    f"cat {tmp} | {OPENCLAUDE_BIN} --provider openai --model deepseek-v4-flash --bare --permission-mode acceptEdits -p Answer",
    stdin=asyncio.subprocess.PIPE,          # v2: PIPE (not DEVNULL) for interactive
    stdout=asyncio.subprocess.PIPE,
    stderr=asyncio.subprocess.PIPE,
    env={...},
)

# Line-by-line reader + stderr reader run concurrently via TaskGroup
async def reader():
    while True:
        line = await proc.stdout.readline()
        if not line: break
        text = line.decode("utf-8", errors="replace").strip()
        if is_permission_prompt(text):
            # Send Telegram inline keyboard, wait for callback
            ...
        else:
            output_lines.append(text)
```

## Key Design Decisions

### Why temp file + stdin instead of `-p` directly?
OpenClaude's `-p` flag accepts the prompt as a CLI argument. With accumulated conversation history (up to 1000 exchanges × 4000 chars each), the argument list exceeds Linux `ARG_MAX` (~2MB), causing `[Errno 7] Argument list too long`. Writing to a temp file and piping via stdin avoids this entirely.

### Why `--permission-mode acceptEdits` + interactive stdin?
`acceptEdits` auto-approves file operations silently while general bash commands get interactive Telegram approval. This avoids the need for `--dangerously-skip-permissions` (blocked on root) while still allowing the bot to perform useful work autonomously.

### Why `CLAUDE_CODE_USE_OPENAI=0`?
OpenCode Zen API is OpenAI-compatible but NOT the official OpenAI API. Setting `CLAUDE_CODE_USE_OPENAI=0` tells OpenClaude to use its generic OpenAI-compatible client. Setting it to `1` would try to use the official OpenAI SDK and fail.

### Why `--provider openai` explicitly?
Even when the config file at `~/.openclaude.json` has `"provider": "openai"`, OpenClaude v0.13.0 ignores it in non-interactive (`-p`) mode. The `--provider openai` flag must be passed explicitly on every invocation.

## Restart Commands

```bash
# Stop + delete old instance
pm2 delete openclaude-bridge

# Start with ecosystem config (required for bot token env var)
pm2 start /root/openclaude-bridge/ecosystem.config.cjs

# Check status
pm2 status openclaude-bridge

# View logs
tail -f /root/openclaude-bridge/bridge.log
# Or
pm2 logs openclaude-bridge
```

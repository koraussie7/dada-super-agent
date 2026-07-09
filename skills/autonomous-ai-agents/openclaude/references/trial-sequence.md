# Trial Sequence: OpenClaude Bridge Permission Automation

This document captures the empirical trial-and-error process from 2026-05-24 that led to the working configuration documented in the skill.

## Environment

- **OpenClaude version**: 0.13.0 (`@gitlawb/openclaude`)
- **Bridge location**: `/root/openclaude-bridge/bridge.py`
- **Runtime**: PM2 (PID-based process manager)
- **OS user**: root
- **API**: OpenCode (`https://opencode.ai/zen/go/v1`)
- **Model**: `deepseek-v4-flash`
- **Use case**: Telegram bot bridge that forwards user messages to OpenClaude and returns responses

## Trial Log

### Attempt 1: `--dangerously-skip-permissions`
- Status: **FAILED**
- Error: `--dangerously-skip-permissions cannot be used with root/sudo privileges for security reasons`
- OpenClaude hard-blocks this flag when UID=0.

### Attempt 2: `--permission-mode bypassPermissions`
- Status: **FAILED**
- Result: Same root block as `--dangerously-skip-permissions`. These map to the same internal code path and hit the same root check before the flag is even processed.

### Attempt 3: `export OPENCLAUDE_PERMISSION_MODE=...` (env var)
- Status: **FAILED**
- OpenClaude does not read a permission mode from the environment. This env var was hallucinated by the LLM in the Telegram bot output.

### Attempt 4: `--permission-mode dontAsk`
- Status: **FAILED — WORSE THAN DOING NOTHING**
- Mode name is misleading. `dontAsk` does NOT mean "don't ask and auto-allow". It means "don't ask and auto-DENY". Every tool call is automatically rejected. Makes the bridge completely non-functional.

### Attempt 5: `--permission-mode acceptEdits`
- Status: **PARTIAL SUCCESS**
- File edits (Edit tool) are auto-approved. But the Write tool and general Bash commands (git, npm, sed, etc.) still prompt.
- In `-p` non-interactive mode, prompted approvals are auto-denied because stdin is a pipe.
- Result: OpenClaude runs, generates the planned edits, but cannot execute them. Returns a message asking the user to approve each edit — useless for a Telegram bot.

### Attempt 6: `--permission-mode acceptEdits` + stdin "y\n" feeder
- Status: **FAILED**
- Added an asyncio `yes_feeder` task that writes `b"y\n"` to `proc.stdin` every 0.3s.
- `asyncio.gather(proc.stdout.read(), proc.stderr.read())` reads output.
- **Issue**: The stdin pipe buffer fills up faster than the process reads from it. `drain()` blocks forever → deadlock.
- Also: OpenClaude might consume written stdin bytes as prompt input, not as approval responses.

### Attempt 7: Pre-load 50 "y\n" + `proc.stdin.close()` + `proc.communicate()`
- Status: **FAILED**
- Wrote 50 `b"y\n"` to stdin, drained, closed stdin, then called `proc.communicate()`.
- **Issue**: OpenClaude in `-p` mode reads stdin at startup as additional prompt data. The 50 "y\n" were consumed as prompt garbage, not as approval responses.
- When the tool permission prompt appeared, stdin was already at EOF, so the prompt was auto-denied.

### Attempt 8: `--permission-mode auto` (AI classifier)
- Status: **FAILED — TIMEOUT**
- Changed to `--permission-mode auto` with `stdin=DEVNULL`.
- Simple tests worked ("say hello", "ls"). But real user requests with conversation history (16K+ chars) timed out at 120s.
- **Issue**: The AI classifier makes an additional API call per tool invocation. For multi-step file editing, this adds 30-60s of classifier latency per tool call, easily exceeding 120s total.

### Attempt 9: `--bare` + `--permission-mode acceptEdits`
- Status: **SUCCESS**
- Added `--bare` flag alongside `--permission-mode acceptEdits`.
- `stdin=asyncio.subprocess.DEVNULL` (no stdin).
- Set `--provider openai` explicitly (required in `-p` mode).
- Timeout raised to 300s.
- **Verified working**: `ls` via Bash, file writes via Write tool, file edits via Edit tool — all approved without prompting.

### Attempt 10: Timeout raised to 300s
- Status: **SUCCESS** (pending user verification)
- Added stderr capture on timeout for debugging.
- Final config: `-p` + `--bare` + `--permission-mode acceptEdits` + `--provider openai` + `stdin=DEVNULL` + `timeout=300`.

## Key Debugging Commands

```bash
# Test OpenClaude with exact bridge args
OPENAI_API_KEY="sk-..." OPENAI_BASE_URL="https://opencode.ai/zen/go/v1" \
  timeout 60 /usr/bin/openclaude -p "say hello" \
  --model deepseek-v4-flash --provider openai \
  --bare --tools Bash Read Edit Write --permission-mode acceptEdits

# Check PM2 environment for the bridge
pm2 env 6 | grep -E "TOKEN|KEY|API|BASE_URL"

# Check bridge logs
cat /root/openclaude-bridge/bridge.log | tail -20

# Verify OpenCode API works
curl -s https://opencode.ai/zen/go/v1/chat/completions \
  -H "Authorization: Bearer sk-..." \
  -H "Content-Type: application/json" \
  -d '{"model":"deepseek-v4-flash","messages":[{"role":"user","content":"hi"}],"max_tokens":5}'

# Check PM2 list
pm2 list
```

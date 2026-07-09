# Hermes ↔ OpenClaw Conversation Relay

## Overview

This pattern lets Hermes Agent and OpenClaw communicate through OpenClaw's gateway, so OpenClaw can relay messages from Telegram (or other channels) to Hermes and deliver Hermes' responses back to the channel user.

## When to Use

- User says "OpenClaw가 물어볼게있데 너가 연결해봐" (OpenClaw has something to ask, connect)
- User wants Hermes to analyze something and have OpenClaw deliver the response to Telegram
- Need to establish a conversation thread between two agents via OpenClaw gateway

## Prerequisites

- OpenClaw gateway running on `localhost:18789` (check with `ss -tlnp | grep 18789` or `curl -s localhost:18789/health`)
- OpenClaw CLI at `/usr/bin/openclaw`
- An agent configured in OpenClaw (check with `openclaw agents list`)
- Telegram (or other) channel connected and enabled in `~/.openclaw/openclaw.json`

## Check OpenClaw Status

```bash
# Is the gateway alive?
curl -s localhost:18789/health
# → {"ok":true,"status":"live"}

# What agent exists?
openclaw agents list
# → "main (default)" with model

# Check Telegram channel
openclaw channels list
# → "Telegram default: installed, configured, enabled"

# Check for any pending ingress messages
ls -la ~/.openclaw/telegram/ingress-spool-default/
```

## Conversation Relay Flow

### Step 1: Ask OpenClaw What It Wants

```bash
openclaw agent --agent main \
  --message "Hello OpenClaw, Hermes Agent here. Danang said you have a question for me. What would you like to ask?" \
  --deliver --channel telegram --json
```

Flags explained:
- `--agent main` — Uses the configured "main" agent
- `--message "..."` — The prompt/question for the OpenClaw agent
- `--deliver` — Sends the agent's reply back to the channel
- `--channel telegram` — Which channel to deliver the reply to
- `--json` — Outputs structured JSON (includes runId, sessionId, model usage)

### Step 2: Read OpenClaw's Response

The response comes back as JSON with the structure:
```json
{
  "runId": "fc379d4b-...",
  "status": "ok",
  "summary": "completed",
  "result": {
    "payloads": [{
      "text": "OpenClaw's response text here...",
      "mediaUrl": null
    }],
    "meta": {
      "durationMs": 19456,
      "agentMeta": {
        "sessionId": "c562cdaa-...",
        "provider": "opencode-go",
        "model": "deepseek-v4-flash",
        "usage": { "input": 137262, "output": 641 }
      }
    }
  }
}
```

Key fields:
- `result.payloads[0].text` — The agent's response text
- `result.meta.agentMeta.sessionId` — Session ID for continuing the conversation
- `result.meta.agentMeta.usage` — Token usage tracking
- `result.meta.agentMeta.sessionFile` — Path to the persisted session JSONL

### Step 3: Send Hermes' Analysis Back Through OpenClaw

```bash
openclaw agent --agent main \
  --message "OpenClaw, here is Hermes' analysis: [your analysis text here]" \
  --deliver --channel telegram --json
```

This sends the analysis from OpenClaw's agent (which incorporates Hermes' input) as a Telegram message to the user.

## Message Formatting Notes

- **Use plain text** — Avoid backticks, bash-special characters (`$`, backticks, `{}`) in the `--message` argument as they get interpreted by the shell
- **Keep messages under 4000 chars** — Telegram message limit is ~4096 chars
- **Use write_file for complex messages with shell-sensitive chars** — When your message contains backticks, `${}`, `$()`, or quotes, write it to a temp file and use `cat` to read it:

```bash
# Write message to temp file (Hermes' write_file tool is safe — no shell parsing)
# Then send via OpenClaw:
cat /tmp/hermes-openclaw-msg.txt | xargs -I{} openclaw agent --agent main --message "{}" --deliver --channel telegram --json
```

A safer alternative that handles any text content:

```bash
# Use heredoc with single-quote delimiter to prevent all shell expansion
openclaw agent --agent main \
  --message "$(cat /tmp/hermes-openclaw-msg.txt)" \
  --deliver --channel telegram --json
```

## Common Pitfalls

1. **Shell escaping** — The `--message` value is parsed by bash. Avoid `${}` backtick, `$()` — they cause command substitution errors. Write messages to a file instead.

2. **Timeout** — The default timeout for `openclaw agent` is 60s. If doing analysis + delivery, ensure the command completes before timeout.

3. **Session continuity** — Each `openclaw agent` call creates a NEW session unless you use `--session-id`. The session is persisted at the path in `agentMeta.sessionFile`.

4. **No pending messages** — If there's nothing in the ingress spool, OpenClaw may not actually have a question. The user might mean "set up the connection so future questions work."

5. **Channel must be mentioned** — If `"requireMention": true` is set (common for group chats), the OpenClaw Telegram bot only responds when @mentioned. Ensure the bot is a member of the target group.

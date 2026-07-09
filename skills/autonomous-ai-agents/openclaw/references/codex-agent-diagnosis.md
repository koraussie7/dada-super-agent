# Codex Internal Sub-Agent Diagnosis

## Process Identification

OpenClaw spawns a Codex app-server as its internal LLM sub-agent. This is separate from the gateway process and has its own lifecycle.

### Finding the Process

```bash
# The Codex agent shows as a binary process (not Node.js)
ps aux | grep "codex app-server" | grep -v grep

# Example output:
# root 93450 ... node .../codex app-server --listen stdio://   (Node launcher)
# root 93464 ... codex app-server --listen stdio://            (Native binary)
```

Full paths (typical):
- Launcher: `/root/.openclaw/plugin-runtime-deps/openclaw-*/node_modules/.bin/codex`
- Binary: `/root/.openclaw/plugin-runtime-deps/openclaw-*/node_modules/@openai/codex-linux-x64/vendor/x86_64-unknown-linux-musl/codex/codex`

### Process File Descriptors

Open file descriptors show what the Codex agent is actively writing to:

```bash
ls -la /proc/<PID>/fd/ | grep -E "\.sqlite|\.jsonl|\.log"
```

Typical output reveals:
- `state_5.sqlite` — session state
- `logs_2.sqlite` — structured log database
- `rollout-*.jsonl` — active session transcript (shows user prompts, model responses, errors)
- `.lock` files — temporary execution locks

---

## Session Log Structure

Codex stores agent session transcripts as JSONL files in `/root/.codex/sessions/YYYY/MM/DD/`.

### Session File Naming Convention

```
rollout-YYYY-MM-DDTHH-MM-SS-{session_uuid}.jsonl
```

### JSONL Event Types

| Type | Description |
|------|-------------|
| `session_meta` | Session metadata (model, provider, instructions, cwd) |
| `turn_context` | Single-turn context (approval policy, sandbox, user instructions) |
| `response_item` | Messages sent to the agent (role=user or role=system) |
| `event_msg` | Events during execution: `user_message`, `error`, `task_complete`, `task_started` |

### Diagnosing Errors from Session Logs

The most useful pattern: extract all error events from the most recent session:

```bash
# Find the latest session file
LATEST=$(ls -t /root/.codex/sessions/2026/05/*/rollout-*.jsonl 2>/dev/null | head -1)

# Extract all error events
grep '"type":"event_msg"' "$LATEST" | grep -i "error" | python3 -c "
import sys, json
for line in sys.stdin:
    try:
        e = json.loads(line)
        msg = e.get('payload', {}).get('message', '')
        print(f\"  {msg[:200]}\")
    except: pass
"
```

---

## Common Error: 401 Unauthorized (No API Key)

### Full Error Message

```
unexpected status 401 Unauthorized: Missing bearer or basic authentication in header,
  url: https://api.openai.com/v1/responses,
  cf-ray: ..., request id: ...
```

### Confirming the Root Cause

The Codex logs database contains structured auth diagnostics:

```bash
strings /root/.codex/logs_2.sqlite 2>/dev/null | grep -E "auth\\.env_" | sort -u
```

Output when API key is missing:
```
auth.env_openai_api_key_present=false
auth.env_codex_api_key_present=false
auth.env_codex_api_key_enabled=false
auth.env_refresh_token_url_override_present=false
```

All `false` = no credentials configured anywhere. The Codex agent is trying the direct OpenAI API and getting rejected.

### Tracing the Exact Failed Request

```bash
strings /root/.codex/logs_2.sqlite 2>/dev/null | grep -oP "submission\\.id=\\\"[^\\\"]+\\\"\" | sort -u
# → Each submission ID = one failed API call attempt

strings /root/.codex/logs_2.sqlite 2>/dev/null | grep -oP "status=401" | wc -l
# → Count total failed attempts
```

### Identifying the API Format

The Codex binary uses OpenAI's **Responses API** (`/v1/responses`), NOT the Chat Completions API (`/v1/chat/completions`). This is critical when choosing a provider:

```bash
# Check which API endpoint the Codex agent is calling
strings /root/.codex/logs_2.sqlite 2>/dev/null | grep -oP "POST to \K[^\s]+" | sort -u
# → https://api.openai.com/v1/responses  (expects Responses API)
```

**Provider compatibility matrix for Codex:**
| Provider | Supports Responses API | Supports Chat Completions | Works with Codex? |
|----------|----------------------|--------------------------|-------------------|
| OpenAI | ✅ | ✅ | ✅ |
| OpenRouter | ✅ | ✅ | ✅ |
| Google Gemini (direct) | ❌ | ✅ | ❌ |
| Cerebras | ❌ | ✅ | ❌ |
| Anthropic (direct) | ❌ | ✅ | ❌ |

**Workaround:** Use OpenRouter as a bridge — it accepts the Responses API format from Codex and routes to Gemini models on the backend.

### Fix

See main SKILL.md Section 6 (Configuring AI Providers) or the Troubleshooting section for `openclaw.json` / `auth-profiles.json` / `models.json` configuration.

---

## Heartbeat Failure Pattern

When OpenClaw uses Codex for periodic heartbeat tasks:

1. Heartbeat fires every ~30-60 minutes
2. Codex session receives heartbeat prompt (check `HEARTBEAT.md`)
3. Codex tries to call OpenAI Responses API
4. Gets 401 → immediately emits `task_complete` with `last_agent_message: null`
5. Next heartbeat repeats the cycle

**Diagnosis:** Check session timestamps in `/root/.codex/sessions/`:

```bash
# List all sessions ordered by modification time
ls -lt /root/.codex/sessions/2026/05/*/rollout-*.jsonl

# If there are many sessions with regular intervals (e.g., every 30 min)
# and each session is small (~80-600KB), this confirms the heartbeat fail loop
```

**Normal session size with actual work:** 500KB-2MB+ (contains model responses, tool calls)
**Failing session size:** ~80KB (just context + error, no model output)

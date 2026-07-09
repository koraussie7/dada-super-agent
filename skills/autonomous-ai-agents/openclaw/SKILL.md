---
name: openclaw
description: "Delegate tasks to OpenClaw CLI via ACP or controlled embedded agent."
version: 1.1.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [OpenClaw, ACP, Sub-agent, Browser-Automation, Multi-Channel, Agent-Hierarchy]
    related_skills: [claude-code, codex, hermes-agent, openclaude]
---

# OpenClaw

Delegate tasks to [OpenClaw](https://openclaw.ai) — a multi-channel AI gateway with browser automation, skill system, and ACP (Agent Communication Protocol) support. OpenClaw runs as a gateway service and can be spawned as a sub-agent.

## When to Use

- You need **browser automation** (web scraping, form filling, login flows)
- You want to use one of OpenClaw's **56 built-in skills** (github, blogwatcher, etc.)
- You need to execute a task in parallel via ACP sub-agent
- The task involves **channel delivery** (Telegram, Discord, WhatsApp, etc.)
- You need **agentic web browsing** via browser-use

## Prerequisites

- OpenClaw gateway running (check with `openclaw gateway status` or `ps aux | grep openclaw`)
- Gateway accessible via WebSocket or CLI
- OpenClaw CLI installed at `openclaw` (or `/usr/lib/node_modules/openclaw/openclaw.mjs`)

### Check if OpenClaw is Running

```bash
# Via CLI
openclaw gateway status

# Via health endpoint (if gateway running)
curl -s http://localhost:18789/health

# Via process
ps aux | grep openclaw | grep -v grep
```

### Common OpenClaw Paths

If `openclaw` is not in PATH:
```bash
OPENCLAW=/usr/lib/node_modules/openclaw/openclaw.mjs
node $OPENCLAW gateway status
```

---

## 1. Delegate via ACP Sub-agent (Preferred)

Spawn OpenClaw as a sub-agent using Hermes' `delegate_task` tool. OpenClaw supports ACP natively.

```python
delegate_task(
    goal="Scrape the latest 5 articles from Hacker News and summarize",
    context="""
    Use OpenClaw's browser-automation skill to:
    1. Navigate to news.ycombinator.com
    2. Extract the top 5 article titles and URLs
    3. Return them as a formatted list
    
    Work in /tmp/openclaw-workdir.
    """,
    toolsets=['terminal'],
    acp_command='openclaw'
)
```

### When to use ACP sub-agent vs direct CLI

| Scenario | Method |
|----------|--------|
| Task requires browser/skills | ACP sub-agent with `toolsets=['terminal']` |
| One-off question, no browsing needed | Direct CLI with `openclaw agent --local` |
| Long-running task | ACP sub-agent with `background=True` |
| Task needs specific OpenClaw skill | ACP sub-agent (skills auto-resolve) |

---

## 2. One-Shot Agent via CLI

For simple tasks that don't need the full ACP pipeline:

```bash
openclaw agent --local -m "Summarize the top news on Hacker News"
```

If the embedded model is not configured, run with the gateway model:
```bash
openclaw agent -m "What's the weather in Seoul?" --json
```

### Check Available Skills

```bash
openclaw skills list

# Sample output shows status (✓ ready / △ needs setup / ✗ not configured)
# Skills include: browser-automation, github, blogwatcher, blucli, etc.
```

### Configure a Skill

```bash
# OpenClaw will guide you through setup
openclaw configure
```

---

## 3. Gateway Management

### Status & Health

```bash
# Service status
openclaw gateway status
# Shows: bind mode, port, systemd status, log path, config path

# Health check
curl -s http://localhost:18789/health
# Returns: {"ok":true,"status":"live"}
```

### Restart the Gateway

**⚠️ Before restarting: check for systemd service conflict.** If the gateway was previously started under a systemd user service (`systemctl --user start openclaw-gateway`) AND is also managed by PM2, restarting via PM2 causes a crash loop — systemd's instance holds the port, PM2's instance fails with EADDRINUSE and restarts 1000+ times.

```bash
# STEP 0: Check for systemd user service conflict
systemctl --user is-active openclaw-gateway.service
# → If "active", stop it FIRST before any PM2 operation:
systemctl --user stop openclaw-gateway.service
# Also disable permanently:
systemctl --user disable openclaw-gateway.service

# STEP 1: Kill any ghost PIDs holding port 18789
kill -9 $(ss -tlnp | grep 18789 | grep -oP 'pid=\K\d+') 2>/dev/null
sleep 2

# STEP 2: Verify port is free
ss -tlnp | grep 18789 || echo "port free"

# STEP 3: Restart via PM2 (preferred — this server uses PM2 management)
pm2 restart openclaw-gateway --update-env
sleep 15
curl -s http://localhost:18789/health
# Expected: {"ok":true,"status":"live"}

# Alternative: Via systemd (ONLY if no PM2 management)
systemctl --user restart openclaw-gateway

# Alternative: Via direct process kill (standalone, no PM2/no systemd)
kill $(pgrep -f "openclaw.*gateway")
sleep 5
openclaw gateway --port 18789

# For full PM2 management details, see references/pm2-gateway-management.md
# For detailed crash-loop diagnosis and fix, see Pitfall 7
```

### View Logs

```bash
# Service logs location (from gateway status output)
tail -50 /tmp/openclaw/openclaw-$(date +%F).log

# Real-time
tail -f /tmp/openclaw/openclaw-$(date +%F).log
```

### Gateway Operations (Korean companion — openclaw-gateway absorbed)

The `openclaw-gateway` skill (Korean-language companion) has been absorbed here. Its detailed content on PM2 management, multi-server configuration, multi-bot Telegram accounts, startup failure diagnosis, and secondary gateway conflicts is now available as references:

- `references/110-server-config-example.md` — 110 server config example
- `references/caddy-routing-pitfalls.md` — Caddy handle_path patterns + privseai.com route map
- `references/pm2-gateway-management.md` — PM2 management commands for OpenClaw gateway

---

## 4. ACP Bridge

OpenClaw's ACP bridge allows other agents to connect to it:

```bash
# Start an interactive ACP client
openclaw acp client

# Run with specific options
openclaw acp --session agent:main:main --url ws://localhost:18789
```

### ACP Options

| Flag | Purpose |
|------|---------|
| `--session <key>` | Session key (e.g., `agent:main:main`) |
| `--session-label <label>` | Session label to resolve |
| `--url <url>` | Gateway WebSocket URL |
| `--token <token>` | Gateway auth token (if required) |
| `--password <password>` | Gateway password (if enabled) |
| `--reset-session` | Reset session before first use |
| `--provenance <mode>` | Provenance mode: `off`, `meta`, or `meta+receipt` |

---

## 5. Integration with Hermes

### Parallel Task Execution

Run Hermes analysis and OpenClaw browser automation simultaneously:

```python
# Hermes does analysis
delegate_task(goal="Analyze competitor pricing from the CSV", context="...")

# OpenClaw does browser work in parallel
delegate_task(
    goal="Check current prices on the live website",
    context="Navigate to site, extract pricing table",
    acp_command='openclaw'
)
```

### Chain: Hermes → OpenClaw → Hermes

```python
# Step 1: Hermes analyzes what needs to be scraped
# (in main session, not sub-agent)

# Step 2: OpenClaw executes the scrape
result = delegate_task(
    goal="Execute the scrape plan",
    context=f"""
    Scrape plan from analysis:
    - URL: {url}
    - Data points needed: {fields}
    """,
    acp_command='openclaw'
)

# Step 3: Hermes processes the scraped data
# (in main session)
```

---

## 6. Agent Hierarchy & Controlled CLI Mode

OpenClaw is configured in a **three-tier agent hierarchy** on this server:

| Tier | Role | Tool | Model |
|------|------|------|-------|
| 🧠 **Hermes** (me) | Commander — delegates, coordinates, reports | Full Hermes toolset | deepseek-v4-flash |
| 🥊 **OpenClaw** | Action Leader — heavy lifting, investigation, complex refactoring | `claw "task"` → `openclaw agent --agent main --local --message` | deepseek-v4-flash |
| 🎨 **OpenClaude** | Finisher — polishing, cleanup, small edits | `oc -p "task"` → `openclaude --provider openai --model deepseek-v4-flash` | deepseek-v4-flash |

### ⚠️ Gateway Daemon: On-Demand (Telegram, Browser Automation)

The OpenClaw Gateway daemon (port 18789, Telegram bot `@Ooopencode_bot`) runs **on demand**:

- **Start when needed** — Run `openclaw gateway run --force --port 18789` when the user needs Telegram connectivity or browser automation.
- **Resource usage** — ~610MB RAM while running. Start only when requested.
- **Telegram plugin** auto-loads when gateway starts. Bot @Ooopencode_bot polls for messages immediately.

**Quick start (when user says "Gateway 시작해조"):**
```bash
# Check port first
ss -tlnp | grep 18789

# If free, start in background
openclaw gateway run --force --port 18789

# Verify
sleep 10 && ss -tlnp | grep 18789
curl -s http://localhost:18789/health
# Expected: {"ok":true,"status":"live"}
# Logs show: [telegram] [default] starting provider (@Ooopencode_bot)
```

**Pitfalls:**
- First startup takes ~5-10s for plugin warmup
- Old process may hold port 18789 after previous kill — `kill -9 <PID>` if needed
- The gateway has its own agent loop and cannot be controlled mid-task from Hermes
- The Telegram bot uses **polling** mode (not webhook) — only one connection per bot token allowed

**When NOT to run:**
- For simple one-shot coding tasks (use CLI `claw "..."` instead)
- When server RAM is tight (<2GB free)
- The gateway is only needed for Telegram bot mode or browser automation

### Controlled CLI Mode (Recommended for Coding Tasks)

Use `--local` embedded mode for one-shot, controlled tasks instead:

```bash
# Wrapper script at /usr/local/bin/claw
claw "Refactor the auth module to use JWT"

# Equivalent long form:
openclaw agent --agent main --local --message "Refactor the auth module to use JWT"
```

**Advantages over gateway mode:**
- ✅ **Controllable** — Each invocation is a fresh, bounded task
- ✅ **No daemon overhead** — Zero memory when idle
- ✅ **Predictable** — Task completes (or times out) and exits
- ✅ **Hermes can observe output** — stdout is captured directly

**Pitfalls:**
- The first `claw` call after a cold start takes longer (plugin warmup, ~7s)
- If the command times out (60s), retry once — the warmup only happens once
- Use `--agent main` (not `--agent default`) — `main` is the configured agent with the right model
- Omit `--agent` and `--session-id` for truly stateless one-shot queries if `--agent main` causes timeout

### What the Gateway Was Used For (Legacy)

The gateway was originally used for:
- **Telegram channel** — OpenClaw as an independent Telegram bot
- **Browser automation** — Web scraping via Playwright
- **Multi-channel delivery** — Discord, WhatsApp, etc.

These are **not currently needed** on this server. If any of these become needed later, restart the gateway as a **one-off** for that specific task, then kill it after.

### Related: Hermes ↔ OpenClaude (Finisher Agent)

For polishing/finishing work after OpenClaw's heavy lifting, use OpenClaude:

```bash
/usr/local/bin/oc -p "Review this code and suggest improvements: $(cat file.py)"
```

Both agents use the same backend (deepseek-v4-flash via OpenCode Zen) but different system prompts and agent loops, producing noticeably different coding quality even with identical models.

## 7. Configuring AI Providers

OpenClaw can work with any OpenAI-compatible provider. Below are the configuration patterns.

### Provider Configuration Hierarchy

There are **three places** provider config can live, checked in order:

| Level | File | Purpose | Scope |
|-------|------|---------|-------|
| 1 | `~/.openclaw/openclaw.json` → `providers.<name>.apiKey` | Gateway-wide API keys | **gateway mode** (`openclaw agent`) |
| 2 | `~/.openclaw/agents/main/agent/models.json` → `providers.<name>` | Per-agent model definitions | **gateway mode** |
| 3 | `~/.openclaw/agents/main/agent/auth-profiles.json` | Keys only (legacy/minimal) | **gateway mode** |

For `--local` mode, OpenClaw reads `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, etc. from the shell environment.

### OpenAI-Compatible Providers (Recommended Pattern)

Add custom providers to `models.json` under `providers`:

```json
{
  "providers": {
    "my-provider": {
      "apiKey": "...",
      "baseUrl": "https://api.example.com/v1",
      "api": "openai-completions",
      "models": [
        {
          "id": "my-model",
          "name": "My Model",
          "api": "openai-completions",
          "input": ["text"],
          "cost": {"input": 0, "output": 0, "cacheRead": 0, "cacheWrite": 0},
          "contextWindow": 16000,
          "maxTokens": 4096
        }
      ]
    }
  }
}
```

Then set as default in `openclaw.json`:
```json
{
  "agents": {
    "defaults": {
      "model": { "primary": "my-provider/my-model" }
    }
  }
}
```

### Provider-Specific Setup

#### OpenCode (Free DeepSeek API)

[OpenCode](https://opencode.ai) provides a free OpenAI-compatible API for DeepSeek models (V4 Flash, V4 Pro) and other open models. No credit card required.

```bash
# Test API key (lists available models)
curl -s https://opencode.ai/zen/go/v1/models \
  -H "Authorization: Bearer csk-..." | python3 -m json.tool
# → Returns model list
```

**`models.json` config:**
```json
{
  "apiKey": "csk-...",
  "baseUrl": "https://opencode.ai/zen/go/v1",
  "api": "openai-completions",
  "models": [
    {
      "id": "deepseek-v4-flash",
      "name": "DeepSeek V4 Flash (OpenCode)",
      "api": "openai-completions",
      "reasoning": false,
      "input": ["text"],
      "cost": {"input": 0, "output": 0, "cacheRead": 0, "cacheWrite": 0},
      "contextWindow": 131072,
      "maxTokens": 32768
    },
    {
      "id": "deepseek-v4-pro",
      "name": "DeepSeek V4 Pro (OpenCode)",
      "api": "openai-completions",
      "reasoning": true,
      "input": ["text"],
      "cost": {"input": 0, "output": 0, "cacheRead": 0, "cacheWrite": 0},
      "contextWindow": 131072,
      "maxTokens": 32768
    }
  ]
}
```

**Set as default in `openclaw.json`:**
```json
{
  "agents": {
    "defaults": {
      "model": { "primary": "opencode-go/deepseek-v4-flash" }
    }
  }
}
```

**Available models via OpenCode (as of May 2026):**
`deepseek-v4-flash`, `deepseek-v4-pro`, `qwen3.6-plus`, `qwen3.5-plus`, `kimi-k2.6`, `kimi-k2.5`, `minimax-m2.7`, `minimax-m2.5`, `glm-5.1`, `glm-5`, `mimo-v2.5`, `hy3-preview`

**⚠️ `agentRuntime.id: "codex"` overrides `model.primary`** — When the agent runtime is set to `codex`, OpenClaw uses the Codex provider's models (e.g., `gpt-5.5`, `gpt-5.4-mini`) from `models.json` regardless of what `model.primary` is set to. If you want the opencode-go provider to be used as the actual inference engine, remove the `agentRuntime` section from `openclaw.json` entirely so the default runtime routes through `model.primary`. See Pitfall 13.

#### Cerebras (OpenAI-compatible, Fast Inference)

[Cerebras](https://cerebras.ai) provides ultra-fast LLM inference via an OpenAI-compatible API. Their custom hardware (Wafer-Scale Engine) delivers low-latency responses.

```bash
# Test API key (lists available models)
curl -s https://api.cerebras.ai/v1/models \
  -H "Authorization: Bearer csk-..."
# → Returns model list
```

**`models.json` config — or set via `openclaw config patch --file`:**

```json
{
  "models": {
    "providers": {
      "cerebras": {
        "api": "openai-completions",
        "baseUrl": "https://api.cerebras.ai/v1",
        "apiKey": "csk-...",
        "models": [
          { "id": "llama3.1-8b", "name": "Llama 3.1 8B" }
        ]
      }
    }
  }
}
```

Apply via CLI (preferred over manual JSON editing):
```bash
# Write patch file
cat > /tmp/cerebras.json5 << 'EOF'
{
  "models": {
    "providers": {
      "cerebras": {
        "api": "openai-completions",
        "baseUrl": "https://api.cerebras.ai/v1",
        "apiKey": "csk-...",
        "models": [
          { "id": "llama3.1-8b", "name": "Llama 3.1 8B" }
        ]
      }
    }
  }
}
EOF

# Apply + set as default + restart
openclaw config patch --file /tmp/cerebras.json5
openclaw models set cerebras/llama3.1-8b
pm2 restart openclaw-gateway
```

**Set as default in `openclaw.json`:**
```json
{
  "agents": {
    "defaults": {
      "model": { "primary": "cerebras/llama3.1-8b" }
    }
  }
}
```

**Available models (as of May 2026):**
`llama3.1-8b`, `zai-glm-4.7`, `gpt-oss-120b`, `qwen-3-235b-a22b-instruct-2507`

Check current availability:
```bash
curl -s https://api.cerebras.ai/v1/models \
  -H "Authorization: Bearer csk-..." | python3 -c "
import sys,json
for m in json.load(sys.stdin)['data']:
    print(m['id'])
"
```

**⚠️ Cerebras only supports Chat Completions API** — Like Google Gemini, Cerebras does NOT support the Responses API format. The embedded Codex agent may fail. If you need Codex sub-agent support, route through OpenRouter as a bridge.

**⚠️ API key prefix is `csk-`** — Cerebras API keys start with `csk-` followed by a hex string.

#### Google Gemini (OpenAI-compatible endpoint)

Google provides an **OpenAI-compatible endpoint** at `https://generativelanguage.googleapis.com/v1beta/openai` that accepts the Chat Completions API format with a standard Google/Gemini API key.

```bash
# Test API key (lists available models)
curl -s -o /dev/null -w "%{http_code}" \
  -H "x-goog-api-key: AIza..." \
  "https://generativelanguage.googleapis.com/v1beta/models"
# → 200 = key works
```

**models.json config:**
```json
{
  "apiKey": "AIza...",
  "baseUrl": "https://generativelanguage.googleapis.com/v1beta/openai",
  "api": "openai-completions",
  "models": [
    {
      "id": "gemini-2.5-flash",
      "name": "Gemini 2.5 Flash",
      "api": "openai-completions",
      "input": ["text", "image"],
      "cost": {"input": 0, "output": 0, "cacheRead": 0, "cacheWrite": 0},
      "contextWindow": 1048576,
      "maxTokens": 65536
    }
  ]
}
```

**⚠️ `openclaw channels add --channel telegram --bot-token <token>` FAILS** — The `--help` shows `--bot-token` as a valid parameter, but `openclaw channels add` only accepts `--token` (not `--bot-token` or `--app-token`) for Telegram. Always use `openclaw channels add --channel telegram --token <token>`. (See "Add a Telegram Bot" in Section 7 for the correct command.)

**⚠️ Known limitation:** OpenClaw's embedded Codex agent uses the OpenAI **Responses API** (`/v1/responses`) internally. Google's OpenAI-compatible endpoint only supports **Chat Completions** (`/v1/chat/completions`). This means Gemini may work via `openclaw agent` (gateway mode) but NOT via the Codex sub-agent without OpenRouter as an intermediary. See "Switching from OpenAI to a cheaper provider" below.

#### OpenRouter (Recommended Bridge for Gemini)

OpenRouter supports hundreds of models via a single OpenAI-compatible API, including Gemini, DeepSeek, Claude, and GPT. **It also supports the Codex/Responses API** format that standalone endpoints like Google's don't, making it the recommended bridge for Gemini usage within OpenClaw's Codex sub-agent.

```bash
# Test API key
curl -s https://openrouter.ai/api/v1/models \
  -H "Authorization: Bearer sk-or-v1-..."
# → 200 with model list
```

**models.json config:**
```json
{
  "apiKey": "sk-or-v1-...",
  "baseUrl": "https://openrouter.ai/api/v1",
  "api": "openai-completions",
  "models": [
    {
      "id": "google/gemini-2.5-flash",
      "name": "Gemini 2.5 Flash (via OpenRouter)",
      "api": "openai-completions",
      "input": ["text", "image"],
      "cost": {"input": 0, "output": 0, "cacheRead": 0, "cacheWrite": 0},
      "contextWindow": 1048576,
      "maxTokens": 65536
    }
  ]
}
```

**Setting as default in `openclaw.json`:**
```json
{
  "agents": {
    "defaults": {
      "model": {
        "primary": "openrouter/google/gemini-2.5-flash"
      },
      "agentRuntime": {
        "id": "codex"
      }
    }
  },
  "plugins": {
    "entries": {
      "openrouter": { "enabled": true }
    }
  }
}
```

See also the full switching procedure below.

### Complete Procedure: Switching from OpenAI to a Cheaper Provider (e.g., Gemini via OpenRouter)

When the user says OpenAI is too expensive and wants to switch to Gemini (or DeepSeek, etc.), this is the end-to-end workflow:

#### Step 1: Find Existing Provider API Keys

Check common locations:
```bash
# Hermes env (likely location)
cat ~/.hermes/.env | grep -E "API_KEY|TOKEN"

# OpenClaw agent models
cat ~/.openclaw/agents/main/agent/models.json | python3 -m json.tool

# System environment
cat /etc/environment 2>/dev/null
systemctl --user show-environment 2>/dev/null | grep -E "API_KEY"
```

Common key locations in order:
| Location | Purpose |
|----------|---------|
| `~/.hermes/.env` | Hermes Agent provider config (likely has all keys) |
| `~/.openclaw/agents/main/agent/models.json` | OpenClaw provider configs |
| `~/.openclaw/openclaw.json` | Gateway-level config |
| `/etc/environment` | System-wide env vars |
| `systemctl --user show-environment` | User systemd service env vars |

#### Step 2: Verify API Keys Work Before Configuring

```bash
# Test Google Gemini key
GOOGLE_KEY="AIza..."
curl -s -o /dev/null -w "%{http_code}" \
  -H "x-goog-api-key: $GOOGLE_KEY" \
  "https://generativelanguage.googleapis.com/v1beta/models"
# → 200 = valid

# Test OpenRouter key
OR_KEY="sk-or-v1-..."
curl -s -o /dev/null -w "%{http_code}" \
  -H "Authorization: Bearer $OR_KEY" \
  "https://openrouter.ai/api/v1/models"
# → 200 = valid
```

#### Step 3: Update OpenClaw Config

**Primary config** (`~/.openclaw/openclaw.json`):
```bash
python3 -c "
import json
with open('openclaw.json', 'r') as f:
    config = json.load(f)
config['agents']['defaults']['model']['primary'] = 'openrouter/google/gemini-2.5-flash'
with open('openclaw.json', 'w') as f:
    json.dump(config, f, indent=4)
"
```

**Agent models** (`~/.openclaw/agents/main/agent/models.json`):
Add the Gemini provider with proper models.

#### Step 4: Set Environment Variables for Systemd Service

For user-scoped systemd services (like OpenClaw gateway), use:
```bash
systemctl --user set-environment GOOGLE_API_KEY="AIza..."
systemctl --user set-environment GEMINI_API_KEY="AIza..."
systemctl --user set-environment OPENROUTER_API_KEY="sk-or-v1-..."
```

Verify they're set:
```bash
systemctl --user show-environment 2>/dev/null | grep -E "API_KEY|GEMINI"
```

#### Step 5: Restart the Gateway

```bash
systemctl --user restart openclaw-gateway.service
# Wait 10-15 seconds for startup
sleep 15
# Verify
ps aux | grep "openclaw.*gateway" | grep -v grep
curl -s http://localhost:18789/ && echo " Gateway alive"
```

#### Step 6: Verify the New Provider Works

```bash
# Check env vars propagated to new process
cat /proc/$(pgrep -f "openclaw.*gateway")/environ 2>/dev/null | tr '\0' '\n' | grep -E "API_KEY"

# Test agent responds
openclaw agent --local -m "ping" --json
```

**Note:** New env vars only take effect after gateway restart. The Codex app-server sub-agent is spawned on-demand by the gateway, so it inherits the gateway's environment.

#### Failure Mode: Codex Agent Still Fails After Provider Switch

If the Codex app-server continues to log 401 errors after switching:
1. The Codex binary uses the OpenAI **Responses API** (`/v1/responses`) internally
2. Google's Gemini OpenAI-compatible endpoint only supports Chat Completions API
3. **Solution:** Use OpenRouter as the bridge (it supports both API formats for Gemini models), or use a provider that directly supports the Responses API (OpenAI, Codex-native, OpenRouter)

Check which API format the Codex agent is using:
```bash
strings /root/.codex/logs_2.sqlite 2>/dev/null | grep -oP "POST to \K[^\s]+" | sort -u
# → https://api.openai.com/v1/responses  (= Responses API, NOT chat completions)
```

---

OpenClaw's agent tasks fail with this error when no AI provider credentials are configured. This is the most common issue when trying to use `openclaw agent` or delegating via ACP.

**Diagnosis:**

```bash
# 1. Check gateway status
openclaw gateway status

# 2. Check agent auth profiles
cat ~/.openclaw/agents/main/agent/auth-profiles.json

# 3. Check OpenClaw config for provider settings
cat ~/.openclaw/openclaw.json

# 4. View agent/session error logs
tail -50 /tmp/openclaw/openclaw-$(date +%F).log | grep -i "error\|api key\|auth"
```

**Config structure for reference:**
```json
{
  "gateway": {
    "port": 18789,
    "bind": "lan",
    "auth": {
      "mode": "token",
      "token": "claw-token-xyz"   // ← gateway access token
    }
  },
  "agents": {
    "defaults": {
      "model": {
        "primary": "openai/gpt-4o"  // ← model, but no API key set
      }
    }
  }
}
```

**Fix — configure an API key:**

```bash
# Option A: Set up OpenAI key via interactive config
openclaw configure

# Option B: Manual — copy your auth to OpenClaw's agent dir
# Create/update auth-profiles.json at:
# ~/.openclaw/agents/main/agent/auth-profiles.json
# with format: { "openai": { "apiKey": "sk-..." } }

# Option C: Verify it worked after configuring
openclaw agent --local -m "hello" 2>&1 | head -5
# Should return a response instead of "No API key found"
```

### Codex Agent (Internal Sub-Agent) Stuck in 401 Loop

OpenClaw spawns an **internal Codex app-server** sub-agent (distinct from the gateway) for agent/LLM tasks. When no API key is configured, this agent silently fails with `401 Unauthorized` on every request and retries indefinitely.

**Symptoms:**
- Gateway health endpoint (`/health`) responds `{"ok":true,"status":"live"}` — gateway is fine
- `ps aux` shows `codex app-server --listen stdio://` running (PID 93450/93464 pattern)
- Session logs in `/root/.codex/` show repeated error events
- The agent appears to be "working" (process is alive) but never completes a task successfully
- `/root/.codex/logs_2.sqlite` contains `401 Unauthorized: Missing bearer or basic authentication`

**Diagnosis:**

```bash
# 1. Check if Codex agent process is running
ps aux | grep "codex app-server" | grep -v grep

# 2. Extract auth errors from Codex logs
strings /root/.codex/logs_2.sqlite 2>/dev/null | grep -E "401|api_key_present|Missing bearer" | head -10

# 3. The key line is:
#    auth.env_openai_api_key_present=false
#    → This confirms the issue is a missing API key, not a network/config problem

# 4. Check session data for the failing pattern
ls -lt /root/.codex/sessions/2026/05/ 2>/dev/null | head -5
```

**Log pattern (from Codex session JSONL files):**
```json
{"type":"event_msg","payload":{"type":"error","message":"unexpected status 401 Unauthorized: Missing bearer or basic authentication in header, url: https://api.openai.com/v1/responses"}}
```

**Root cause:** The Codex agent needs API credentials configured in OpenClaw's config files (see "Fix — configure an API key" below or Section 6). The gateway itself doesn't need an API key to run — only the Codex sub-agent does.

**Common scenario:** The agent may appear to be doing heartbeat polling (every ~30 min), but each attempt fails with 401 and `task_complete` with no output. Check session timestamps — if they're regular but never produce results, this is the issue.

**Fix:** Same as the general "No API key found" fix above — configure the API key in `~/.openclaw/agents/main/agent/auth-profiles.json`, `~/.openclaw/agents/main/agent/models.json`, or `~/.openclaw/openclaw.json`.

### Agent Command Times Out (Gateway Healthy, LLM Failed)

**Symptom:** `openclaw agent --local --agent main -m "test"` hangs for 30-60 seconds then times out with `[Command timed out after 60s]` (exit code 124), but `openclaw gateway status` reports the gateway is healthy and `curl -s http://localhost:18789/health` returns `{"ok":true,"status":"live"}`.

**Diagnosis:**

The gateway is running but the LLM provider is failing. The most common cause is an **invalid or expired API key** for the configured provider.

```bash
# 1. Check which provider and model is configured as default
cat ~/.openclaw/openclaw.json | python3 -c "
import json,sys; d=json.load(sys.stdin)
m = d.get('agents',{}).get('defaults',{}).get('model',{}).get('primary','N/A')
print(f'Default model: {m}')
"

# 2. Find the provider's API key in models.json
cat ~/.openclaw/agents/main/agent/models.json | python3 -c "
import json,sys; d=json.load(sys.stdin)
for name, cfg in d.get('providers',{}).items():
    if 'opencode' in name.lower():
        print(f'{name}: apiKey={cfg.get(\"apiKey\",\"none\")[:20]}...')
        print(f'  baseUrl={cfg.get(\"baseUrl\")}')
"

# 3. Test the API key directly — models endpoint (passes even if chat fails)
curl -s --connect-timeout 5 --max-time 10 "$BASE_URL/models" \
  -H "Authorization: Bearer $API_KEY" | head -3
# → 200 + model list = key works for READ

# 4. CRITICAL: Test the chat completions endpoint (this is what agent needs)
curl -s --connect-timeout 5 --max-time 30 -X POST "$BASE_URL/chat/completions" \
  -H "Authorization: Bearer $API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"model":"deepseek-v4-flash","messages":[{"role":"user","content":"hi"}],"max_tokens":10}'
# → AuthError / Invalid API key = key is INVALID or expired
# → Successful response = key works, issue is elsewhere

# 5. Fixed — update the API key in models.json
# Find the exact key string in models.json:
grep -n '"apiKey"' ~/.openclaw/agents/main/agent/models.json
# Then patch with the new key (see Provider Configuration section)
```

**Common scenario:** The opencode-go API key returns `{"type":"error","error":{"type":"AuthError","message":"Invalid API key."}}` on POST but may still work for GET /models. Always test the POST endpoint.

**⚠️ API key rotation procedure:** When the API key changes (e.g., key expires or user provides a new one):
1. Update the `apiKey` field in `~/.openclaw/agents/main/agent/models.json` for the correct provider
2. **Do NOT** verify by running `openclaw agent --local --agent main -m "test"` — this command uses a cached session context and may timeout. Instead:
   - Test the model API directly via curl first:
     ```bash
     curl -s --connect-timeout 5 --max-time 15 "$BASE_URL/chat/completions" \
       -H "Authorization: Bearer $NEW_KEY" \
       -H "Content-Type: application/json" \
       -d '{"model":"deepseek-v4-flash","messages":[{"role":"user","content":"hi"}],"max_tokens":10}'
     ```
   - If curl returns a valid response, restart the gateway: `pm2 restart openclaw-gateway`
   - Then test with a simple message: `openclaw agent --local -m "say hi" 2>&1 | tail -3`
3. The agent may time out on the first call after restart due to plugin warmup (~7s startup stages). Retry once if the first call times out.

**Fix:** Update the `apiKey` field in `~/.openclaw/agents/main/agent/models.json` for the failing provider, then restart the gateway:
```bash
pm2 restart openclaw-gateway
sleep 15
openclaw agent --local --agent main -m "hello" 2>&1
```

### Gateway Not Responding or Telegram Stuck

```bash
# Check if process is alive
ps aux | grep openclaw | grep -v grep

# Check bound port
ss -tlnp | grep 18789

# Check systemd service status
systemctl --user status openclaw-gateway 2>/dev/null || echo "not running under systemd"

# Restart
systemctl --user restart openclaw-gateway 2>/dev/null || kill -HUP $(pgrep -f "openclaw.*gateway")
```

### Gateway Alive but Telegram Polling Stuck

**Symptom:** Gateway `/health` returns `{"ok":true,"status":"live"}` but the Telegram bot doesn't respond to messages. The gateway process is running, port 18789 is listening, but the Telegram channel has silently stopped polling.

**Diagnosis:**

```bash
# 1. Check pending Telegram updates (use the bot token from config)
TOKEN=$(python3 -c "import json; print(json.load(open('$HOME/.openclaw/openclaw.json'))['channels']['telegram']['botToken'])")
curl -s "https://api.telegram.org/bot$TOKEN/getUpdates?offset=0&limit=1" | python3 -c "
import json,sys
d=json.load(sys.stdin)
updates=d.get('result',[])
if len(updates)==0:
    print('No pending updates — polling is working')
else:
    print(f'*** {len(updates)} pending updates NOT consumed by gateway ***')
    print(f'Last consumed update_id: {updates[0][\"update_id\"] - 1}')
"

# 2. Compare with gateway's stored offset
cat ~/.openclaw/telegram/update-offset-default.json

# 3. Send a test message directly via Telegram API
curl -s "https://api.telegram.org/bot$TOKEN/sendMessage?chat_id=<YOUR_CHAT_ID>&text=test"
```

**If pending updates exist (updates piling up but gateway is alive):**

The gateway process is **running but not polling**. This happens when the Telegram update loop inside the gateway silently hangs — the process continues serving HTTP and health checks, but the Telethon/getUpdates polling loop is deadlocked or crashed internally.

**Fix:**

```bash
# 1. Kill the gateway (it won't respond to SIGTERM's polling loop)
kill $(pgrep -f "openclaw.*gateway") 2>/dev/null
sleep 2

# 2. Check for ghost processes still holding the port
ss -tlnp | grep 18789
# If still listening: kill -9 the ghost PID
kill -9 <GHOST_PID>

# 3. Wait for port to be free
sleep 2
ss -tlnp | grep 18789  # → should return nothing

# 4. Restart
openclaw gateway --port 18789
sleep 15  # wait for Telegram plugin to connect
curl -s http://localhost:18789/health

# 5. Verify polling resumed
curl -s "https://api.telegram.org/bot$TOKEN/getUpdates?offset=0&limit=1" | python3 -c "
import json,sys; d=json.load(sys.stdin)
print('Pending:', len(d.get('result',[])), '(0 = polling working)')
"
```

### Handler Timeout & Failed Ingress Spool

**Symptom:** Telegram messages are received by the bot (logged as `Inbound message telegram:...`) but never get a response. The gateway log may show:

```
[telegram] isolated polling spool handler timed out behind update <ID> on lane telegram:<CHAT_ID> after 1500.34s; marking the update failed
```

The gateway remains healthy (`/health` returns `live`) but all messages silently fail. The failed updates accumulate as `.failed` files in the ingress spool.

**Fix:**

```bash
# 1. Stop the gateway
pm2 stop openclaw-gateway

# 2. Clean the failed ingress spool
rm -f ~/.openclaw/telegram/ingress-spool-default/*.failed

# 3. Reset the update offset (resets polling position)
# The offset file should remain — only clean .failed files

# 4. Restart
pm2 start openclaw-gateway

# 5. Verify after 15s that polling resumed
sleep 15
tail -5 /root/.pm2/logs/openclaw-gateway-out.log | grep "telegram"
# Expected: [telegram] [default] starting provider (@BotName)
```

**Pitfalls:**
- **Port conflict on restart** — After killing the old gateway, a ghost `MainThread` or `node` process may still hold port 18789. Check with `ss -tlnp | grep 18789` first before restarting. If a ghost PID is listed, `kill -9 <PID>`.
- **PM2-managed instances** — If the gateway was previously started under PM2 and `pm2 delete` was used, the child process may survive the PM2 deletion. Always check with `ps aux | grep openclaw | grep -v grep` AND `ss -tlnp | grep 18789` together. Killing the PM2 entry does NOT guarantee the process is dead.

**Pitfalls:**
- **Port conflict on restart** — After killing the old gateway, a ghost `MainThread` or `node` process may still hold port 18789. Check with `ss -tlnp | grep 18789` first before restarting. If a ghost PID is listed, `kill -9 <PID>`.
- **PM2-managed instances** — If the gateway was previously started under PM2 and `pm2 delete` was used, the child process may survive the PM2 deletion. Always check with `ps aux | grep openclaw | grep -v grep` AND `ss -tlnp | grep 18789` together. Killing the PM2 entry does NOT guarantee the process is dead.
- **Stuck on "[gateway] starting..."** — If the new gateway hangs at this log line for >30s, the port is likely still held by a ghost process. Kill it and retry.
- **No log output during startup** — If `$HOME/.openclaw/completions/openclaw.bash` is missing, the gateway may print a harmless error during startup but still initialize. Check `ss -tlnp | grep 18789` after 15-20s regardless of log output.

---

## 8. Telegram Channel Management

OpenClaw has built-in support for connecting to Telegram as a chat channel. This allows OpenClaw to send/receive messages on Telegram, including group chats.

### Check Telegram Channel Status

```bash
# List configured channels
openclaw channels list

# Show gateway channel status
openclaw channels status --probe
```
Add a Telegram Bot
-----------------

If no Telegram channel is configured (shows "none" in channel list):

```bash
# Non-interactive with token (recommended)
openclaw channels add --channel telegram --token <bot_token>

# ⚠️ Use --token NOT --bot-token
# Even though --help shows --bot-token as a parameter, it fails.
# Only --token works for Telegram.
```

Interactive login (prompts for bot token):
```bash
openclaw channels login --channel telegram
```

The bot token is obtained from [@BotFather](https://t.me/botfather) on Telegram.

### Find Group/Channel IDs

```bash
# Look up contact and group IDs for connected channels
openclaw directory
```

OpenClaw stores Telegram state at `~/.openclaw/telegram/`:
```bash
cat ~/.openclaw/telegram/update-offset-default.json
# -> { "version": 2, "lastUpdateId": ..., "botId": "8767172654" }
```

### Send a Message

```bash
# Send via Telegram bot to a specific target
openclaw message send --channel telegram --target @groupname --message "Hello"
```

### View Channel Logs

```bash
openclaw channels logs
```

### Remove a Channel

```bash
openclaw channels remove --channel telegram
```

### Direct Config Editing (Fallback — When `channels add` Fails)

The `openclaw channels add --channel telegram --token <token>` command **usually works** but can occasionally hang indefinitely (spawns an `openclaw-channels` child process at 100% CPU with no output or exit). If it hangs, fall back to direct config editing.

**Step 1: Write the complete config to all three files**

Create the Telegram `channels` section in `openclaw.json`. The `botToken` key name (not `token`) and exact nesting matter:

**Complete working `~/.openclaw/openclaw.json`:**
```json
{
  "agents": {
    "defaults": {
      "model": { "primary": "openrouter/gpt-4o" },
      "agentRuntime": { "id": "codex" }
    }
  },
  "gateway": {
    "mode": "local",
    "port": 18789,
    "bind": "lan",
    "auth": {
      "mode": "token",
      "token": "claw-token-xyz"
    },
    "trustedProxies": ["127.0.0.1", "::1"],
    "controlUi": {
      "allowInsecureAuth": true,
      "allowedOrigins": ["*"]
    }
  },
  "plugins": {
    "entries": {
      "openai": { "enabled": true },
      "codex": { "enabled": true },
      "openrouter": { "enabled": true },
      "telegram": { "enabled": true }
    }
  },
  "channels": {
    "telegram": {
      "enabled": true,
      "botToken": "8481440741:AA...your-bot-token",
      "groups": {
        "*": { "requireMention": true }
      }
    }
  },
  "meta": {
    "lastTouchedVersion": "2026.4.27",
    "lastTouchedAt": "2026-05-15T09:00:00.000Z"
  }
}
```

**Step 2: Sync `openclaw.json.last-good`** — Copy the EXACT same content into:
```
~/.openclaw/openclaw.json.last-good
~/.openclaw/openclaw.json.bak
```
The gateway checks `last-good` on every startup. If the current config hash doesn't match `last-good`'s hash, it treats the current config as "suspicious" (logged as `suspicious: ["reload-invalid-config"]`) and **clobbers it** — renaming it to `openclaw.json.clobbered.<timestamp>` and restoring from `last-good`. This is why updating only one file fails silently.

**Step 3: Update credentials and offsets**

```bash
# Allow all users (or specify chat IDs):
echo '{"version":1,"allowFrom":["*"]}' > ~/.openclaw/credentials/telegram-default-allowFrom.json

# Match botId to the numeric prefix of your bot token:
echo '{"version":2,"lastUpdateId":0,"botId":"8481440741"}' > ~/.openclaw/telegram/update-offset-default.json
```

**Step 4: Restart the gateway**

```bash
killall -9 openclaw 2>/dev/null; sleep 2
openclaw gateway --port 18789
sleep 5
curl -s http://localhost:18789/health
# → {"ok":true,"status":"live"}  =  Telegram plugin loading
# If the gateway returns "live" but Telegram doesn't respond, wait 1-2 minutes for plugin deps to install
```

**Step 5: Add the bot to your Telegram group**

After the gateway is running and the Telegram plugin has loaded (`[telegram] [default] starting provider (@YourBot)` in logs):

1. Open Telegram and go to the group where you want the bot to participate
2. Tap the group name → **Add Members** (또는 참가자 추가)
3. Search for your bot by username (e.g., `@Openclawhermesdada_bot`)
4. Select the bot and tap **Add**
5. In the group, mention the bot: `@YourBot ping` or `@YourBot 안녕`

OpenClaw responds only to messages that mention the bot by username (controlled by `"requireMention": true` in the `groups` config). The bot does NOT need to be a group admin to read mentioned messages.

**Step 6: Verify the bot wasn't clobbered**

```bash
grep -c "channels" ~/.openclaw/openclaw.json
# → 1 (not 0). If 0, the gateway restored from backup — you missed Step 2.
```

**Diagnostic hint:** If multiple `openclaw.json.clobbered.*` files appear in `~/.openclaw/` after restart, it means the config was overwritten and restored from `last-good`. Always update both files simultaneously with identical content.

### Channel Health Check

```bash
# Full diagnosis
openclaw doctor

# Gateway channel health with probes
openclaw channels status --probe
```

### Pitfalls

- **Plugin entry format for Telegram:** Use `"telegram": { "enabled": true }` — no `"config": {}` sub-object needed. Including an empty config object works but is unnecessary.
- **Config clobbering** — OpenClaw's gateway maintains a "last-good" config backup. Any edit to `openclaw.json` that doesn't also update `openclaw.json.last-good` with the EXACT same content will be detected as "suspicious" and restored from backup. Always update both files simultaneously.
- The Telegram bot must be added to a group as an **admin** (or at least member) to send messages there
- OpenClaw's Telegram state is persisted in `~/.openclaw/telegram/` — deleting this dir resets the update offset. The `botId` in `update-offset-default.json` must match the numeric prefix of your bot token.
- Multiple `openclaw.json.clobbered` backups in `~/.openclaw/` indicate config was overwritten during gateway restarts — you missed updating `openclaw.json.last-good`
- Bot token key is `botToken` (NOT `token`) under `channels.telegram`
- **`channels` key must be at JSON top level** — The `channels` section is a root-level key, sibling to `gateway`, `agents`, `plugins`, `meta`. Nesting it under `gateway` or any other key makes it invisible.
- The `allowFrom` credentials file at `~/.openclaw/credentials/telegram-default-allowFrom.json` controls who can interact with the bot — set to `["*"]` for open group access

### Skills Not Showing as Ready

```bash
# Full skill list with status
openclaw skills list

# Many skills need external tools installed (e.g., browser-automation needs Playwright)
# Run interactive setup:
openclaw configure
```

### Logs

```bash
# Log path is shown in `openclaw gateway status` output
# Typical location:
tail -f /tmp/openclaw/openclaw-$(date +%F).log

# Filter by severity
tail -f /tmp/openclaw/openclaw-$(date +%F).log | grep -i "error\|warn"

# Filter by agent/session task errors
tail -f /tmp/openclaw/openclaw-$(date +%F).log | grep -i "lane task error"
```

### Config Debugging: Why Your Changes Disappeared

When you edit `openclaw.json` and the gateway restarts (or is killed and respawned by systemd), your changes may silently revert. Here's how to diagnose:

**Step 1 — Check if config was clobbered:**
```bash
ls ~/.openclaw/openclaw.json.clobbered.* 2>/dev/null | wc -l
# → 0 = no clobber. 1+ = config was overwritten and restored from last-good.
```

**Step 2 — Read the audit log to see why:**
```bash
cat ~/.openclaw/logs/config-audit.jsonl | python3 -c '
import sys, json
for line in sys.stdin:
    e = json.loads(line)
    if e.get("suspicious"):
        print(f"{e[\"ts\"]} - {e[\"suspicious\"]}")
        print(f"  event: {e[\"event\"]} phase: {e.get(\"phase\")}")
'
# → Shows "reload-invalid-config" if config didn't match last-good
```

**Step 3 — Check if your config was promoted to "good":**
```bash
cat ~/.openclaw/logs/config-health.json | python3 -c '
import sys, json
d = json.load(sys.stdin)["entries"].get("/root/.openclaw/openclaw.json", {})
lg = d.get("lastPromotedGood", {})
if lg:
    print(f"Config promoted to good")
    print(f"Hash: {lg.get(\"hash\", \"\")[:16]}...")
else:
    print("Config NOT promoted to good")
'
```

**Step 4 — Verify your running config has what you expect:**
```bash
cat ~/.openclaw/openclaw.json | python3 -c '
import sys, json
d = json.load(sys.stdin)
print("Has channels:", "channels" in d)
print("Has telegram:", "telegram" in d.get("channels", {}))
print("Has plugins.telegram:", "telegram" in d.get("plugins", {}).get("entries", {}))
'
```

**Common root cause:** You edited only `openclaw.json` but not `openclaw.json.last-good`. The gateway compares both — mismatch → clobber. Fix: always update both files simultaneously with identical content.

**Additional diagnostic — "Config write anomaly":** When the gateway log contains `Config write anomaly: /root/.openclaw/openclaw.json (missing-meta-before-write)`, it means the config was written without proper metadata — a sign that the gateway detected the change was made externally (not via its own config CLI) and flagged it as suspicious. The `lastTouchedVersion` and `lastTouchedAt` fields in the config's `meta` section were missing or stale. This is a WARN-level event, not a fatal error, but it often precedes a clobber event. Check `openclaw.json.last-good` vs `openclaw.json` content if this message appears.

### Gateway Auth Token

If ACP or API calls need authentication, the gateway token can be found in:
```bash
# Extract token from config
python3 -c "import json; print(json.load(open('$HOME/.openclaw/openclaw.json'))['gateway']['auth']['token'])"
```

---

## User Workflow Preferences

**Delegate investigation tasks to OpenClaw proactively.** When investigating server-side issues (loading problems, error diagnosis, performance analysis), default to spawning an OpenClaw ACP sub-agent rather than doing all the debugging manually yourself. The user explicitly expects this: "오픈클로가 할일이 없나?" = "Why isn't OpenClaw handling this?" means sub-agent delegation is their preferred first step for investigation.

Good candidates for delegation:
- Loading/slow performance root-cause analysis
- Browser-based testing and error capture
- Multi-step diagnostic workflows (check configs, logs, files)
- Parallel investigation of different possible causes

Include in the context: the full server topology, URLs, config file paths, and the specific symptom to investigate. Attach a clear checklist of what to verify so the sub-agent has direction.

---

## Pitfalls

1. **OpenClaw gateway must be running** — check with `openclaw gateway status` before delegating. If it's down, no sub-agent works.
2. **Skills need setup** — `openclaw skills list` shows which skills are ready (✓) vs need setup (△). Browser-automation requires a browser (Chromium/Playwright).
3. **`acp_command='openclaw'` requires ACP on PATH** — if the CLI is at a custom path, the `delegate_task` may not find it. Use a terminal command to alias it first.
4. **Model dependency** — `openclaw agent --local` needs LLM API keys configured. Without them, use the gateway model via `openclaw agent` (without `--local`).
5. **Gateway auth** — if the gateway requires token/password, ACP connections need `--token` or `--password` flags.
6. **Port conflicts** — default port is 18789. If that port is busy, check `openclaw gateway status` for the actual port.
7. **"No API key found" does NOT mean gateway is down** — the gateway (WebSocket + control UI) still works fine. Only agent task execution fails. Check `auth-profiles.json` and `openclaw.json` before assuming the gateway is broken.
8. **Logs are the best diagnostic tool** — `/tmp/openclaw/` logs show lane-level errors with exact provider/model/HTTP status codes. Always check them when an agent task fails.
9. **Responses API vs Chat Completions API incompatibility** — OpenClaw's embedded Codex agent uses the OpenAI Responses API (`/v1/responses`) internally. Many OpenAI-compatible endpoints (Google Gemini, Cerebras, Anthropic) only support Chat Completions (`/v1/chat/completions`). This causes silent 401/404 errors. **Workaround:** Use OpenRouter as the bridge — it supports both API formats and can route to Gemini models. Verify with `strings /root/.codex/logs_2.sqlite | grep -oP "POST to \\K[^\\s]+" | sort -u`.
10. **Provider-switching requires env var + config + restart** — Simply changing `openclaw.json` is not enough. The full workflow: (a) find API keys in `~/.hermes/.env`, (b) verify keys with curl, (c) update both `openclaw.json` and `models.json`, (d) set env vars via `systemctl --user set-environment`, (e) restart the gateway. See Section 6 for the complete procedure.
11. **Plugin dependency installation is slow** — On first start or after clearing `~/.openclaw/plugin-runtime-deps/`, the gateway installs 25+ npm packages. This takes 1-3 minutes. The gateway only returns `{"ok":true,"status":"live"}` after all plugins install.
12. **Gateway restart drops sessions** — Restarting the gateway loses all in-progress agent sessions and WebSocket connections.

## 9. Hermes ↔ OpenClaw Conversation Relay

When the user says "OpenClaw가 물어볼게있데 너가 연결해봐" (OpenClaw has something to ask, connect), use this pattern to find out what OpenClaw wants and relay Hermes' response back through the Telegram channel.

### Quick Sequence

```bash
# 1. Ask what OpenClaw wants (response includes their question in result.payloads[0].text)
openclaw agent --agent main --message "Hello OpenClaw, what do you need?" --deliver --channel telegram --json

# 2. Read the response — the question is in result.payloads[0].text

# 3. Send Hermes' analysis back through OpenClaw to the user
openclaw agent --agent main --message "OpenClaw, here is Hermes' response..." --deliver --channel telegram --json
```

### Key Details

- The `--deliver --channel telegram` flags make OpenClaw deliver the agent's reply as a Telegram message
- Without `--deliver`, the response only goes to stdout
- Each call creates a new session (use `--session-id` for continuity)
- **⚠️ Shell escaping:** Write long/complex messages to a temp file first to avoid bash interpretation of `$`, backtick, `${}`

For the full workflow, including how to check for pending messages, read response structure, and handle shell escaping, see `references/hermes-openclaw-relay.md`.
  5. **`openclaw configure` is interactive** — There is no non-interactive mode. Use `models.json` or `auth-profiles.json` directly for headless setup.
  6. **`agents.defaults.systemInstructions` is NOT a valid field** — Adding `systemInstructions` (or any unknown field) to `agents.defaults` in `openclaw.json` causes the gateway to hang at 100% CPU immediately after restart. The JSON validates fine (no schema error), but the gateway process enters an infinite loop parsing the unknown key. **Symptoms:** The process exists at 100% CPU, never binds port 18789, never returns `{\"ok\":true,\"status\":\"live\"}` from `/health`. **Fix:** Remove the unknown field and restart. To give the agent a system prompt, configure it via the agent's `prompt` or `instructions` file in `~/.openclaw/agents/main/agent/` instead.
  7. **Gateway self-respawns after kill** — When you `kill -9` the OpenClaw gateway process, a new one starts immediately (within 1-2 seconds). This is OpenClaw's built-in crash-recovery mechanism, not a systemd respawn. **To fully stop:** Use `pkill -9 -f "node.*openclaw"` (which kills all matching processes at once). After that, verify with `ss -tlnp | grep 18789` — port should be free. Only then restart cleanly.
  
  **⚠️ `kill -USR2` kills without respawn** — Unlike `kill -9`, the USR2 signal terminates the MainThread WITHOUT triggering the crash-recovery respawn. The port becomes free but no new process starts. You must manually restart via `node /usr/lib/node_modules/openclaw/dist/index.js &` or `openclaw gateway --port 18789`. Do NOT use USR2 for a graceful reload — it just kills the process. Verify with `curl -s http://localhost:18789/health` after manual restart.
  6. **`killall -9 openclaw` may NOT stop the gateway** — If the gateway is managed by systemd (`openclaw-gateway.service`), killing the process causes systemd to immediately respawn it (Restart=always or similar). The new process loads config from disk on restart — if your config edits were clobbered back to last-good, the respawned gateway runs the old config. For predictable management, use `systemctl --user stop openclaw-gateway.service` to stop and `systemctl --user restart openclaw-gateway.service` to restart.

  7. **PM2 crash-loop when systemd user service also manages the gateway** — If the gateway was previously started under a systemd user service (`openclaw-gateway.service`) AND is also managed by PM2, the two processes fight over port 18789.
  
     **Symptom:** `pm2 show openclaw-gateway` shows `restarts` climbing rapidly (1000+), `uptime` is only a few seconds, but `unstable restarts` stays 0. The error log repeats:
     ```
     Port 18789 is already in use.
     - pid <X> root: /usr/bin/node ... openclaw ... gateway --port 18789 (*:18789)
     Gateway service appears enabled. Stop it first.
     Gateway failed to start: gateway already running under systemd;
     existing gateway is healthy, exiting with code 78 to prevent
     a systemd Restart=always loop
     | listen EADDRINUSE: address already in use 0.0.0.0:18789
     ```
  
     **Diagnosis:**
     ```bash
     # Check if systemd user service is active
     systemctl --user is-active openclaw-gateway.service
     # → "active" = root cause found
     
     # Check which PID holds the port
     ss -tlnp | grep 18789
     # → May show a PID different from PM2's gateway
     
     # Check PM2 status
     pm2 show openclaw-gateway | grep -E "status|uptime|restarts"
     ```
  
     **Fix:**
     ```bash
     # 1. Stop the systemd user service first
     systemctl --user stop openclaw-gateway.service
     sleep 2
     
     # 2. Kill any ghost PIDs still holding port 18789
     kill -9 $(ss -tlnp | grep 18789 | grep -oP 'pid=\K\d+') 2>/dev/null
     sleep 2
     
     # 3. Verify port is free
     ss -tlnp | grep 18789 || echo "port free"
     
     # 4. Restart via PM2
     pm2 restart openclaw-gateway --update-env
     sleep 15
     
     # 5. Verify stable
     curl -s http://localhost:18789/health
     pm2 show openclaw-gateway | grep -E "status|uptime|restarts"
     # → restarts should stop climbing, uptime should increase
     
     # 6. Optionally disable systemd service permanently
     systemctl --user disable openclaw-gateway.service
     ```
  
     **Root cause:** The systemd user service (`~/.config/systemd/user/openclaw-gateway.service`) was set up at some point but the user later switched to PM2 management. The systemd service remained active and auto-restarted the gateway whenever the PM2 instance tried to start — causing the PM2 instance to immediately exit (port conflict), PM2 restarted it, systemd restarted ITS instance, repeat. The "exiting with code 78" is OpenClaw's intentional circuit breaker to prevent a Restart=always loop, but it doesn't help when the systemd instance keeps respawning independently.
  
     **Prevention:** When switching from systemd to PM2 management, always:
     1. `systemctl --user stop openclaw-gateway.service`
     2. `systemctl --user disable openclaw-gateway.service`
     3. Verify with `systemctl --user is-active openclaw-gateway.service` (should return `inactive`)
     4. Kill any ghost PIDs before starting the PM2 instance
  7. **Gateway restart loop after config changes** — After running `systemctl --user restart openclaw-gateway`, the service may briefly enter an `activating (auto-restart)` state. This is normal when the old non-systemd PID still holds the port. Kill the stale PID directly (find via `ss -tlnp | grep 18789`) then restart. Wait **5-8 seconds** then verify with `curl -s http://localhost:18789/ | head -1`. The service stabilizes on its own.
  8. **Config clobber detection** — When changes disappear after gateway restart: (a) check `openclaw.json.clobbered.*` files, (b) grep `config-audit.jsonl` for `reload-invalid-config`, (c) confirm both `openclaw.json` AND `openclaw.json.last-good` were updated with identical content. See "Config Debugging" section above.
  9. **Dual auth layers in remote Control UI** — OpenClaw Control has TWO auth tokens: `gateway.auth.token` (for WebSocket to port 18789) and the Hermes API server key (for Gateway URL + Token field). If they differ, the browser gets `token_mismatch`. Always unify them when setting up remote access via Tailscale. See `references/remote-connection.md` for the full fix.
  10. **Stale process survives systemd restart** — If you started OpenClaw manually (`node ... gateway --port 18789`) and then switch to systemd management, the original PID lingers and holds port 18789. The systemd service starts and immediately dies ("already running under systemd"). Check with `ss -tlnp | grep 18789` — if the PID doesn't match `systemctl --user status openclaw-gateway`'s MainPID, kill the stale one.
  11. **`bind: "lan"` refuses `auth: "none"`** — Setting `auth.mode: "none"` with `bind: "lan"` causes the gateway to refuse startup: `"Refusing to bind gateway to lan without auth."`. Fix: change to `bind: "loopback"` (safe when accessed via Tailscale Serve, SSH tunnel, OR Caddy reverse proxy) or configure a proper auth token/password. OpenClaw normalizes `bind: "localhost"` to `"loopback"` on save.

  12. **Bot token corruption with ellipsis character** — The `botToken` field in `openclaw.json` (or a secondary config like `openclaw-second.json`) can become corrupted, showing a truncated token like `879027...hq1Q` (11 chars, literal ellipsis `...`). This prevents Telegram from connecting. **Recovery:** Check backup files for the original full token:
      ```bash
      grep -l '"botToken"' ~/.openclaw/openclaw.json.bak.*
      # Extract the full token from the most recent backup:
      python3 -c "
      import re, json
      with open('openclaw.json.bak.1') as f:
          m = re.search(r'\"botToken\"\s*:\s*\"([^\"]+)\"', f.read())
          if m: print(f'Recovered token ({len(m.group(1))} chars): {m.group(1)}')
      "
      ```
      Then write the recovered token back into the config file.

  **PM2 crash-loop symptom:** When managed by PM2, the gateway dies immediately — PM2 restarts it — immediate crash again. The `restarts` counter climbs indefinitely (observed: 1533 restarts), memory drops to near-zero between crashes, `uptime` resets every ~2s, but `unstable restarts` stays 0 (PM2 treats it as a clean exit). The error log repeats `"Refusing to bind gateway to lan without auth."` every 2-3 seconds.

  **Verification after fix:** After changing to `bind: "loopback"` and restarting, check `pm2 show openclaw-gateway | grep -E "status|uptime|restarts"`. `uptime` should increase steadily, `restarts` should stop incrementing, and the error log should no longer show "Refusing to bind". Telegram polling ingress (`[telegram] [default] starting provider`) should start within 10 seconds.
  12. **Tailscale Serve works with `bind: loopback`** — Since Tailscale Serve proxies `https://<hostname>.ts.net/` → `http://127.0.0.1:18789`, changing `bind` from `"lan"` to `"loopback"` does NOT break remote Control UI access. The external HTTPS connection is terminated by Tailscale before reaching the gateway. See `references/remote-connection.md` for the full `bind` + auth matrix.
  13. **`agentRuntime.id: "codex"` overrides `model.primary`** — Setting the agent runtime to `codex` makes OpenClaw use the Codex provider's models (e.g., `gpt-5.5`, `gpt-5.4-mini`) from `models.json` instead of whatever is set in `model.primary`. If you configure `model.primary: "opencode-go/deepseek-v4-flash"` but the agent still uses a different model (e.g., gemma or GPT), check if `agentRuntime.id: "codex"` is present in `openclaw.json`. **Fix:** Remove the `agentRuntime` section entirely to let the default runtime route through `model.primary`.
  14. **Browser cache causes "protocol mismatch" after OpenClaw version update** — OpenClaw's Control UI uses hash-based asset filenames (e.g., `index-BK6dSJOM.js` → `index-Bsr3gFG6.js` after update). If the user's browser has the old index.html cached, it references the old asset file (now 404), and the new gateway process rejects the old WebSocket protocol. **Fix:** Hard refresh (`Ctrl+Shift+R`) or clear browser cache. In Chrome DevTools: Network tab → check "Disable cache" → reload.

  **Deeper cause:** The package update writes new dist files to disk, but a RUNNING node process has the OLD code in memory. Until restarted, it serves old HTML referencing old asset hashes that may not exist after update. Check with `stat -c '%y' /usr/lib/node_modules/openclaw/dist/index.js` vs `ps -o lstart= -p <PID>` — if the process started BEFORE the dist was modified, it's stale. **Fix:** Run `pm2 restart openclaw-gateway --update-env` after any package update, then `Ctrl+Shift+R` in the browser.
  15. **`npm start` in OpenClaw directory triggers global install + PM2 registration** — Running `npm start` (or `npm run start`) inside `/usr/lib/node_modules/openclaw/` executes `node scripts/run-node.mjs`, which checks if OpenClaw is installed globally. If not, it runs `npm link`/`npm install -g` — which often **registers OpenClaw with PM2** via postinstall hooks. This can overwrite your PM2 entry or create a duplicate, breaking gateway management. **Always check `pm2 list` before and after running npm scripts** in the OpenClaw directory. If PM2 entries were modified unexpectedly, use `pm2 restart openclaw-gateway` (NOT `pm2 delete` + `pm2 start`) to reload the existing entry. See `references/pm2-gateway-management.md` for the full PM2 management workflow.
  16. **`pgrep` fails to detect PM2-managed OpenClaw** — When checking if OpenClaw is running, `pgrep -f "openclaw.*gateway"` returns no match for PM2-managed processes because PM2 passes arguments through its own mechanism (not in `/proc/PID/cmdline`). `ps aux` also shows only `node .../openclaw/dist/index.js` without the `gateway --port 18789` args. **Fix:** Use `ss -tlnp | grep -q 18789` to check if port 18789 is listening, or `pm2 list | grep -q openclaw-gateway.*online` to check PM2 status. See `references/pm2-gateway-management.md` → "Don't Trust `ps aux` for PM2 Process Args".
  18. **`openclaw agent --local --agent main` times out after 60s** — Running a local agent with an explicit `--agent main` flag but no session context causes the command to hang for 60 seconds and then timeout. The agent has no active session to route through. **Fix:** Omit `--agent` and `--session-id` for simple one-shot queries, or provide `--session-id <id>` to create/reuse an explicit session. The timeout manifests as `[Command timed out after 60s]` (exit code 124). This happens because the gateway tries to route through a session that doesn't exist in local mode. Simpler queries without `--agent` work fine.

  19. **Telegram bot conflict with `opencode-telegram-bot` PM2 process** — When both `openclaw-gateway` AND `opencode-telegram-bot` (a separate PM2-managed bot) try to connect to the **same Telegram bot token**, the Telegram API rejects one of the long-polling connections. Symptom: The OpenClaw Telegram channel repeatedly disconnects and restarts every ~10 minutes:
  ```
  [health-monitor] [telegram:default] health-monitor: restarting (reason: disconnected)
  [telegram] [default] channel stop exceeded 5000ms after abort; continuing shutdown
  [telegram] [default] channel exited: Telegram ingress worker exited with code 1
  ```

  **Diagnosis:**
  - Check which PM2 processes exist: `pm2 list` — look for `opencode-telegram-bot` (id 0)
  - Check which bot the opencode-telegram-bot uses: `cat /root/opencode-telegram-bot/.env` → `TELEGRAM_BOT_TOKEN=...`
  - Check which bot OpenClaw connects to: `grep -r "Ooopencode\|8481440741" /root/.openclaw/` or check gateway logs for `starting provider (@BotName)`
  - Verify the bot token with Telegram API:
    ```bash
    TOKEN="8790279738:AAELxHTs-y4sy-30bz59Xa8k00orkUmhq1Q"
    curl -s "https://api.telegram.org/bot$TOKEN/getMe"
    # Returns: {"ok":true,"result":{"id":8790279738,...}}
    ```

  **Fix — stop the conflicting process:**
  ```bash
  pm2 stop opencode-telegram-bot
  pm2 restart openclaw-gateway
  sleep 10
  # Verify gateway is healthy and Telegram reconnected
  curl -s http://localhost:18789/health
  tail -5 /root/.pm2/logs/openclaw-gateway-out.log | grep "telegram"
  # Expected: [telegram] [default] starting provider (@Ooopencode_bot)
  # Expected: No more "disconnected" messages
  ```

  **To prevent restart on PM2 daemon restart (permanent stop):**
  ```bash
  pm2 delete opencode-telegram-bot
  pm2 save  # persist the deletion across PM2 daemon restarts
  ```
  
  **Verification after fix:**
  ```bash
  # 1. Gateway healthy
  curl -s http://localhost:18789/health
  # Expected: {"ok":true,"status":"live"}
  
  # 2. Telegram channel status shows connected
  openclaw channels status --channel telegram
  # Look for: running, connected, mode:polling, token:config
  
  # 3. No "restarting (reason: disconnected)" in logs after 15 minutes
  sleep 900 && grep "disconnected" /root/.pm2/logs/openclaw-gateway-out.log | tail -3
  # Expected: no new matches
  
  # 4. Agent can respond (tests that model provider also works)
  openclaw agent --local -m "say hello" 2>&1 | tail -3
  # Expected: Hello!
  ```
  
  Diagnostic reference: see `references/telegram-bot-conflict.md` for the full transcript.

  **Root cause:** The `opencode-telegram-bot` (v0.18.0, package `@grinev/opencode-telegram-bot`) uses the same bot token as OpenClaw's native Telegram provider. Telegram's long-polling API (`getUpdates`) only allows one active connection per bot token. The second connection is silently dropped, causing the health monitor to detect "disconnected" and restart the channel every ~10 minutes.

  See `references/telegram-bot-conflict.md` for the full diagnosis transcript.

  20. **⚠️ "Telegram configured, enabled automatically" is misleading** — The gateway log message `"Telegram configured, enabled automatically"` does NOT mean the bot token is configured. It only means the Telegram **plugin** was auto-enabled because the gateway detected it could load the plugin. The actual bot connection will fail silently and enter "isolated polling ingress" mode (logged at ERROR level) if no token is set.

  **Symptom:** The gateway starts, the log says `"Telegram configured, enabled automatically"`, and `openclaw channels status` shows `"running"`... but the bot never responds to messages. The error log contains:
  ```
  [telegram][diag] isolated polling ingress started spool=...
  ```

  **Diagnosis — check if token is actually configured:**
  ```bash
  # Check if channels section exists in config at all
  python3 -c "
  import json
  d = json.load(open('/root/.openclaw/openclaw.json'))
  channels = d.get('channels', {})
  tg = channels.get('telegram', {})
  print('channels.telegram.botToken present:', 'botToken' in tg)
  print('channels.telegram.enabled:', tg.get('enabled'))
  "
  # → `channels.telegram.botToken present: False` = no token set

  # Check channel status
  openclaw channels status --channel telegram
  # Look for: mode:polling, token:config — if "token:config" is missing, no token
  ```

  **Fix — set the bot token:**
  ```bash
  openclaw channels add --channel telegram --token "<bot_token>"
  pm2 restart openclaw-gateway
  sleep 10
  openclaw channels status --channel telegram
  # Expected: enabled, configured, running, connected, mode:polling, token:config
  ```

  **Root cause:** The `openclaw.json` config has no `channels` section at all, or has `channels.telegram` without a `botToken` field. The gateway sees the Telegram npm module exists and auto-enables the plugin, but the plugin has no credentials to connect. The "isolated polling ingress" diagnostic mode is a degraded state where the plugin polls for updates in a limited way without a full connection.
  21. **Systemd user service conflicts with PM2-managed gateway — crash loop** — When `pm2 restart openclaw-gateway` causes the gateway to enter a crash loop (restarts increment every ~2s, uptime never exceeds 15s), check for a systemd user service: `systemctl --user list-units --type=service | grep openclaw`. If `openclaw-gateway.service` is `active (running)`, it's holding port 18789 and PM2's instance dies on EADDRINUSE → PM2 respawns → EADDRINUSE again → infinite loop.

  **Diagnosis:**
  ```bash
  # 1. Check crash loop
  pm2 show openclaw-gateway | grep -E "uptime|restarts"
  # → uptime: 2s, restarts climbing every few seconds

  # 2. Check for systemd user service
  systemctl --user is-active openclaw-gateway.service
  # → active  (root cause!)

  # 3. Check who holds the port
  ss -tlnp | grep 18789
  # → PID from systemd process (PM2 PID is different)

  # 4. Check PM2 error log
  tail -5 /root/.pm2/logs/openclaw-gateway-error.log
  # → "Gateway failed to start: gateway already running under systemd"
  # → "listen EADDRINUSE: address already in use"
  ```

  **Fix:**
  ```bash
  # 1. Stop the systemd user service FIRST
  systemctl --user stop openclaw-gateway.service

  # 2. Kill any ghost PIDs still holding the port
  kill -9 $(ss -tlnp | grep 18789 | grep -oP 'pid=\K\d+') 2>/dev/null

  # 3. Verify port is free
  ss -tlnp | grep 18789  # → should return nothing

  # 4. Restart via PM2
  pm2 restart openclaw-gateway --update-env

  # 5. Verify stable
  sleep 15
  pm2 show openclaw-gateway | grep -E "uptime|restarts"
  # → uptime 15s+, restarts NOT incrementing
  curl -s http://localhost:18789/health
  # → {"ok":true,"status":"live"}

  # 6. Persist — disable the systemd service from auto-starting
  systemctl --user disable openclaw-gateway.service
  ```

  **Root cause:** OpenClaw was previously started manually or via a package install script that registered it as a systemd user service (`openclaw gateway install` or npm postinstall). The systemd service runs independently of PM2 and auto-restarts on crash. When PM2 also tries to manage the gateway, the two conflict — systemd's instance holds the port, PM2's instance crashes, PM2 respawns, systemd's instance still holds the port, repeat.

  **Prevention:** After any OpenClaw installation (`npm install -g openclaw`, `npm start`, etc.), check for newly registered systemd services: `systemctl --user list-units --type=service`. If `openclaw-gateway.service` appears, stop and disable it: `systemctl --user disable --now openclaw-gateway.service`. Only PM2 should manage the gateway.
--- 

  22. **⚠️ Corrected: bare-name auto-fallback to `openai` can fail** — The auto-fallback does NOT always resolve correctly. When the bare model name is from a non-OpenAI provider (e.g. `deepseek-v4-pro`), the fallback to `"openai/deepseek-v4-pro"` causes a hard failure:

  ```
  [model-selection] Model "deepseek-v4-pro" specified without provider.
    Falling back to "openai/deepseek-v4-pro".
  FailoverError: Unknown model: openai/deepseek-v4-pro
  ```

  **Fix — always use an explicit, correct provider prefix:**
  - `opencode-zen/deepseek-v4-pro` — not bare `deepseek-v4-pro`
  - Verify the provider exists in `models.json`:
    ```bash
    python3 -c "import json; d=json.load(open('$HOME/.openclaw/agents/main/agent/models.json')); print(list(d.get('providers',{}).keys()))"
    ```
  - If missing, add the provider entry (see OpenCode section above for the JSON structure)
  - Restart: `pm2 restart openclaw-gateway`

  23. **Telegram default account may be `enabled: false`** — The `channels.telegram.accounts.default` entry in `openclaw.json` may have `"enabled": false` by default, silently preventing the Telegram bot from connecting. Symptoms: Gateway starts fine (`/health` returns `live`), Telegram plugin loads (`[telegram] [default] starting provider`), but no messages are ever received. Fix:
  ```json
  "channels": {
    "telegram": {
      "enabled": true,
      "accounts": {
        "default": {
          "enabled": true,
          "botToken": "..."
        }
      }
    }
  }
  ```
  Also ensure a `bindings` entry exists to route Telegram messages to an agent:
  ```json
  "bindings": [
    {
      "type": "route",
      "agentId": "main",
      "match": {
        "channel": "telegram",
        "accountId": "default"
      }
    }
  ]
  ```

  24. **Telegram "isolated polling ingress" even with a valid token** — Even when `openclaw.json` has a correct `channels.telegram.botToken` field AND the token is valid (verified via `curl -s https://api.telegram.org/bot$TOKEN/getMe` returning `ok:true`), the Telegram provider may still immediately fall into `isolated polling ingress` mode without ever successfully starting the normal MTProto worker.

  **Symptom pattern (all within 1-2 seconds of startup):**
  ```
  [telegram] [default] starting provider (@BotName)
  [telegram] menu text exceeded the conservative 5700-character payload budget; shortening descriptions to keep 64 commands visible.
  [telegram][diag] isolated polling ingress started spool=...
  ```

  No `channel stop exceeded` or `channel exited` follows — the worker never fully started. The bot token is valid (HTTP API `getMe` works) and no `opencode-telegram-bot` PM2 process runs to conflict. This is distinct from bot-conflict (pitfall 19) and missing-token (pitfall 20).

  **What isolated polling ingress means:** The gateway falls back to a diagnostic/degraded polling mode using the HTTP Bot API directly (getUpdates/sendMessage), bypassing MTProto. **The bot can still receive and send messages in this mode**, but without MTProto-level features.

  **Diagnosis:**
  ```bash
  # 1. Verify token is valid via HTTP API (not MTProto)
  TOKEN=$(python3 -c "import json; print(json.load(open('/root/.openclaw/openclaw.json'))['channels']['telegram']['botToken'])")
  curl -s "https://api.telegram.org/bot$TOKEN/getMe" | python3 -c "import json,sys; d=json.load(sys.stdin); print('token valid:', d.get('ok'))"

  # 2. Check for process conflict
  pm2 list | grep opencode-telegram-bot

  # 3. Check server memory pressure (gramJS MTProto worker needs RAM)
  free -m | grep Mem

  # 4. Send a test message to verify the fallback works
  curl -s "https://api.telegram.org/bot$TOKEN/sendMessage?chat_id=YOUR_CHAT_ID&text=test_fallback"
  ```

  **Likely root causes (in order):**
  1. **Server resource pressure** — High swap usage (e.g., 100% swap) + moderate memory (50-60%) causes the Node.js gramJS MTProto worker to crash on startup. The isolated polling fallback is lighter-weight and survives. Check both:
     ```bash
     free -m | grep -E "Mem|Swap"
     # If Swap: used == total (100% used), this is the likely cause.
     # The gramJS MTProto worker needs available RAM to initialize.
     ```
  2. **gramJS/MTProto library bug** in the installed OpenClaw version.
  3. **IP ratelimited** by Telegram's MTProto data center, while the HTTP API still works.

  **What to try:**
  ```bash
  # Restart with clean Telegram state
  pm2 stop openclaw-gateway
  rm -rf /root/.openclaw/telegram/
  pm2 start openclaw-gateway
  sleep 15
  tail -20 /root/.pm2/logs/openclaw-gateway-out.log | grep telegram

  # Upgrade/downgrade OpenClaw
  npm update -g openclaw
  pm2 restart openclaw-gateway

  # If nothing works — isolated polling IS functional for basic send/receive.
  # The bot will continue working in this degraded state.
  ```

  22. **PM2 shows "online" but gateway port not listening — bad exec CWD** — When `pm2 list` shows `openclaw-gateway` as `online` but `ss -tlnp | grep 18789` returns nothing, check the PM2 process's `exec cwd`. If it points to a directory that no longer exists (e.g., `/root/opencode-telegram-bot/` was deleted), the process starts but never binds the port because Node.js can't resolve relative module paths.

23. **⚠️ PM2 crash-loop with systemd user service — the #1 cause of infinite restarts** — When `pm2 list` shows `restarts: 1000+` and uptime keeps resetting every few seconds, the root cause is almost always a **systemd --user service** (`openclaw-gateway.service`) that was installed by a prior `openclaw gateway setup` or npm postinstall hook. The systemd service starts an independent gateway instance on port 18789 that persists across PM2 restarts. PM2 spawns a new process → port already in use → crash → PM2 respawns → loop.

**Diagnosis sequence (in order):**
```bash
# 1. Check if systemd --user has a competing service
systemctl --user list-units --type=service 2>/dev/null | grep openclaw
# → openclaw-gateway.service loaded active running

# 2. Check if PM2's restart count is abnormal
pm2 show openclaw-gateway | grep -E 'restarts|uptime'
# → restarts: 2000+ with uptime <10s = crash-loop

# 3. Verify the port holder is NOT PM2's child
ss -tlnp | grep 18789
# → PID doesn't match pm2 show openclaw-gateway PID
# → Use `ps -p <PID> -o ppid= | xargs ps -o args= -p` to trace parent
# → If PPID is systemd (~1017): confirmed systemd conflict
```

**Fix:**
```bash
# 0. First kill the port-holder directly
kill -9 $(ss -tlnp | grep 18789 | grep -oP 'pid=\\K\\d+')

# 1. Stop the systemd user service
systemctl --user stop openclaw-gateway.service
sleep 2

# 2. Verify port is free
ss -tlnp | grep 18789  # → should return nothing

# 3. Restart the PM2 version
pm2 restart openclaw-gateway --update-env
sleep 15

# 4. Verify stability
pm2 show openclaw-gateway | grep -E 'status|uptime|restarts'
# → restarts should stop incrementing, uptime should grow
curl -s http://localhost:18789/health
# → {"ok":true,"status":"live"}

# 5. Disable the systemd service permanently (prevention)
systemctl --user disable openclaw-gateway.service
pm2 save
```

**Do NOT** use `systemctl --user mask` — that prevents PM2's own startup script from working. `stop` + `disable` is sufficient.

**Note:** This is distinct from the "stale process survives systemd restart" (pitfall 10). Pitfall 10 is about a manually started process that lingers. This pitfall is about a registered systemd --user unit that auto-restarts its own gateway instance independently.

  **Diagnosis:**
  ```bash
  # 1. Check if port is actually bound
  ss -tlnp | grep 18789
  # → (no output) = process exists but isn't listening

  # 2. Check PM2 process details — look at exec cwd
  pm2 show openclaw-gateway | grep -E 'exec cwd|script path|script args'
  # → exec cwd: /root/opencode-telegram-bot  (MISSING)
  # → status: online  (misleading!)

  # 3. Verify the CWD directory exists
  ls -la <exec_cwd_path>
  # → "No such file or directory" = root cause found
  ```

  **Fix — recreate PM2 entry with ecosystem config:**
  ```bash
  # 1. Delete broken entry
  pm2 delete openclaw-gateway

  # 2. Create ecosystem config with correct cwd
  cat > /root/openclaw-ecosystem.config.cjs << 'EOF'
  module.exports = {
    apps: [{
      name: "openclaw-gateway",
      script: "/usr/lib/node_modules/openclaw/dist/index.js",
      args: "gateway --port 18789",
      cwd: "/root",
      env: {
        OPENCODE_API_KEY: process.env.OPENCODE_API_KEY || ""
      }
    }]
  };
  EOF

  # 3. Start via ecosystem file
  pm2 start /root/openclaw-ecosystem.config.cjs

  # 4. Verify
  sleep 10
  ss -tlnp | grep 18789
  # → LISTEN at 0.0.0.0:18789  =  fixed
  curl -s http://localhost:18789/ | head -1
  # → 200 OK

  # 5. Persist
  pm2 save
  ```

  **Why:** PM2 reports `online` because the Node process exits cleanly (code 0), but without a valid CWD the runtime can't initialize properly to reach the port-bind phase. Always set an explicit `cwd` in ecosystem configs instead of relying on PM2's inherited default from the shell at creation time.

---

## Verification

```bash
# Quick health check
curl -s http://localhost:18789/health && echo " OpenClaw is alive"

# List ready skills
openclaw skills list 2>/dev/null | grep "✓ ready"

# Background processes
ps aux | grep -i openclaw | grep -v grep

# Check agent is AI-ready (not just gateway-running)
openclaw agent --local -m "ping" --json 2>/dev/null | python3 -c "import sys,json; d=json.load(sys.stdin); print('Agent ready:', d.get('ok', False))" 2>/dev/null || echo "Agent not ready — check auth-profiles.json"
```

---

## Additional References

- **`references/gateway-diagnosis.md`** — One-liner diagnosis, config file locations, common log patterns, and agent auth profile format. Check this when troubleshooting "No API key found" or gateway connectivity issues.
- **`references/pm2-gateway-management.md`** — PM2 management commands for OpenClaw gateway, OpenCode server, and OpenCode Telegram bot. Use this for process lifecycle management instead of systemd.
- **`references/hermes-usage-dashboard.md`** — The `privseai.com/dashboard/` setup: **Agent Command Center** (interactive agent task execution UI with hierarchy visualization) + legacy Hermes usage stats. Covers the Python API server (port 8765), task dispatch architecture, and Caddy config. Refer to this when the user mentions the dashboard, wants to run agent tasks from a web UI, or asks about usage stats.
- **`references/shared-workspace-integration.md`** — How OpenClaw agents discover and use the `~/shared-projects/` cross-agent workspace. Covers AGENTS.md integration, agent workflow rules, and filesystem-based context sharing between Hermes and OpenClaw.
- **`references/opencode-api-usage.md`** — OpenCode API usage monitoring, rate limit diagnosis, and daily token volume benchmarks.
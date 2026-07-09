---
name: server-ai-agent-setup
description: "Deploy and configure AI coding agents (Hermes, OpenClaude, OpenCode, Codex, etc.) on a Linux server — non-root user isolation, provider config, ACP registration, bridge integration, and root-restriction workarounds."
tags:
  - ai
  - agent
  - claude-code
  - openclaude
  - opencode
  - hermes
  - acp
  - non-root
  - linux
  - devops
---

# Server AI Agent Setup

Set up AI coding agent CLIs (Claude Code / OpenClaude, Codex, OpenCode, Hermes, etc.) on a Linux server for headless or web-dashboard use.

## When to Use

- An AI CLI tool refuses to run under root (`--dangerously-skip-permissions` blocked, etc.)
- You need to register an ACP agent in a web dashboard (AionUi, etc.)
- You're integrating an AI CLI into a Telegram bridge or PM2 service
- The agent needs provider configuration (custom base URL, API key)

## Root Restriction Workaround

Many AI coding CLIs (Claude Code, OpenClaude, Codex) block `--dangerously-skip-permissions` when running as root.

**Exact error**: `Error: --dangerously-skip-permissions cannot be used with root/sudo privileges for security reasons`

**Note**: Even `--allow-dangerously-skip-permissions` (the safe variant) is also blocked under root in newer versions. Fix: either remove the flag entirely (use `--permission-mode=bypassPermissions` alone which works without it), or run as non-root (below).

Fix:

### 1. Create a dedicated non-root user

```bash
useradd -m -s /bin/bash <username>
```

### 2. Copy config files

```bash
cp /root/.<toolname>.json /home/<username>/
chown <username>:<username> /home/<username>/.<toolname>.json
```

### 3. Set up environment

Create `/home/<username>/.<toolname>-env`:

```bash
# Export required env vars for the AI CLI
export CLAUDE_CODE_USE_OPENAI=1
export OPENAI_API_KEY="sk-..."
export OPENAI_BASE_URL="https://..."
```

### 3.5. Env var sourcing pitfall: `.profile` vs `.bashrc`

When running commands via `su - <user> -c 'command'`, the shell sources `.profile` (login shell) which then sources `.bashrc`. **However**, `.bashrc` has a non-interactive check at the top:

```bash
case $- in
    *i*) ;;
      *) return;;
esac
```

This means env vars added at the **bottom** of `.bashrc` are **never loaded** in `su -c` (non-interactive) context.

**Fix:** Add env var sourcing to `.profile` instead, BEFORE the `.bashrc` include:

```bash
# In ~/.profile, before the bashrc section:
if [ -f "$HOME/.openclaude-env" ]; then
    . "$HOME/.openclaude-env"
fi
```

### 4. Execute via runuser

```bash
runuser -u <username> -- openclaude -p "prompt" --model <model> --bare --dangerously-skip-permissions
```

Or in Python asyncio:

```python
proc = await asyncio.create_subprocess_exec(
    "/usr/sbin/runuser", "-u", "<username>", "--",
    "/usr/bin/openclaude", "-p", prompt,
    "--bare",
    "--permission-mode=bypassPermissions",
    stdin=asyncio.subprocess.DEVNULL,
    stdout=asyncio.subprocess.PIPE,
    stderr=asyncio.subprocess.PIPE,
    cwd=f"/home/<username>",
    env={
        "CLAUDE_CODE_USE_OPENAI": "1",
        "OPENAI_API_KEY": "sk-...",
        "OPENAI_BASE_URL": "https://...",
        "HOME": f"/home/<username>",
        "USER": "<username>",
        "PATH": "/usr/local/bin:/usr/bin:/bin",
    },
)
```

### 5. File access for non-root user

If the agent needs to read files in `/root/`, create a symlink:

```bash
ln -sf /root/project /home/<username>/project
```

## ACP Agent Registration

When registering ACP agents in a web dashboard (AionUi):

> **OpenClaude limitation**: OpenClaude does NOT support ACP. It cannot be registered as an ACP agent. See `references/openclaude-acp-limitation.md`.

1. **agent_metadata table** — stores agent definitions (name, backend, command, args, icon)
2. **remote_agents table** — for remote ACP gateway connections
3. **providers table** — for LLM provider configs

Agent entry structure (SQLite):

| Column | Example |
|--------|---------|
| name | Hermes |
| backend | hermes |
| command | hermes |
| args | `["acp"]` |
| agent_type | acp |
| agent_source | builtin |
| icon | `/api/assets/logos/brand/hermes.svg` |

### Verify agent is available

```bash
# Direct API test
curl -s http://localhost:<port>/api/agents | python3 -m json.tool
```

### Test ACP agent chat

```bash
# Login
TOKEN=$(curl -s http://localhost:<port>/login -X POST \
  -H "Content-Type: application/json" \
  -d '{"username":"user","password":"pass"}' | python3 -c "import json,sys; print(json.load(sys.stdin)['token'])")

# Create conversation
CONV_ID=$(curl -s http://localhost:<port>/api/conversations -X POST \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"type":"acp","agent_id":"<agent-id>","title":"test","extra":{"agent_id":"<agent-id>"}}' | \
  python3 -c "import json,sys; print(json.load(sys.stdin).get('data',{}).get('id',''))")

# Send message
curl -s "http://localhost:<port>/api/conversations/$CONV_ID/messages" -X POST \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"role":"user","content":"Hello"}'

# Get response
curl -s "http://localhost:<port>/api/conversations/$CONV_ID/messages" \
  -H "Authorization: Bearer $TOKEN"
```

## Bridge Integration

When the AI CLI is called from a Telegram bridge or bot:

- **Environment isolation**: Run under the non-root user, not root
- **Provider flags**: Some CLIs need explicit `--provider` and `--model` flags
- **Timeout**: Set a generous timeout (300s+) for LLM response time
- **Output handling**: Capture both stdout and stderr; stderr often has the actual error when stdout is empty
- **Permission mode**: Use `--permission-mode=bypassPermissions` (or equivalent) for headless operation

## Docker-Based AI Agent Deployment (Phantom Pattern)

For AI agents that deploy as Docker services (not CLI subprocesses) — notably **Phantom** (`github.com/ghostwright/phantom`) — the architecture is fundamentally different from CLI agent setup:

### Architecture Overview

Full stack: Phantom (Docker, port 3100) + Qdrant (vector DB, port 6333) + Ollama (embeddings, port 11434) on a bridge network.

### Deployment Methods

| Method | Includes | Use Case |
|--------|----------|----------|
| **Full Compose** | Phantom + Qdrant + Ollama | Self-contained, persistent memory. Needs ~16GB RAM. |
| **Quick Compose** | Phantom standalone | No vector memory, lighter. Needs ~2GB RAM. |

### Quick Start

```bash
git clone https://github.com/ghostwright/phantom.git --depth=1 && cd phantom
cat > .env << 'ENVEOF'
PORT=3100
QDRANT_URL=http://qdrant:6333
OLLAMA_URL=http://ollama:11434
OPENROUTER_API_KEY=
ANTHROPIC_API_KEY=
ENVEOF
# Full: docker compose -f docker-compose.yaml up -d
# Quick: docker compose -f docker-compose.quick.yaml up -d
```

### Pre-Built Image (Skip Building)

As of v0.20.2, use `ghostwright/phantom:latest` instead of building from source (which runs `bun install` + TypeScript compilation and can take 20+ minutes). To use the pre-built image, **add `image:` alongside `build:`** in the compose file:

```yaml
  phantom:
    image: ghostwright/phantom:latest    # ← ADD THIS LINE
    build:
      context: .
      dockerfile: Dockerfile
    container_name: phantom
```

Without the `image:` field, Docker Compose always builds from scratch (`docker compose build`), even though the image is already pulled. The `image:` + `build:` combination lets Compose use the pre-built pull when no local source changes exist.

### Entrypoint Wait Gotcha

The entrypoint waits for Qdrant before starting Phantom. When using quick compose (no Qdrant), Phantom hangs. Solutions:
1. Use full compose (recommended)
2. Mount a custom entrypoint that skips the Qdrant health check
3. Set QDRANT_URL to a dummy value that fails fast

### Provider Config (`config/phantom.yaml`)

Phantom supports multiple provider types. The config lives in a Docker named volume (`phantom_config`), NOT on the host filesystem. See "Named Volume Config Injection" below.

```yaml
# OpenRouter (best for mixed keys)
provider:
  type: openrouter
  api_key_env: OPENROUTER_API_KEY
  model_mappings:
    opus: anthropic/claude-opus-4
    sonnet: anthropic/claude-sonnet-4-20250514
    haiku: anthropic/claude-3-5-haiku
```

```yaml
# Custom OpenAI-compatible endpoint (e.g., OpenCode, vLLM, LiteLLM)
# The Claude Agent SDK subprocess sends Anthropic Messages API format,
# which many OpenAI-compatible gateways now accept.
provider:
  type: custom
  base_url: https://opencode.ai/zen/go/v1
  api_key_env: OPENCODE_API_KEY
  model_mappings:
    opus: deepseek-v4-flash
    sonnet: deepseek-v4-flash
    haiku: deepseek-v4-flash
```

### Named Volume Config Injection (Critical)

The `phantom_config` Docker named volume stores `phantom.yaml`, not the host directory. `docker compose restart` does NOT reload `.env` changes — use `docker compose up -d` to recreate containers. To edit config inside the named volume:

```bash
# ❌ WON'T persist — docker cp writes to overlay, not the volume
docker cp /tmp/phantom.yaml phantom:/app/config/phantom.yaml

# ✅ Correct — write directly to the named volume
docker run --rm -v phantom_phantom_config:/data alpine sh -c 'cat <<EOF > /data/phantom.yaml
name: phantom-225
provider:
  type: custom
  base_url: https://opencode.ai/zen/go/v1
  api_key_env: OPENCODE_API_KEY
  model_mappings:
    opus: deepseek-v4-flash
    sonnet: deepseek-v4-flash
    haiku: deepseek-v4-flash
EOF'

# Then recreate container to pick up new config + env
docker compose -f /root/phantom/docker-compose.yaml up -d phantom

# Verify the config was picked up
docker logs phantom 2>&1 | grep "Config loaded"
```

### Key Discovery

If no key is explicitly set, check user's existing configs (`~/.hermes/config.yaml`, `~/.openclaw/openclaw.json`). Common sources: `OPENCODE_API_KEY`, `CEREBRAS_API_KEY`, `XAI_API_KEY`. Look for `openrouter: fill_first` as signal that OpenRouter is used.

### Memory & Resources

- Full stack: Phantom 8G + Qdrant 4G + Ollama 4G = ~16GB RAM needed
- Quick stack: Phantom standalone ~2GB RAM
- Without Qdrant/Ollama: degraded mode (no persistent memory)
- Qdrant: `qdrant/qdrant:latest` (port 6333)
- Ollama: `ollama/ollama:latest` (port 11434, nomic-embed-text model)

### Verification

```bash
docker compose ps
curl -s http://localhost:3100/health
docker logs phantom --tail 30
```

## Common Pitfalls

- **Tailscale blocks Docker bridge routing** — On servers with Tailscale, a policy routing rule `from all lookup 52` routes all traffic through tailscale0 by default. Docker bridge subnets not in table 52 get routed incorrectly, causing docker-proxy to time out (TCP connects, HTTP sends, no response). Fix: add each Docker bridge subnet to table 52 (`ip route add <SUBNET>/16 dev <BRIDGE> table 52`). See `server-ops` skill's Tailscale section for full diagnosis and a persistent systemd fix.
- `/usr/sbin/runuser: Argument list too long` — when command string exceeds ARG_MAX (typically 2MB). Move inline scripts to temp file and execute instead.
  - **Fix 1**: Move the long script to a temp file and execute the file instead:
    ```bash
    cat > /tmp/script.sh << 'EOF'
    ...long script...
    EOF
    runuser -u user -- bash /tmp/script.sh
    ```
  - **Fix 2**: Use a pre-installed wrapper script (see `wrapper-script-pattern` above).
  - **Fix 3**: Break the command into smaller chunks and execute sequentially.
  - **Check ARG_MAX**: `getconf ARG_MAX` — if your script's serialized length exceeds this, split it.
- **Missing env vars**: The non-root user's shell doesn't inherit root's env vars. Set them explicitly in the subprocess call.
- **`CLAUDE_CODE_USE_OPENAI=1`** is needed for OpenAI-compatible providers. Without it, OpenClaude defaults to Anthropic auth.
- **Config file format**: OpenClaude/Claude Code config format changes between versions. Check `--help` for the expected provider config structure. For OpenClaude v0.13.0, use flat config at top level (`"provider": "openai", "model": "deepseek-v4-flash"`) — the nested `models.providers` structure is ignored.
- **`--model` flag is REQUIRED**: Even with `--provider openai` set, OpenClaude v0.13.0 times out without an explicit `--model` flag. Always pass `--model <model-name>`.
- **Wrapper script approach**: Instead of always passing `--provider`, `--model`, and `--dangerously-skip-permissions` flags, create `/usr/local/bin/oc`:
  ```bash
  #!/bin/bash
  exec openclaude --provider openai --model deepseek-v4-flash \
    --dangerously-skip-permissions --permission-mode bypassPermissions "$@"
  ```
  Then users can just run `oc -p "prompt"` without any flags. This is simpler than configuring subprocess env vars for every call.
- **Icon paths**: Web dashboard agents may reference SVG icons at paths that must exist in the backend binary. Verify with `curl -o /dev/null -w "%{http_code}"`.

## OpenClaw Gateway Troubleshooting

OpenClaw gateway runs as a bare Node.js process on port 18789, serving a web dashboard + Telegram bot backend. Common failure modes and their fixes:

### Caddy reverse_proxy pointing to wrong server

**Symptom:** `openclaw.privseai.com` returns 502 or timeout. Caddy config points to `185.55.240.110:18789` (110/Paris) when the gateway runs on the local server (225/Frankfurt).

**Diagnosis:**
```bash
grep -A2 "openclaw" /etc/caddy/Caddyfile
# If IP is not 127.0.0.1, it's likely wrong
ss -tlnp | grep 18789   # confirm which host has the gateway
```

**Fix:**
```bash
sed -i 's|reverse_proxy 185.55.240.110:18789|reverse_proxy 127.0.0.1:18789|' /etc/caddy/Caddyfile
caddy reload --config /etc/caddy/Caddyfile
```

### systemd service in crash loop (1770+ restarts)

**Symptom:** `openclaw-gateway.service` systemd unit with thousands of restart attempts, service stuck inactive.

**Diagnosis:**
```bash
systemctl --user status openclaw-gateway.service
# → "restart counter is at 1770"
journalctl --user -u openclaw-gateway.service -n 30 --no-pager | grep "Failed"
# → "models.providers.opencode-go: Invalid input"
# → "gateway.mode: Invalid input (allowed: \"local\", \"remote\")"
```

**Fix — disable broken systemd, run manually:**
```bash
systemctl --user disable --now openclaw-gateway.service
rm -f ~/.config/systemd/user/openclaw-gateway.service
systemctl --user daemon-reload
```

### Config validation checklist

```json
// ~/.openclaw/openclaw.json — check these before restart:
{
  "gateway": { "mode": "local" },               // NOT "cloud"
  "channels": {
    "telegram": {
      "enabled": true,                            // every account needs this
      "accounts": {
        "default": { "enabled": true, "botToken": "..." },
        "openclaw": { "enabled": true, "botToken": "..." }
      }
    }
  },
  "bindings": [                                    // each agent needs a binding
    { "type": "route", "agentId": "main", "match": { "channel": "telegram", "accountId": "default" } },
    { "type": "route", "agentId": "openclaw", "match": { "channel": "telegram", "accountId": "openclaw" } }
  ]
}
```

**Model format:** Use `"openai/deepseek-v4-pro"` — bare model names like `"deepseek-v4-pro"` trigger "Model specified without provider" warnings and may resolve to wrong endpoints.

### Verify gateway health

```bash
# 1. Health endpoint
curl -s http://127.0.0.1:18789/health
# → {"ok":true,"status":"live"}

# 2. Telegram provider started (log)
tail -5 /tmp/openclaw/openclaw-$(date +%F).log | grep -i telegram
# → "starting provider (@BotName)"
# → "isolated polling ingress started"

# 3. Bot token valid
curl -s "https://api.telegram.org/bot<TOKEN>/getMe"
# → {"ok":true,"result":{"id":...,"is_bot":true,"username":"BotName"}}

# 4. Update offset incrementing (polling working)
cat ~/.openclaw/telegram/update-offset-openclaw.json
# → "lastUpdateId" should advance after each message

# 5. Ingress receiving messages
ls -la ~/.openclaw/telegram/ingress-spool-openclaw/ | tail -5
# → should show recent .json files, not just .failed
```

### Start gateway manually (systemd bypass)

```bash
# Correct — Node binary directly:
/usr/bin/node /usr/lib/node_modules/openclaw/dist/index.js gateway --port 18789

# WRONG — `openclaw gateway start --port 18789` does NOT accept --port
```

### Telegram bot TLS

OpenClaw gateway uses long polling (outbound HTTPS to Telegram API). No SSL cert needed. If bot can't reach Telegram: check outbound internet, DNS, and proxy env vars.

## oh-my-openagent (OpenCode Plugin) Installation

oh-my-openagent (npm: `oh-my-opencode`) is an OpenCode plugin with 11 agents, multi-model orchestration, and Team Mode. It provides the `omo` CLI.

### Prerequisites

- **Bun** runtime (required for building; the npm package bundles platform binaries)
- Node.js 18+ (v20+ recommended)

### Installation

```bash
# Step 1 — Install Bun (if not present)
curl -fsSL https://bun.sh/install | bash
source ~/.bashrc

# Step 2 — Install globally via npm
sudo npm install -g oh-my-opencode
# Provides: omo, oh-my-opencode, oh-my-openagent, lazycodex, lazycodex-ai

# Verify
omo --version   # → 4.x.x
omo --help      # → shows install, run, doctor commands
```

### Cross-Server Installation via SSH (Non-Standard Ports)

When the target server uses SSH on a non-standard port AND is behind a firewall (public IP ports filtered, internal IP accessible via Tailscale):

```bash
# 1. Check actual connectivity — ping works, SSH on standard port times out
ping -c 2 <PUBLIC_IP>                           # ✅ server is up
timeout 3 bash -c "echo >/dev/tcp/<IP>/22"      # ❌ closed

# 2. Find the real SSH port from server docs or port scan
# Common: port 2222 (VPS3 pattern)
# Access via internal Tailscale IP (100.x.x.x) if available
ssh -p 2222 ubuntu@100.87.68.4 -i ~/.ssh/key

# 3. Install Bun on remote
curl -fsSL https://bun.sh/install | bash

# 4. Install oh-my-openagent globally (sudo needed for npm -g on Ubuntu)
sudo npm install -g oh-my-opencode

# 5. Verify
omo --version   # → 4.8.1
```

### Pitfalls

- **Port scan trick**: Use `for port in 22 2222 222 22222; do timeout 3 bash -c "echo >/dev/tcp/IP/$port" 2>/dev/null && echo "OPEN $port"; done` to quickly find SSH port from a list of common alternatives.
- **Tailscale internal IP**: When public SSH is blocked, check `tailscale status` or server docs for the 100.x.x.x Tailscale IP. UFW usually has a blanket allow for `tailscale0` interface.
- **Sudo for global install**: npm `-g` requires root on Ubuntu default configurations. `sudo npm install -g oh-my-opencode`.
- **Bun is optional**: The npm-installed binary (`/usr/bin/omo`) is a standalone platform binary — Bun is only needed for building from source.

## Related

- `openclaw-gateway` — OpenClaw Gateway management
- `background-service-worker` — Creating persistent workers

## References

- `references/import-third-party-agent-skills.md` — Installing and importing third-party agent skill packs into Hermes (ECC, Mem0, etc.). Covers npm global install, ECC profile installation to `~/.claude/`, curated skill copy to `~/.hermes/skills/`, and pitfalls.

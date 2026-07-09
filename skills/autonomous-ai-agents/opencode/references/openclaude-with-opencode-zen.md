# OpenClaude + OpenCode Zen Configuration

[OpenClaude](https://github.com/gitlawb/openclaude) (`@gitlawb/openclaude`) is an open-source Claude Code CLI alternative that works with any OpenAI-compatible API provider. On this server, it's configured to use **OpenCode Zen** as its backend provider.

## Installation

```bash
npm install -g @gitlawb/openclaude
```

Installed at: `/usr/bin/openclaude` (symlink → `../lib/node_modules/@gitlawb/openclaude/bin/openclaude`)
Version: 0.13.0 (as of May 2026)

## User Account

A dedicated `openclaude` user exists on this server:

```
openclaude:x:1002:1002::/home/openclaude:/bin/bash
```

Run OpenClaude commands via `su - openclaude` to keep state isolated from root.

## Required Flags (Minimum Working Invocation)

OpenClaude v0.13.0 **requires both** `--provider` and `--model` flags when using a non-Anthropic backend. Omitting either causes a silent timeout (no error message):

```bash
su - openclaude -c 'openclaude --provider openai --model deepseek-v4-flash -p "hello"'
```

### Why both are needed

| Missing flag | Symptom |
|-------------|---------|
| `--model` only | Timeout — OpenClaude tries to resolve default model against unavailable Anthropic endpoint |
| `--provider` only | Timeout — falls back to Anthropic provider which has no valid API key |
| Neither | Timeout |

## Provider Configuration

OpenClaude stores its config at `~/.openclaude.json` (JSON format).

### Working simplified config (v0.13.0)

```json
{
  "provider": "openai",
  "model": "deepseek-v4-flash",
  "firstStartTime": "2026-05-22T13:42:28.640Z",
  "migrationVersion": 11,
  "userID": "..."
}
```

### What does NOT work (ignored by v0.13.0)

The `models.providers.opencode` provider object with custom `baseUrl` and `apiKey` is **silently ignored** — OpenClaude prints `Warning: ignoring saved provider profile` and falls through to the generic `--provider openai` handler. Instead of configuring the endpoint in JSON, use **environment variables** (see below).

## Environment Variables

OpenClaude reads these env vars from the shell environment. On this server, they're stored in `/home/openclaude/.openclaude-env`:

```bash
# .openclaude-env
export CLAUDE_CODE_USE_OPENAI=1
export OPENAI_API_KEY="sk-LYWTR..."
export OPENAI_BASE_URL="https://opencode.ai/zen/go/v1"
```

### Critical: `.openclaude-env` is NOT auto-sourced

When using `su - openclaude -c '...'`, `.bashrc` exits early due to its non-interactive guard (`case $- in *i*) ;; *) return;; esac`), so the env vars at the bottom of `.bashrc` are never set.

**Fix:** Source `.openclaude-env` from `~/.profile` (which IS sourced by login shells):

```bash
# ~/.profile
if [ -f "$HOME/.openclaude-env" ]; then
    . "$HOME/.openclaude-env"
fi
```

## Permission Bypass

For sandbox / trusted environments, bypass all permission prompts:

```bash
openclaude --dangerously-skip-permissions --permission-mode bypassPermissions -p "task"
```

Both flags are needed:
- `--dangerously-skip-permissions` — bypasses file read/write and bash execution prompts
- `--permission-mode bypassPermissions` — ensures session-level permission mode is set to fully automatic

## Convenience Wrapper (`oc`)

A wrapper script at `/usr/local/bin/oc` bundles all required flags:

```bash
#!/bin/bash
exec openclaude --provider openai --model deepseek-v4-flash \
  --dangerously-skip-permissions --permission-mode bypassPermissions "$@"
```

Usage:
```bash
su - openclaude
oc -p "implement retry logic"
```

The wrapper uses **CLI flags**, not environment variables, because `--model` cannot be set via env var alone (it's required and only accepted as a CLI flag).

## Available Models (via OpenCode Zen)

| Model | Cost | Use Case |
|-------|------|----------|
| `deepseek-v4-flash` | Free | Fast, general coding — default |
| `deepseek-v4-pro` | Free | Heavy reasoning, complex refactoring |
| `kimi-k2.6` | Free | Long-context tasks |
| `qwen3.6-plus` | Free | Alternative fast model |

## Connection to Void IDE (Desktop Pattern)

The same OpenCode Zen API credentials can be used directly in desktop AI editors:

```
Base URL:  https://opencode.ai/zen/go/v1
API Key:   sk-LYWTR... (OPENCODE_API_KEY from server .env)
Model:     deepseek-v4-flash (or any model above)
```

No server-side proxy needed — OpenCode Zen is a public API. This is simpler than SSH-tunneling the Hermes Gateway.

## Debugging

```bash
# Check version
openclaude --version

# Quick health check — needs --provider and --model to work
openclaude --provider openai --model deepseek-v4-flash -p "Say OK"

# Via wrapper
oc -p "Say OK"
```

### Common failure modes

| Symptom | Likely cause | Fix |
|---------|-------------|-----|
| Timeout after 60s+ | `--model` flag missing | Add `--model deepseek-v4-flash` |
| `Not logged in · Please run /login` | OpenClaude's Anthropic auth gate tripped | Use `--provider openai` flag or set `ANTHROPIC_API_KEY=sk-dummy` |
| `Warning: ignoring saved provider profile` | Config has `models.providers.*` structure | Switch to simplified config (just `provider` + `model` keys); use env vars for API keys |
| `OPENAI_API_KEY is required` | `.openclaude-env` not sourced | Run `source ~/.openclaude-env` or fix `.profile` to source it automatically |

## Pitfalls

- **`--model` is NOT optional.** Without it, OpenClaude silently times out. This is the #1 cause of "OpenClaude doesn't work."
- **`--permission-mode bypassPermissions` should accompany `--dangerously-skip-permissions`** for full auto-approval.
- `.bashrc` has a non-interactive guard that skips env var exports when run via `su -c` or SSH commands. Put env vars in `.profile` instead.
- OpenClaude does NOT have a server/daemon mode — it's purely a CLI tool. To use it as an API endpoint, use the Hermes Gateway instead (port 18789).
- Fall back to `opencode run` if OpenClaude is non-functional (no auth issue with OpenCode CLI itself).

# Super Agent Repository

**Location:** `/root/super-ai-agent` (GitHub: `koraussie7/-AI-agent`)

This repo contains the complete source and config for the Super AI Agent ecosystem — combining OpenClaw, Hermes Agent, and 9 other AI agents into one MCP-interconnected network.

## What's Inside

| Directory | Contents |
|-----------|----------|
| `AGENTS.md` | OpenClaw's full agent config (25KB) — the file that made OpenClaw "superman" |
| `hermes-agent/` | Hermes Agent source code + `AGENTS.md` (53KB dev guide) |
| `super-agent/` | MCP config (`.env.opencode`, `mcp-servers.json`) connecting all 11 agents |
| `mythos-router/` | Mythos Router source |
| `open_mythos/` | Open Mythos multi-agent framework |
| `openclaude/` | OpenClaude integration |
| `openviking/` | OpenViking (Rust) source |
| `obscura/` | Privacy browser automation |
| `wrenai/` | Text-to-SQL engine |
| `tavily-search/` | Web search integration |
| `memind/` | AI memory storage |
| `skills/` | 59 skill directories |
| `docs/` | OpenClaw documentation |

## Key Config Maps

The unified MCP config at `super-agent/mcp/mcp-servers.json` defines all 11 agents as interconnected MCP servers, each with its own command/env/args. The unified env at `super-agent/.env.opencode` provides shared API keys.

## How OpenClaw Became "Superman"

The AGENTS.md (25KB for OpenClaw, 53KB for Hermes) was loaded into OpenClaw's context, giving it complete self-understanding of its own architecture, commands, plugin system, test patterns, docs, and development workflows. This is equivalent to loading the `hermes-super-agent` skill.

## Active PM2 Processes (on 225)

| PM2 ID | Name | Role |
|--------|------|------|
| 1 | `dada-ai-server` | FastAPI backend |
| 2 | `openclaude-bridge` | OpenClaude bridge |
| 3 | `kbizhub-agent` | KBizHub agent |
| 4 | `aionui-web` | AionUi dashboard |
| 5 | `mythos-mcp` | Mythos MCP stdio server |
| 6 | `openclaw-gateway` | OpenClaw gateway (port 18789) |
| 7 | `opencode-server` | OpenCode ACP (port 4096) |
| 8 | `opencode-telegram-bot` | OpenCode Telegram bot |
| 10 | `dada-super-agent-bot` | Python standalone Telegram bot (`@Superagidada_bot`) |

### ⚠️ Two Telegram Bots — Not the Same

The deployment runs **two separate Telegram bots** with different tokens and architectures:

| Bot | Architecture | Token | Source | API |
|-----|-------------|-------|--------|-----|
| `@dadasuperaiagent_bot` | OpenClaw Gateway (Node.js, PM2 id 6) | `8659156861:...` | `/root/.openclaw/openclaw.json` `channels.telegram.botToken` | OpenClaw model config |
| `@Superagidada_bot` | Python standalone (PM2 id 10) | `8849049650:...` | `/root/dada-super-agent/.env` `DADA_BOT_TOKEN` | OpenCode/Cerebras via `.env` |

**`@dadasuperaiagent_bot`** is the Hermes/OpenClaw gateway bot — handles the full agent loop, tool execution, multi-modal input. Its AI provider is configured in `/root/.openclaw/openclaw.json` under `agents.defaults.model.primary`.

**`@Superagidada_bot`** (also known as `dada-super-agent-bot` in PM2) is a lightweight standalone Python bot that proxies messages to an AI API (OpenCode or Cerebras). Source at `/root/dada-super-agent/server/app/telegram_bot.py`. Its AI provider is configured via `.env` variables:
- `OPENCODE_API_URL` — API endpoint (e.g. `https://api.cerebras.ai/v1/chat/completions`)
- `OPENCODE_API_KEY` — API key
- `OPENCODE_MODEL` — Model name

---
name: ai-coding-editor
title: AI Coding Editor Setup
description: Set up and configure AI-powered code editors (Void IDE, Cursor, VS Code + Continue) with remote AI backends (Hermes Gateway, OpenRouter, Ollama). Covers SSH tunnels, API endpoint configuration, model selection, and connection troubleshooting.
triggers:
  - user asks about installing/setting up Cursor, Void, or similar AI code editors
  - user wants to connect a local editor to a remote/server-side AI agent
  - user wants to use Claude/GPT/DeepSeek from an AI code editor
  - user needs to configure API keys or endpoints in an AI editor
domain: software-development
---

# AI Coding Editor Setup

Guide for setting up AI-powered code editors with remote AI backends. Covers Void IDE (open-source Cursor alternative), Cursor, and VS Code with Continue.dev extension.

## Quick Reference: Editor ↔ Backend Connection

### Void IDE (Open-Source Cursor Alternative)
- **Site**: [voideditor.com](https://voideditor.com/download-beta)
- **GitHub**: [github.com/voideditor/void](https://github.com/voideditor/void)
- **Install (Mac)**: Download `.dmg` from voideditor.com or `brew install --cask voideditor`
- **Config**: `Cmd + ,` → AI section → set provider, API base, key, model

### Connection Methods

**Option A: OpenRouter (Direct, Simplest)**
```
Base URL:  https://openrouter.ai/api/v1
API Key:   sk-or-v1-...
Model:     anthropic/claude-sonnet-4-20250514
```
- No SSH tunnel needed
- Works immediately on any machine with internet
- All OpenRouter models available (Claude, GPT, DeepSeek, etc.)

**Option B: Hermes Gateway (via SSH Tunnel)**
```
# Mac terminal — start SSH tunnel:
ssh -L 8643:localhost:8643 root@<server-ip> -p <port> -N

# Void/VS Code config:
Base URL:  http://localhost:8643/v1
API Key:   hermes-desktop-key
Model:     hermes-agent
```
- Connects to the server's Hermes Agent directly
- Uses server-side API keys and provider chain (no separate key needed)
- Requires SSH access to the server

**Option C: Local Ollama (Private, Free)**
```
# Start Ollama on server:
ollama serve &
ollama pull qwen2.5-coder:7b

# Mac — SSH tunnel:
ssh -L 11434:localhost:11434 user@server -N

# Config:
Base URL:  http://localhost:11434/v1
Model:     qwen2.5-coder:7b
```

### VS Code + Continue.dev Setup

1. Install **Continue** extension from VS Code marketplace
2. Configure `~/.continue/config.json`:
```json
{
  "models": [
    {
      "title": "Claude via OpenRouter",
      "provider": "openai",
      "model": "anthropic/claude-sonnet-4-20250514",
      "apiKey": "sk-or-v1-...",
      "apiBase": "https://openrouter.ai/api/v1"
    },
    {
      "title": "Server Ollama",
      "provider": "ollama",
      "model": "qwen2.5-coder:7b",
      "apiBase": "http://localhost:11434"
    }
  ]
}
```

**Option D: OpenCode Zen API (Free, Direct)**

The same provider powering the server's Hermes Agent — completely free with no credit card needed.

```
Base URL:  https://opencode.ai/zen/go/v1
API Key:   sk-LYWTRexX6XOAXa8GZTdiXWgYfzcVO2GpguDl7WXUhgy4c6p4zcqs6YcPxiVTOXaV
Model:     deepseek-v4-flash
```

Available free models on OpenCode Zen:
| Model | Strength |
|-------|----------|
| `deepseek-v4-flash` | Fast general coding (default) |
| `deepseek-v4-pro` | Complex reasoning |
| `kimi-k2.6` | Long context |
| `minimax-m2.7` | High performance |
| `qwen3.6-plus` | Latest Qwen |
| `mimo-v2.5-pro` | New MoE model |

- No SSH tunnel needed — editor connects directly to opencode.ai
- Same API works from anywhere (Mac, Windows, Linux)
- Configure in Void IDE / VS Code Continue / Cursor identically
- Fallback key available: `sk-h6pR8Hq4KynmBfP7GQqYVYBnhBVWTGnZ5WhLyFf62FFCGMxC4ysp`

### Available OpenRouter Models (Recommended)

| Model | ID | Cost |
|-------|-----|------|
| Claude Sonnet 4 | `anthropic/claude-sonnet-4-20250514` | Paid |
| DeepSeek V4 Flash | `deepseek/deepseek-v4-flash` | Free |
| DeepSeek V4 Pro | `deepseek/deepseek-v4-pro` | Paid |
| Kimi K2.6 | `kimi/kimi-k2.6` | Paid |
| Gemini 2.5 Flash | `google/gemini-2.5-flash` | Free tier |

## Pitfalls

- **OpenCode API Key test**: `/v1/models` returns 200 even with expired key; `/v1/chat/completions` returns 401. Always test both endpoints.
- **SSH tunnel must stay open**: Keep the terminal window with `ssh -L ... -N` running. Use `-f` flag for background: `ssh -f -L ... -N`.
- **Localhost vs remote**: `127.0.0.1` on Mac is the Mac itself, not the server. The SSH tunnel makes the server's port appear on Mac's localhost.
- **Caddy vs Nginx**: The main server (225) uses Caddy, the 110 server uses Nginx. Check which before configuring reverse proxies.
- **Gateway model ID**: Hermes Gateway only exposes `hermes-agent` as the model ID — use that exact name.

## Verification

After configuration, test the connection by:
1. Sending a simple prompt (e.g., "hello, respond with just 'ok'")
2. Checking the editor's AI panel for connection status
3. For SSH tunnel: `curl -s http://localhost:8643/v1/models -H "Authorization: Bearer hermes-desktop-key"` should return model list

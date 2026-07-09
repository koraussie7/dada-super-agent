---
name: local-llm-server
description: Set up and manage local LLM inference servers (Ollama, LocalAI, llama.cpp) and connect desktop IDEs/editors to them via SSH tunnels.
---

# Local LLM Server

Setting up local LLM inference servers on Linux servers and connecting macOS/desktop coding tools (Void IDE, VS Code + Continue.dev, JetBrains) to them.

## When to Use

- User wants to run LLMs locally instead of (or alongside) cloud APIs
- Setting up **Ollama**, **LocalAI**, or **llama.cpp** on a headless server
- Connecting an IDE (Void, VS Code, JetBrains) to a remote LLM backend
- Configuring SSH tunnels for editor↔LLM connectivity
- User asks for "open-source Cursor" / "Cursor alternative" / "tool like Cursor"

## Prerequisites

- A Linux server with GPU (optional but recommended for larger models)
- Ollama installed: `curl -fsSL https://ollama.ai/install.sh | sh`
- SSH access from desktop to server

## Server Setup

### Ollama (Recommended for beginners)

```bash
# Start Ollama server (background)
ollama serve &

# Pull a code-specialized model
ollama pull qwen2.5-coder:7b    # Good balance of speed & quality
ollama pull deepseek-coder-v2    # Stronger but larger
ollama pull llama3.1:8b          # General purpose

# Verify
ollama list
curl http://localhost:11434/api/tags
```

Ollama exposes an **OpenAI-compatible** API at `http://localhost:11434/v1`.

### LocalAI

Alternative to Ollama. Configured via YAML config, runs on port 8081 by default.

## Desktop IDE Integration

### SSH Tunnel (Required for remote servers)

```bash
# Ollama tunnel
ssh -L 11434:localhost:11434 user@server-ip -N

# LocalAI tunnel (if also running)
ssh -L 8081:localhost:8081 user@server-ip -N
```

Keep the terminal open, or use `autossh` for persistence:
```bash
autossh -M 0 -L 11434:localhost:11434 user@server-ip -N -o "ServerAliveInterval=60"
```

### Void IDE (Open-Source Cursor Alternative)

- **Site**: https://voideditor.com
- **GitHub**: https://github.com/voideditor/void
- **Install (macOS)**: `brew install --cask voideditor`
- VS Code fork — all extensions work, familiar keybindings

**Built-in AI config:**
1. Open Void → Settings → AI / Custom Endpoint
2. URL: `http://localhost:11434/v1`
3. Model name (e.g. `qwen2.5-coder:7b`)

### Continue.dev (Recommended — works in Void, VS Code, JetBrains)

Open-source AI coding assistant plugin.

1. Install **Continue** from Extensions marketplace
2. Configure `~/.continue/config.json`:

```json
{
  "models": [
    {
      "title": "Server Ollama",
      "provider": "ollama",
      "model": "qwen2.5-coder:7b",
      "apiBase": "http://localhost:11434"
    },
    {
      "title": "OpenRouter Cloud",
      "provider": "openai",
      "model": "anthropic/claude-sonnet-4",
      "apiKey": "sk-or-v1-...",
      "apiBase": "https://openrouter.ai/api/v1"
    }
  ]
}
```

**Recommended hybrid setup:**
- Local models (Ollama) → fast autocomplete, simple tasks
- Cloud models (OpenRouter) → complex refactoring, agentic tasks

## Other Open-Source Cursor Alternatives

| Tool | Type | How It Connects |
|------|------|----------------|
| **Void IDE** | Standalone editor (VS Code fork) | Built-in AI, or Continue plugin |
| **Continue.dev** | VS Code / JetBrains plugin | Points to any OpenAI-compatible API |
| **Aider** | Terminal CLI | `aider --model ollama/qwen2.5-coder:7b` |
| **Cline** | VS Code extension | Configurable API endpoint |

## Pitfalls

- **Ollama not running**: Must run `ollama serve &` first — it doesn't auto-start.
- **SSH tunnel closed**: Tunnel must stay alive. Use `-N` flag and `ServerAliveInterval=60`. Consider `autossh` for production.
- **Port exposure**: Never bind Ollama/LocalAI to `0.0.0.0` without auth — use SSH tunnel for security.
- **Local model limits**: Local models (7B-8B) are good for autocomplete but weak for complex reasoning. Use cloud fallback for hard tasks.
- **First-query latency**: First request to Ollama is slow (model loading). Subsequent requests are fast.
- VRAM: 7B models need ~4-6GB VRAM for Q4 quant. 13B+ needs 8GB+. CPU fallback is slow.

## Reference Files

- `references/hermes-config-example.md` — Example Hermes provider configs for Ollama and LocalAI (from real server setup).
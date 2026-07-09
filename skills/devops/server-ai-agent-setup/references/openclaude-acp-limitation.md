# OpenClaude ACP Limitation

Unlike Hermes (`hermes acp`) and OpenCode (`opencode acp`), **OpenClaude does NOT support ACP** (Agent Client Protocol). There is no `openclaude acp` subcommand.

## Impact

- OpenClaude **cannot be registered as an ACP agent** in AionUi or similar web dashboards
- It can only be used via:
  - Direct CLI invocation (`-p` flag for one-shot)
  - Telegram bridge (`runuser -u openclaude -- openclaude -p "..."`)
  - A custom ACP wrapper script (experimental, see below)

## ACP Wrapper Workaround (Experimental)

A basic ACP wrapper script can forward requests to OpenClaude's CLI:

```bash
#!/bin/bash
# Reads ACP JSON-RPC from stdin, forwards prompts to openclaude CLI
# Handles initialize, tools/list, and tools/call (basic text forwarding)
```

Place at `/usr/local/bin/openclaude-acp`. The wrapper:
- Responds to `initialize` with protocol capabilities
- Responds to `tools/list` with basic `bash` and `text` tools
- For `tools/call` with `text` tool: runs `openclaude -p "$TEXT"` and returns stdout

**Limitations**: No streaming, no conversation state, no file read/edit tools. Use only for basic chat.

## Provider Config (OpenAI-Compatible)

OpenClaude needs these env vars for OpenAI-compatible providers:

```bash
export CLAUDE_CODE_USE_OPENAI=1
export OPENAI_API_KEY="sk-..."
export OPENAI_BASE_URL="https://..."
```

The `--provider openai` flag and `.openclaude.json` config alone may NOT suffice — the env vars are required.

## Root Restriction

See SKILL.md → Root Restriction Workaround section for the `--dangerously-skip-permissions` error fix.

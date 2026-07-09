---
name: openclaude
description: "Use OpenClaude CLI (@gitlawb/openclaude) — open-source Claude Code alternative. Use as Finisher agent in hierarchy."
version: 1.5.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [OpenClaude, Coding-Agent, CLI, OpenCode-Zen, Free-LLM, Agent-Hierarchy]
    related_skills: [claude-code, codex, opencode, openclaw]
---
---

# OpenClaude — Open-Source Claude Code Alternative

[OpenClaude](https://github.com/gitlawb/openclaude) (@gitlawb/openclaude, v0.13.0) is an open-source CLI alternative to Anthropic's Claude Code. It provides an interactive coding agent with file system access, shell commands, and code editing — supporting multiple LLM providers including OpenAI, Anthropic, and any OpenAI-compatible API.

## Installation

```bash
npm install -g @gitlawb/openclaude
```

**Server path:** `/usr/bin/openclaude` (symlink to `/usr/lib/node_modules/@gitlawb/openclaude/bin/openclaude`)

## Configuration

OpenClaude stores its config at `~/.openclaude` (JSON format). The config file contains provider definitions, model lists, and user settings.

### Config File Location

```
~/.openclaude          # Directory
  └── (JSON config)    # Main config with providers and models
```

The config has this structure:

```json
{
  "provider": "openai",
  "models": {
    "providers": {
      "opencode": {
        "api": "openai-completions",
        "baseUrl": "https://opencode.ai/zen/go/v1",
        "apiKey": "sk-...",
        "models": [
          { "id": "deepseek-v4-flash", "name": "DeepSeek V4 Flash" }
        ]
      }
    }
  }
}
```

### ⚠️ v0.13.0 Provider Names — Critical

The top-level `"provider"` MUST be a **built-in provider name** (`openai`, `anthropic`, `gemini`, etc.), NOT a custom name. OpenCode Zen is OpenAI-compatible, so `"provider": "openai"` is correct.

**The `--provider opencode` flag does NOT work** — it gives `Error: Unknown provider "opencode"`.

**To use OpenCode Zen, either:**
1. Set env vars + `--provider openai`:
   ```bash
   OPENAI_BASE_URL=https://opencode.ai/zen/go/v1 \
   OPENAI_API_KEY=sk-... \
   openclaude --provider openai --model deepseek-v4-flash
   ```
2. Or use the pre-installed wrapper script:
   ```bash
   /usr/local/bin/oc -p "your prompt"
   ```
   (The `oc` script sets the env vars and proper flags automatically.)

### Codex Auth Warning (Benign)

Without `~/.codex/auth.json`, OpenClaude shows:
```
Warning: ignoring saved provider profile. Codex auth is required for codexplan.
```
This is **non-blocking**. The interactive and print modes still work fine with the configured provider.

### Provider Configuration: OpenCode Zen (Free DeepSeek API)

This server's OpenClaude is configured to use **OpenCode Zen API** — a free OpenAI-compatible API for DeepSeek models and other open models. No credit card required.

```json
{
  "provider": "openai",
  "models": {
    "providers": {
      "opencode": {
        "api": "openai-completions",
        "baseUrl": "https://opencode.ai/zen/go/v1",
        "apiKey": "sk-LYWTRexX6XOAXa8GZTdiXWgYfzcVO2GpguDl7WXUhgy4c6p4zcqs6YcPxiVTOXaV",
        "models": [
          { "id": "deepseek-v4-flash", "name": "DeepSeek V4 Flash" },
          { "id": "deepseek-v4-pro", "name": "DeepSeek V4 Pro" },
          { "id": "kimi-k2.6", "name": "Kimi K2.6" },
          { "id": "qwen3.6-plus", "name": "Qwen 3.6 Plus" }
        ]
      }
    }
  }
}
```

The config file at `/root/.openclaude.json` uses this exact format with `"provider": "openai"`.

**Available models on OpenCode Zen (May 2026):**
| Model | Cost | Use Case |
|-------|------|----------|
| `deepseek-v4-flash` | Free ⚡ | Fast, general coding (default) |
| `deepseek-v4-pro` | Free 💪 | Complex reasoning tasks |
| `kimi-k2.6` | Free 🧠 | Long context, deep analysis |
| `kimi-k2.5` | Free | Previous gen Kimi |
| `minimax-m2.7` | Free 🎯 | High performance |
| `minimax-m2.5` | Free | Previous gen MiniMax |
| `qwen3.6-plus` | Free 🐉 | Alibaba's latest |
| `qwen3.5-plus` | Free | Previous gen Qwen |
| `glm-5.1` | Free | Zhipu GLM latest |
| `glm-5` | Free | Zhipu GLM |
| `mimo-v2.5-pro` | Free 🔥 | New MoE model |
| `mimo-v2.5` | Free | Standard MIMO |
| `mimo-v2-pro` | Free | Previous pro |
| `mimo-v2-omni` | Free | Multimodal |
| `hy3-preview` | Free | Preview model |

**API endpoint:** `https://opencode.ai/zen/go/v1`

### Codex Auth (for codexplan sub-command)

## CLI Usage

### Interactive Session (Default)
```bash
openclaude
```
Starts an interactive REPL with file access, shell commands, and code editing.

### One-Shot (Print Mode)
```bash
openclaude -p "Refactor auth.py to use JWT"
openclaude --print "Fix the bug in database.py"
```

### Using the Wrapper Script (OpenCode Zen)
A convenience wrapper is pre-installed at `/usr/local/bin/oc`:
```bash
oc -p "Refactor auth.py to use JWT"
```
This exports `CLAUDE_CODE_USE_OPENAI=0`, `OPENAI_API_KEY`, `OPENAI_BASE_URL`, then runs `openclaude --provider openai --model deepseek-v4-flash --bare --permission-mode acceptEdits`. The `--bare --permission-mode acceptEdits` flags are required when running as root.

### Pipe Input
```bash
cat src/auth.py | openclaude -p "Review this code"
git diff HEAD~1 | openclaude -p "Summarize these changes"
```

## CLI Options

| Flag | Effect |
|------|--------|
| `-p, --print` | Non-interactive one-shot mode |
| `-c, --continue` | Continue most recent conversation |
| `--provider <name>` | AI provider override |
| `--model <model>` | Model override |
| `--add-dir <dirs>` | Additional directories to allow tool access to |
| `--bare` | Minimal mode (skip hooks, LSP, plugins) |
| `-d, --debug` | Enable debug logging |
| `--allowedTools <tools>` | Whitelist specific tools |
| `--dangerously-skip-permissions` | Auto-approve all tool use (see `references/telegram-bridge-auto-approve.md`) |
| `--system-prompt <text>` | Replace system prompt |
| `--append-system-prompt <text>` | Add to default system prompt |
| `--output-format <fmt>` | `text` or `json` |

## Non-Interactive Permission Modes (absorbed from openclaude-permission-automation)

When running OpenClaude in `-p` (print/non-interactive) mode — e.g. via a Telegram bot bridge — permission prompts for tool calls cannot be answered interactively. This section summarizes the working configuration.

**Key insight: stdin-based auto-approval FAILS in `-p` mode.** OpenClaude treats pipe EOF as "deny" for pending permissions, and feeding "y\\n" through stdin does not work (bytes get consumed as prompt input).

### Permission Mode Comparison

| Mode | Effect | Root-safe? | Non-interactive? |
|------|--------|-----------|-----------------|
| `--dangerously-skip-permissions` | Bypasses ALL permission checks | ❌ Blocked on root | ✅ |
| `--permission-mode bypassPermissions` | Same as above (alias) | ❌ Blocked on root | ✅ |
| `--permission-mode dontAsk` | Auto-denies everything | ✅ Yes | ✅ |
| `--permission-mode acceptEdits` | Auto-approves file edits + common fs commands | ✅ Yes | ⚠️ Bash still prompts |
| `--permission-mode auto` | AI classifier decides | ✅ Yes | ✅ Best (but slow) |

### Working Solution: `--bare` + `acceptEdits`

```bash
openclaude -p "user prompt" --model deepseek-v4-flash --provider openai \
  --bare --permission-mode acceptEdits
```

**Why `--bare` + `acceptEdits` works:**
- `--bare` sets minimal mode — skips hooks, LSP, plugin sync, permission overhead
- `--permission-mode acceptEdits` covers Edit tool, Write tool, AND common filesystem Bash (mkdir, touch, rm, mv, cp, sed)
- `--bare` is required alongside `acceptEdits` for full Bash/Write tool auto-approval

### Non-root User Workaround

For full `--dangerously-skip-permissions` (root-restricted), create a non-root user:

```bash
useradd -m -s /bin/bash openclaude
runuser -u openclaude -- openclaude -p "prompt" --model deepseek-v4-flash --bare --dangerously-skip-permissions
```

See `openclaude-permission-automation` (absorbed) for:
- Full Python asyncio pattern with subprocess and timeout handling
- Non-root user environment setup pitfalls (`.profile` vs `.bashrc` early-return trap)
- `--permission-mode auto` timeout characteristics
- Telegram bridge integration pattern

## Connecting Desktop Editors to OpenCode Zen

Since OpenClaude uses OpenCode Zen API as its provider, the **same credentials work directly** in desktop editors like Cline (VS Code), Continue.dev, Void IDE, or any OpenAI-compatible tool.

### Cline (VS Code Extension)

Install Cline from VS Code extensions, then in settings (Ctrl+Shift+P → "Cline: Open Settings"):

```
API Provider:     OpenAI Compatible
Base URL:         https://opencode.ai/zen/go/v1
API Key:          sk-LYWTRexX6XOAXa8GZTdiXWgYfzcVO2GpguDl7WXUhgy4c6p4zcqs6YcPxiVTOXaV
Model ID:         deepseek-v4-flash
```

### Void IDE Setup

```
Provider:     OpenAI Compatible
Base URL:     https://opencode.ai/zen/go/v1
API Key:      sk-LYWTRexX6XOAXa8GZTdiXWgYfzcVO2GpguDl7WXUhgy4c6p4zcqs6YcPxiVTOXaV
Model:        deepseek-v4-flash
```

The key advantage: no need to tunnel through the server. The Mac desktop editor connects directly to OpenCode Zen API.

### Alternative: Connect via Server Hermes Gateway

For users who want to mirror the exact server environment:

```bash
# Mac terminal
ssh -L 8643:localhost:8643 root@185.55.243.225 -p 2222 -N
```

Then in Void IDE:
```
Base URL:  http://localhost:8643/v1
API Key:   hermes-desktop-key
Model:     hermes-agent
```

## Pitfalls

1. **OpenClaude vs OpenClaw — different tools.** OpenClaude (@gitlawb/openclaude) is an open-source Claude Code CLI clone. OpenClaw (openclaw.ai) is a multi-channel AI gateway with browser automation. Don't confuse them.

2. **`CLAUDE_CODE_USE_OPENAI` env var — 0 vs 1 matters.** When using OpenCode Zen API (or any OpenAI-compatible proxy that is NOT the official OpenAI API), you MUST set `CLAUDE_CODE_USE_OPENAI=0`. Setting it to `1` tells OpenClaude to use the official OpenAI SDK, which requires a real OpenAI API key and will fail with `"OPENAI_API_KEY is required when CLAUDE_CODE_USE_OPENAI=1"` even if you set a non-OpenAI key. When using actual OpenAI API (api.openai.com), set it to `1`.

3. **ARG_MAX overflow with long prompts.** When passing a long prompt directly as a `-p` argument (e.g. accumulated conversation history), the prompt bytes become part of the CLI argument list. Linux `ARG_MAX` is typically 2MB — if the prompt exceeds this, you get `[Errno 7] Argument list too long`. 

    **Workaround — write prompt directly to proc.stdin (RECOMMENDED):**
    ```python
    proc = await asyncio.create_subprocess_exec(
        OPENCLAUDE_BIN, "-p", "Answer",
        "--provider", "openai",
        "--bare",
        "--permission-mode", "acceptEdits",
        stdin=asyncio.subprocess.PIPE,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    # Write prompt directly to openclaude's stdin (NOT via bash pipe!)
    proc.stdin.write(long_prompt.encode())
    await proc.stdin.drain()
    ```
    The `-p Answer` stays short (~6 bytes). The actual content goes through stdin pipe. **Do NOT use `cat file | openclaude` bash pipe** — that connects `proc.stdin` to `cat`, not to `openclaude`, making it impossible to send permission responses ("y\\n"/"n\\n") back to the CLI when it prompts for approval.

    **❌ WRONG (breaks permission responses):**
    ```python
    proc = await asyncio.create_subprocess_exec(
        "/bin/bash", "-c",
        f"cat {tmp} | openclaude ...",  # ← proc.stdin goes to cat, not openclaude!
        stdin=asyncio.subprocess.PIPE,
    )
    ```
    **✅ CORRECT (keeps stdin connected):**
    ```python
    proc = await asyncio.create_subprocess_exec(
        OPENCLAUDE_BIN, ...,  # ← proc.stdin connects directly to openclaude
        stdin=asyncio.subprocess.PIPE,
    )
    proc.stdin.write(prompt.encode())
    ```

4. **`--dangerously-skip-permissions` blocked on root.** OpenClaude refuses to run `--dangerously-skip-permissions` or `--permission-mode bypassPermissions` when running as root (`Error: cannot be used with root/sudo privileges`). Permission mode alternatives and their behaviors on root:

    | Mode | Root Compatible? | Behavior |
    |------|:-:|----------|
    | `--permission-mode acceptEdits` | ✅ Yes | Auto-approves file edits + fs commands (mkdir, touch, rm, mv, cp, sed). Still prompts for Bash (git, npm, etc.). |
    | `--permission-mode auto` | ✅ Yes | AI classifier decides; safe ops auto-approved, dangerous ones blocked. May still prompt in some cases. |
    | `--permission-mode dontAsk` | ✅ Yes | ❌ Auto-REJECTS everything — NOT useful. |
    | `--dangerously-skip-permissions` | ❌ **No** | Blocked by root check |
    | `--permission-mode bypassPermissions` | ❌ **No** | Same root check as `--dangerously-skip-permissions` |

    **Working workaround for auto-approval as root:**

    **`--bare` + `acceptEdits` + `DEVNULL` (recommended — works in `-p` mode):**
    ```python
    proc = await asyncio.create_subprocess_exec(
        OPENCLAUDE_BIN, "-p", prompt,
        "--bare",                         # minimal mode (skips permission overhead)
        "--permission-mode", "acceptEdits",
        stdin=asyncio.subprocess.DEVNULL,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    stdout, stderr = await asyncio.wait_for(
        proc.communicate(), timeout=300
    )
    ```
    `--bare` puts OpenClaude in minimal mode, skipping hooks, LSP, and permission overhead. Combined with `acceptEdits`, file edits and common filesystem commands are auto-approved.
    
    ⚠️ **Limitation:** `acceptEdits` only covers Edit tool + filesystem Bash (mkdir, touch, rm, mv, cp, sed). General Bash (git, npm, pip) may still prompt. Increase timeout to 300s for complex prompts.

    ## Telegram Bridge v3 — Interactive Approval Architecture

The bridge (`/root/openclaude-bridge/bridge.py`) now uses a **two-tier permission strategy**. See `references/telegram-bridge-auto-approve.md` for the full implementation.

### Strategy Overview

| Layer | What It Covers | How |
|-------|---------------|-----|
| `acceptEdits` (auto) | Edit tool, filesystem Bash (mkdir, rm, mv, cp, sed) | Silent — no user interaction |
| Interactive (Telegram) | General Bash (curl, git, npm, pip), Write tool | Inline keyboard [Approve ✅] / [Deny ❌] |

### Permission Prompt Detection Regex

The bridge detects OpenClaude permission prompts with these comprehensive patterns (covers actual Claude Code prompt formats):

```python
PERMISSION_RE = re.compile(
    r"(?:"
    r"needs permission for|"
    r"Allow\?|"
    r"permissions? (?:to|required)|"
    r"Tool:\s*\S+\s*needs|"
    r"request(?:ed)? permissions?|"
    r"needs your approval|"
    r"requires permission|"
    r"do you want to (?:run|allow|execute)|"
    r"Run this command|"
    r"is this OK|"
    r"Continue\?|"
    r"Proceed\?|"
    r"confirm|"
    r"\[y\/N\]|"
    r"\(y\/N\)"
    r")",
    re.IGNORECASE,
)
PROMPT_SUFFIX = re.compile(r"(y/n|y/N|\(y/N\)|\[y/N\]|Allow\?|Continue\?|Proceed\?)\s*:*\s*$", re.IGNORECASE)

def is_permission_prompt(line: str) -> bool:
    return bool(PERMISSION_RE.search(line)) or bool(PROMPT_SUFFIX.search(line))
```

Both **stdout and stderr** must be monitored for permission prompts — Claude Code may output them to either stream.

### Callback Architecture (v3 — Event-based)

```
Reader task (line-by-line stdout + stderr)       Callback handler (poll loop)
   ├ reads line (stdout or stderr)                  ┌ callback_query arrives
   ├ matches PERMISSION_RE                           ├ parses perm_{action}_{request_id}
   ├ sends Telegram inline keyboard                  ├ looks up _permission_events[request_id]
   ✅ ALLOW: sets asyncio.Event                      ├ sets event_data["result"]["result"] = True/False
   ❌ DENY: sets asyncio.Event                       ├ sets event_data["event"].set()
   ♾️ ALWAYS ALLOW: sets Event + session_mode=auto   ├ answerCallbackQuery + editMessageText
   ⏭ SKIP ALL: sets Event + session_mode=skip       └ returns
   └ awaits: await event.wait()
```

### Key Implementation Notes (v3)

- **⚠️ CRITICAL — stdin must connect DIRECTLY to openclaude process**, NOT via `cat file | openclaude` bash pipe. The bash pipe pattern connects `proc.stdin` to `cat`, not `openclaude`, so permission responses ("y\\n"/"n\\n") never reach the CLI. Write the prompt directly to `proc.stdin`:
  ```python
  proc = await asyncio.create_subprocess_exec(
      OPENCLAUDE_BIN, "--provider", "openai", ...,
      stdin=asyncio.subprocess.PIPE,
  )
  proc.stdin.write(prompt.encode())
  await proc.stdin.drain()
  # Later, when permission is requested:
  proc.stdin.write(b"y\\n")
  await proc.stdin.drain()
  ```
- **stdout AND stderr** must be read concurrently via `asyncio.TaskGroup` (2 reader tasks). Permission prompts can appear on either stream.
- **`asyncio.Event`** replaces the old polling loop — no more busy-wait `while uuid in pending: sleep(0.5)`.
- **Session modes** (`auto` / `skip`) persist across messages via `_session_mode[chat_id]` dict.
- **120s timeout** per prompt via `asyncio.wait_for(event.wait(), timeout=120)`.
- **Callback data format**: `perm_{action}_{12-hex-chars}` where action is one of `a` (approve), `d` (deny), `s` (skip all), `al` (always allow).
- **Cleanup**: `_permission_events.pop(request_id, None)` in `finally`.
- **Reply keyboard buttons**: 2 rows — [✅ Approve, ❌ Deny] and [⏭ Skip All, ♾️ Always Allow].

### Permission Prompt Patterns Reference

OpenClaude emits prompts in these formats (captured via stderr inspection):
```
OpenClaude requested permissions to run: curl -s https://...
Allow? (y/N): 
OpenClaude requested permissions to run: git push origin main
Tool: Bash needs permissions to run: apt update
```

Each triggers the same [Approve]/[Deny] flow. The `extract_command()` function uses a secondary regex to isolate the command string from the prompt line for display in Telegram.

5. **`--provider openai` is required at CLI even when config says `"provider": "openai"`.** When running in `-p` mode from a non-interactive context (PM2, cron, subprocess), OpenClaude may ignore the config's `"provider"` field and error with `"Not logged in"`. Always pass `--provider openai` explicitly alongside the `OPENAI_API_KEY` and `OPENAI_BASE_URL` env vars when using OpenCode Zen API.

6. **Codex auth warning is non-blocking.** The message `"Codex auth is required for codexplan"` appears on every invocation if `~/.codex/auth.json` is missing or empty. The main interactive/print modes still work fine with the configured provider.

7. **No server/daemon mode.** OpenClaude is CLI-only. It cannot run as an API server for other tools to connect to. For that, use the server's Hermes Gateway (port 8643) or `opencode serve`.

8. **v0.13.0 dropped `--provider opencode`.** The custom provider name "opencode" is NOT a valid `--provider` flag value. It only works when stored in the config file under `models.providers`. To use OpenCode Zen at runtime, pass `--provider openai` with env vars `OPENAI_BASE_URL` and `OPENAI_API_KEY`, or use the `/usr/local/bin/oc` wrapper script.

9. **Model cost check.** All OpenCode Zen models are free as of May 2026, but this may change. Always verify before committing to extended use.

10. **Provider config is at `~/.openclaude`** — not in a subdirectory. It's a single JSON config file, not nested like OpenClaw's multi-file system.

11. **User says "Claude" — check the server first.** When the user talks about connecting an editor to Claude, they may mean the server's OpenClaude (configured with OpenCode Zen), not OpenRouter or Anthropic's API. Before suggesting external services, check if the tool is already installed on the server (`which openclaude` / check `~/.openclaude` config). The server has OpenCode Zen API keys pre-configured as the free backend.

12. **Same model ≠ same results across agents.** Users may report that the same model (deepseek-v4-flash) produces noticeably different coding quality depending on the agent framework (Hermes vs OpenClaude vs Cline vs OpenClaw). This is expected — system prompt, tool definitions, agent loop design, and context management all significantly affect output quality even with identical inference API calls. When the user says "openclaude가 더 코딩 잘해" (openclaude codes better), respect that experience and don't dismiss it as "same model."

13. **Cline/VS Code connection compatibility matrix.** Cline expects an OpenAI-compatible REST API endpoint (`/v1/chat/completions`). Not all server-side AI services provide this:

   | Server Service | API Type | Cline-Compatible? | Setup |
   |---|---|---|---|
   | **OpenCode Zen API (direct)** | OpenAI REST | ✅ Directly | No server needed, just API key + base URL in Cline settings |
   | **Hermes Gateway (port 8643)** | OpenAI REST | ✅ Via SSH tunnel | `ssh -L 8643:localhost:8643 root@server -N` then Cline → `http://localhost:8643/v1` |
   | **opencode serve** | OpenAI REST + ACP | ✅ Via SSH tunnel | `ssh -L 8080:localhost:8080 root@server -N` then Cline → `http://localhost:8080/v1` |
   | **OpenClaw Gateway (port 18789)** | **WebSocket only** ❌ | ❌ Not directly | OpenClaw Gateway uses WebSocket protocol. Cline cannot connect to it. |
   | **OpenClaude CLI** | **No server mode** ❌ | ❌ Not directly | CLI-only tool. Use from VS Code terminal via SSH instead. |

   **Takeaway:** If the user wants Cline to talk to a server-side AI tool, it MUST expose an OpenAI-compatible REST API. Hermes Gateway and direct OpenCode Zen are the two reliable options. OpenClaw Gateway is WebSocket-only and cannot serve Cline.

### Agent Hierarchy Role: Finisher (🎨)

In the server's three-tier agent hierarchy, OpenClaude serves as the **Finisher**:

| Tier | Role | Command | When to Use |
|------|------|---------|-------------|
| 🧠 **Hermes** (me) | Commander | Full toolset | Coordinate, delegate, report |
| 🥊 **OpenClaw** | Action Leader | `claw "task"` | Heavy lifting, refactoring, investigation |
| 🎨 **OpenClaude** | Finisher | `oc -p "task"` | Polishing, cleanup, small edits, code review |

**When the user says "OpenClaude 마무리해" or "마무리" or "에이전트 2":**
- Use `/usr/local/bin/oc -p "..."` (wrapper script with env vars pre-configured)
- OpenClaude handles finishing/polishing after OpenClaw does the main work
- If user says "대장이 시켜" (commander's orders), they're addressing Hermes to delegate

**When the user says "행동대장" or "에이전트 1" or "claw":**
- They're referring to **OpenClaw**, not OpenClaude
- Use `claw "..."` for action tasks, `oc -p "..."` for finishing tasks

---
name: hermes-super-agent
description: "슈퍼 에이전트 모드 — Hermes Agent 전체 아키텍처 & 11개 MCP 에이전트 네트워크"
---

# Hermes Super Agent

This skill provides deep understanding of Hermes Agent internals plus the Super AI Agent MCP network (11 agents integrated). Load this when you need full self-awareness or want to leverage the multi-agent network.

## Hermes Agent Architecture

### Core Files & Internal Structure

| File | Purpose |
|------|---------|
| `run_agent.py` | `AIAgent` class — core conversation loop (~12k LOC), ~60 params in `__init__`, synchronous loop |
| `model_tools.py` | Tool orchestration — `discover_builtin_tools()`, `handle_function_call()` |
| `toolsets.py` | Toolset definitions — `_HERMES_CORE_TOOLS` list |
| `cli.py` | HermesCLI class — interactive CLI (~11k LOC), Rich + prompt_toolkit, KawaiiSpinner |
| `hermes_state.py` | SessionDB — SQLite session store with FTS5 search |
| `hermes_constants.py` | Profile-aware paths — `get_hermes_home()`, `display_hermes_home()` |
| `hermes_logging.py` | Logging setup — agent.log / errors.log / gateway.log |
| `agent/` | Provider adapters, memory, caching, compression |
| `hermes_cli/` | CLI subcommands, setup wizard, plugins loader, skin engine |
| `tools/` | Tool implementations — auto-discovered via `tools/registry.py` |
| `gateway/` | Messaging gateway — platforms/ (telegram, discord, etc.) |
| `plugins/` | Plugin system — memory, model-providers, kanban, etc. |
| `skills/` | Built-in skills, category-organized |
| `cron/` | Scheduler — jobs.py, scheduler.py |

### File Dependency Chain
```
tools/registry.py (no deps) ← tools/*.py ← model_tools.py ← run_agent.py, cli.py
```

### AIAgent Loop (run_agent.py)
```python
while (api_call_count < self.max_iterations and self.iteration_budget.remaining > 0) \
        or self._budget_grace_call:
    if self._interrupt_requested: break
    response = client.chat.completions.create(model=model, messages=messages, tools=tool_schemas)
    if response.tool_calls:
        for tool_call in response.tool_calls:
            result = handle_function_call(tool_call.name, tool_call.args, task_id)
            messages.append(tool_result_message(result))
        api_call_count += 1
    else:
        return response.content
```

### Slash Command Registry
All commands in `COMMAND_REGISTRY` (hermes_cli/commands.py). Categories: Session, Configuration, Tools & Skills, Info, Exit.

### Tool Creation
**Plugin route** (preferred): `~/.hermes/plugins/<name>/` → `ctx.register_tool(...)`
**Built-in route**: `tools/your_tool.py` with `registry.register(...)` + add to `toolsets.py`

### Plugin System
PluginManager discovers from `~/.hermes/plugins/`, `./.hermes/plugins/`, pip entry points.
Hooks: `pre_tool_call`, `post_tool_call`, `pre_llm_call`, `post_llm_call`, `on_session_start`, `on_session_end`

### Config
- `~/.hermes/config.yaml` — all settings
- `~/.hermes/.env` — API keys only (secrets)
- `~/.hermes/logs/` — agent.log, errors.log, gateway.log
- Skills injected as **user message** (not system prompt) to preserve prompt caching

### Super AI Agent MCP Network (11-Agent)
The super-ai-agent repo at `/root/super-ai-agent` (koraussie7/-AI-agent) defines 11 agents via `super-agent/mcp/mcp-servers.json`.

#### Source Code Availability

| # | Agent | Description | Source Status | Language | Build Required |
|---|-------|-------------|---------------|----------|---------------|
| 1 | **OpenClaw** | Core AI Gateway (Node) | ❌ Source not in repo (`coordinator/` empty) | Node.js | N/A |
| 2 | **Hermes Agent** | Multi-platform AI commander | ✅ Already running as this Hermes session | Python | Already active |
| 3 | **OpenClaude** | Coding finisher (oc CLI) | ✅ `/usr/local/bin/oc` installed | CLI | Already installed |
| 4 | **Mythos Router / MCP** | Smart task routing | ✅ MCP wrapper at `/opt/mythos-mcp/mcp-wrapper.js` | Node.js | Already configured |
| 5 | **Tavily Search** | Web search | ❌ Source not in repo | Unknown | N/A |
| 6 | **OpenViking** | Multimodal AI (Rust) | ❌ `openviking/` directory empty | Rust | N/A |
| 7 | **WrenAI** | Text-to-SQL | ❌ Source not in repo | Python | N/A |
| 8 | **Memind** | AI Memory storage (Java) | ✅ Full Maven project at `memind/` | Java (21) | ✅ Must build |
| 9 | **Roo Memory Bank** | Knowledge base | ❌ Source not in repo | Unknown | N/A |
| 10 | **Obscura** | Privacy browser automation | ❌ `obscura/` directory empty | Rust | N/A |
| 11 | **Open Mythos** | Multi-agent orchestration | ✅ `open_mythos/mcp_server` module | Python | Already configured |

#### Memind Build Procedure

Memind is the only agent that requires active building. It's a Java Maven project:

1. **Install dependencies:**
   ```bash
   sudo apt install -y maven temurin-21-jdk  # Java 21 JDK required; Java 17 won't compile
   ```
2. **Build the project (from `/root/super-ai-agent/memind`):**
   ```bash
   export JAVA_HOME=/usr/lib/jvm/temurin-21-jdk-amd64
   mvn package -DskipTests
   ```
3. **Find the server JAR:** `memind-server/target/memind-server-0.2.0-SNAPSHOT.jar`
4. **Register as MCP server in Hermes config:**
   ```bash
   hermes config set mcp_servers.memind.command 'java'
   hermes config set mcp_servers.memind.args '["-jar", "/root/super-ai-agent/memind/memind-server/target/memind-server-0.2.0-SNAPSHOT.jar"]'
   hermes config set mcp_servers.memind.timeout 120
   ```
5. **Restart Hermes** (MCP servers only activate at startup — see pitfall below)

#### Working MCP Server Configuration (225 Server)
All 6 working MCP servers configured in `~/.hermes/config.yaml`:

```yaml
mcp_servers:
  obsidian-fs:
    command: npx
    args: ["-y", "@modelcontextprotocol/server-filesystem", "/root/obsidian-vault"]
    timeout: 60
  mythos:
    command: node
    args: ["/opt/mythos-mcp/mcp-wrapper.js"]
    timeout: 120
  opencode-acp:
    command: node
    args: ["/opt/mythos-mcp/opencode-acp-mcp.js"]
    timeout: 120
  openclaude:
    command: /usr/local/bin/oc
    args: ["-p", "Ready. Send code task."]
    timeout: 120
  open-mythos:
    command: python3
    args: ["-m", "open_mythos.mcp_server"]
    timeout: 120
  memind:
    command: java
    args: ["-jar", "/root/super-ai-agent/memind/memind-server/target/memind-server-0.2.0-SNAPSHOT.jar"]
    timeout: 120
```

#### Unified OpenCode API Config
All agents share the same OpenCode API endpoint. Already configured as `opencode-go` provider in Hermes.
```env
OPENCODE_API_KEY="sk-..."
OPENCODE_BASE_URL="https://opencode.ai/zen/go/v1"
OPENCODE_MODEL="deepseek-v4-flash"
CLAUDE_CODE_USE_OPENAI=0
```

MCP wrapper pattern: create a `name-mcp.js` file implementing stdio JSON-RPC (initialize → tools/list → tools/call loop), then register in config.yaml. The wrapper bridges to existing HTTP services (OpenCode ACP at port 4096, etc.). See `references/mcp-wrapper-pattern.md`.

### Unified OpenCode API Config
All agents share the same OpenCode API endpoint. Already configured as `opencode-go` provider in Hermes.
```env
OPENCODE_API_KEY="sk-..."
OPENCODE_BASE_URL="https://opencode.ai/zen/go/v1"
OPENCODE_MODEL="deepseek-v4-flash"
CLAUDE_CODE_USE_OPENAI=0
```

### How to Use This Skill
Load with `/skill hermes-super-agent`. The AGENTS.md content gives deep understanding of Hermes internals. For MCP tools to be available, the agent needs to restart (MCP discovery happens at startup). The tools appear as `mcp_mythos_mythos_run` and `mcp_opencode_acp_acp_run`.

### Key Pitfalls
- Plugin discovery only runs when `model_tools.py` is imported
- Auto-discovered tools only exposed if in a `toolsets.py` toolset
- Three config loaders: CLI vs subcommand vs gateway
- Plugins MUST NOT modify core files
- All deps need upper bounds
- MCP servers connect at agent startup — restart required after adding/modifying servers. `hermes config set mcp_servers.*` adds entries to config.yaml, but they won't appear as tools until Hermes restarts mid-session changes require a restart to take effect.
- MCP tool names are prefixed: `mcp_{server_name}_{tool_name}` (hyphens/dots → underscores)
- **Two Telegram bots, not one** — The 225 server runs both an OpenClaw Gateway bot (`@dadasuperaiagent_bot`) and a Python standalone bot (`@Superagidada_bot`) with different tokens and architectures. See `references/super-agent-repo.md` for the full comparison. Don't confuse them — they have different API providers and different restart procedures.
- `hermes config set` **cannot modify all config sections** — Adding MCP servers works, but auxiliary provider settings (vision, etc.) must be keyed correctly. Use `hermes config set <key> '<value>'` with single quotes around values that contain special characters. Empty values use `''`.
- **Gemini API conflicts**: If auxiliary.vision or fallback_model reference `gemini-*-flash` models and the Gemini quota is exceeded, the agent will fail with HTTP 429. Disable with: `hermes config set auxiliary.vision.model ''` and `hermes config set fallback_model.model 'deepseek-v4-flash'` (or another active model/provider).
- **Actual PM2 IDs may differ** from those documented in super-agent-repo.md. Always verify with `pm2 list` before assuming a process is running or its ID. The current PM2 state on the 225 server may have different process IDs than documented.
- **Not all 11 agents have deployable source code** — Only Memind (Java), OpenClaude (oc CLI), Mythos Router, Open Mythos, and OpenCode ACP are buildable from the repo. OpenViking (Rust) and Obscura (Rust) directories are empty; Tavily, WrenAI, and Roo Memory are not in the repository at all.

## Support Files

- `references/mcp-activation-checklist.md` — Current MCP server configuration status, activation procedure, and key commands for the 225 server's 11-agent network. Snapshot of working state from the 2026-07-06 activation session.
- `references/super-agent-repo.md` — Structure and contents of the `/root/super-ai-agent` repo. Use to understand what agents are available.
- `references/mcp-wrapper-pattern.md` — The stdio MCP bridge pattern: architecture, implementation steps, pitfalls. Use when connecting an existing HTTP service as an MCP server.
- `references/dailymotion-upload.md` — Durable Dailymotion upload rate-limit findings, account credentials, OAuth app mapping, diagnostics. Reference for ontvkorea.com upload pipeline operations.
- `templates/mcp-wrapper.js` — Copy-and-modify template for wrapping any HTTP service as an MCP stdio server. Change `TARGET_PORT`, `SERVER_NAME`, and `TOOLS` array, then register in `mcp_servers` config.

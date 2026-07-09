# Super AI Agent MCP Network — Activation Checklist

## Current State (225 Server, 2026-07-06)

### Configured MCP Servers (6 of 11)

All 6 are registered in `~/.hermes/config.yaml` under `mcp_servers:`:

| Server | Command | Status | Notes |
|--------|---------|--------|-------|
| obsidian-fs | `npx @modelcontextprotocol/server-filesystem` | ✅ Configured | File access to `/root/obsidian-vault` |
| mythos | `node /opt/mythos-mcp/mcp-wrapper.js` | ✅ Configured | Mythos Router |
| opencode-acp | `node /opt/mythos-mcp/opencode-acp-mcp.js` | ✅ Configured | OpenCode ACP bridge |
| openclaude | `/usr/local/bin/oc -p "Ready. Send code task."` | ✅ Configured | OpenClaude CLI |
| open-mythos | `python3 -m open_mythos.mcp_server` | ✅ Configured | Open Mythos |
| memind | `java -jar .../memind-server-0.2.0-SNAPSHOT.jar` | ✅ Configured | Memind (Java), built from source |

**Important:** MCP servers only activate at Hermes startup. Tools won't appear until Hermes is restarted.

### Missing Source Code / Not Deployable

| Agent | Issue |
|-------|-------|
| OpenClaw Gateway | `coordinator/` directory is empty — no source |
| Tavily Search | Not in repository at all |
| WrenAI | Not in repository at all |
| Roo Memory Bank | Not in repository at all |
| OpenViking | `openviking/` directory is empty |
| Obscura | `obscura/` directory is empty |

### Build-Completed Agents

**Memind** (`/root/super-ai-agent/memind`)
- Java 21 JDK + Maven build
- Server JAR: `memind-server/target/memind-server-0.2.0-SNAPSHOT.jar`
- Registered in Hermes MCP config

### MCP Activation Procedure

```mermaid
graph TD
    A[Build Memind JAR] --> B[Configure mcp_servers in config.yaml]
    B --> C[hermes config set mcp_servers.*]
    C --> D[Hermes Restart Required]
    D --> E[MCP tools appear in agent's tool list]
    D --> F[Agent session ends on restart]
```

### Key Commands

```bash
# Add MCP server
hermes config set mcp_servers.<name>.command '<command>'
hermes config set mcp_servers.<name>.args '["arg1", "arg2"]'
hermes config set mcp_servers.<name>.timeout <seconds>

# Disable Gemini API (if quota exceeded)
hermes config set auxiliary.vision.model ''
hermes config set auxiliary.vision.provider 'auto'
hermes config set auxiliary.vision.base_url ''
hermes config set fallback_model.model 'deepseek-v4-flash'
hermes config set fallback_model.provider 'opencode-go'

# Verify config
cat ~/.hermes/config.yaml | grep -A 5 "mcp_servers:"
pm2 list  # Check running processes
```

### Current MCP Config Block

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

# MCP Servers Configured (2026-05-27)

Three MCP servers configured in `~/.hermes/config.yaml`:

## 1. Obsidian FS (npx)
```yaml
obsidian-fs:
  command: npx
  args: ["-y", "@modelcontextprotocol/server-filesystem", "/root/obsidian-vault"]
  timeout: 30
```
Provides filesystem-level access to the Obsidian vault.

## 2. Mythos MCP (Node)
```yaml
mythos:
  command: node
  args: ["/opt/mythos-mcp/mcp-wrapper.js"]
  timeout: 120
```
- Tool: `mythos_run` — runs tasks through OpenCode ACP (port 4096)
- Connects to Cerebras API via OpenCode ACP
- STDIO JSON-RPC MCP server

## 3. OpenCode ACP (Node)
```yaml
opencode-acp:
  command: node
  args: ["/opt/mythos-mcp/opencode-acp-mcp.js"]
  timeout: 120
```
- Tools: `acp_run` (run task), `acp_status` (check server)
- Direct connection to OpenCode ACP at 127.0.0.1:4096
- Created at: `/opt/mythos-mcp/opencode-acp-mcp.js`

## MCP SDK Installation
```bash
pip3 install --break-system-packages mcp
# Installed: mcp-1.27.1
```

## Configuration Location
- `mcp_servers:` section in `~/.hermes/config.yaml`
- All servers use STDIO transport (command + args)
- Tool naming pattern: `mcp_{server_name}_{tool_name}`
- Tools auto-injected into all hermes-* platform toolsets on restart

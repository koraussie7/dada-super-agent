# MCP Wrapper Pattern

The stdio MCP wrapper pattern bridges existing HTTP/PM2 services into Hermes Agent's native MCP client without modifying the service.

## Architecture

```
Hermes Agent (Python)
  │  mcp_servers config.yaml
  │
  ├── obsidian-fs (npx)     ── npx @modelcontextprotocol/server-filesystem
  ├── mythos (node)         ── node /opt/mythos-mcp/mcp-wrapper.js
  │                             └── HTTP → localhost:4096 (OpenCode ACP)
  └── opencode-acp (node)   ── node /opt/mythos-mcp/opencode-acp-mcp.js
                                └── HTTP → localhost:4096 (OpenCode ACP)
```

## When to Use This Pattern

- An existing service already runs (PM2, Docker, systemd) and you want its capabilities available as Hermes tools
- The service exposes an HTTP API but not an MCP interface
- You want to avoid installing additional SDKs/packages

## Implementation Steps

1. **Create a Node.js wrapper** (see `templates/mcp-wrapper.js`):
   - Implement the 3 required MCP methods: `initialize`, `tools/list`, `tools/call`
   - Use `http.request()` to bridge to the existing service
   - STDIO JSON-RPC transport (readline from stdin, write to stdout)

2. **Register in config.yaml**:
   ```yaml
   mcp_servers:
     my-service:
       command: node
       args: ["/path/to/wrapper.js"]
       timeout: 120
   ```

3. **Restart Hermes Agent** — MCP discovery happens at startup

4. **Tools appear** as `mcp_my_service_*` in the tool registry

## Existing Deployment (this system)

| Wrapper | Path | Bridges To | Port |
|---------|------|------------|------|
| `mythos-mcp` | `/opt/mythos-mcp/mcp-wrapper.js` | OpenCode ACP | 4096 |
| `opencode-acp` | `/opt/mythos-mcp/opencode-acp-mcp.js` | OpenCode ACP | 4096 |

Both are registered in `~/.hermes/config.yaml` under `mcp_servers:`.

## Pitfalls

- MCP SDK must be installed: `pip install mcp` (or `pip install --break-system-packages mcp` on Debian/Ubuntu)
- Environment is filtered — only `PATH`, `HOME`, `USER`, `LANG`, `LC_ALL`, `TERM`, `SHELL`, `TMPDIR` + `XDG_*` are passed to subprocesses. Add needed env vars in the `env:` config block.
- Adding/removing servers requires agent restart
- Tool names are prefixed: `mcp_{server}_{tool}` (hyphens/dots → underscores)
- Connection uses exponential backoff on drop (up to 5 retries, max 60s)

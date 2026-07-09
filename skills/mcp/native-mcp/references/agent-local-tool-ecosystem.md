# Agent-to-Local-Machine Tool Ecosystem

Landscape of tools and protocols for AI agents (running on a server)
to access and control a user's local machine (laptop/desktop).

## Communication Protocols

### MCP (Model Context Protocol) — Anthropic's open standard
The primary bridge. An MCP server runs on the target machine and
exposes tools (filesystem, browser, shell, DB) to the AI agent.

- **Filesystem MCP**: `@modelcontextprotocol/server-filesystem` — read/write/edit files in allowed directories.
- **Obsidian MCP**: `obsidian-mcp` — Obsidian-specific: read/write notes, manage tags, search vault content.
- **GitHub MCP**: `@modelcontextprotocol/server-github` — manage repos, issues, PRs.
- **Browser MCP**: Browserbase/Camofox Puppet — headless browser control.

### Cloudflare WebMCP / Browser Rendering
Agent-driven browser sessions through Cloudflare's network.
Useful when the local machine can expose web endpoints.

### WebSocket / Reverse Tunnel
For cases where the local machine is behind NAT:
- **Cloudflare Tunnel**: `cloudflared tunnel` — secure outbound-only tunnel.
- **Ngrok / Bore**: Quick HTTP tunnels for development.
- **Tailscale**: Mesh VPN — simplest if both machines can install it.

## Browser Automation

| Tool | Approach | Best For |
|------|----------|----------|
| **Browser Use** (`browser-use`) | LLM drives Playwright agentically | Multi-step web tasks, form filling, data extraction |
| **Playwright** (Hermes built-in) | Direct browser automation | Simple navigate/click/type, DOM extraction |
| **Claude Computer Use** | Screenshot-based GUI control | Desktop apps, non-web UIs |
| **Browserbase** | Cloud-hosted headless browsers | Scalable web scraping |

## Remote Agent Archetypes

### 1. Hermes Agent (native)
Hermes on the local machine connects to the same Telegram/Discord/etc.
as the server agent. Both share tool access. No tunnel needed.

### 2. Lightweight Telegram C2 Agent (MythosR4T pattern)
A small Python script runs on the target machine, registered as a
Telegram bot. The server agent sends commands via Telegram Bot API.
Advantages: no port forwarding, no NAT issues, instant notification.

Capabilities:
- File system navigation (ls, cd, pwd)
- File upload/download via Telegram
- Command execution (shell/cmd)
- Screenshot capture
- Persistent background service

### 3. SSH / Rsync Agent
Traditional approach. Requires the target machine to run an SSH server
reachable from the agent's network (directly or via tunnel).

## Security Patterns

1. **Docker isolation**: Run agent tools inside a container, never on the host OS directly.
2. **HMAC signing**: Sign file transfer payloads with a shared secret.
3. **Telegram ID whitelist**: Only accept commands from authorized Telegram user IDs.
4. **MCP environment filtering**: Hermes strips most env vars from MCP subprocesses to prevent credential leaks.
5. **Read-only mode**: Filesystem MCP can be configured read-only by omitting write tools.

## Decision Flow

```
Need to access a local machine from a server agent?
├─ Machine has public IP or tunnel? → SSH / rsync (simplest)
├─ Machine is behind NAT (home/office)?
│  ├─ Need file sync only?
│  │  ├─ Git-based: `git push/pull` (no infra needed)
│  │  ├─ Syncthing: P2P auto-sync
│  │  └─ Custom agent: Telegram C2 + HTTP upload pattern
│  └─ Need interactive control?
│     ├─ Tailscale (best UX, 5min setup)
│     ├─ Cloudflare Tunnel (requires domain)
│     └─ Telegram C2 agent (MythosR4T-style)
└─ Machine runs Windows?
   ├─ SSH (OpenSSH available in Win 10+)
   ├─ Python agent with aiogram (no SSH needed)
   └─ Compiled EXE (PyInstaller for zero-dep deploy)
```

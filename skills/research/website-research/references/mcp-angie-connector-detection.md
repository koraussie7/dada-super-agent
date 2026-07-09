# MCP/Angie Agent Connector Detection

## Overview

Elementor Cloud sites can embed an **MCP (Model Context Protocol) Agent bridge** via a module called `mcp-to-angie-connector`. This enables AI agents running in the browser (Angie SDK) to interact with a remote MCP server hosted at Elementor's infrastructure.

## Detection Pattern

| Signal | What to Look For |
|--------|-----------------|
| **Script path** | `/.cloud/module/mcp-to-angie-connector/assets/dist/angie-mcp-init.js` |
| **SDK class** | `AngieMcpSdk` — constructor, registration queue, client manager |
| **Protocol** | MCP JSON-RPC via `window.postMessage` + `MessageChannel` |
| **Server URL** | `https://my.elementor.com/hosting/api/v4/hosting-mcp/mcp` |
| **Transport** | `STREAMABLE_HTTP` (SSE-based) or `postMessage` |
| **SDK lib** | Zod v2.0 (full MCP schema validation in the init script) |

## What the Script Does

1. **Angie Detection** — Polls `window.postMessage()` every 500ms (up to 250 attempts) for `sdk-angie-ready-ping` response
2. **Server Registration** — Calls `registerRemoteServer()` with server config (name, version, description, remote URL)
3. **Queue Management** — If Angie isn't ready yet, queues registrations and processes them when Angie signals readiness
4. **Client Creation** — Uses `MessageChannel` to create an MCP client connection via `sdk-request-client-creation` message
5. **Server Init** — Listens for `sdk-request-init-server` messages to connect local server instances

## Relevance for Code Analysis

Finding an MCP/Angie connector on a site means:

- The site is **designed for AI agent interaction** — not just human browsing
- The site **hosts an MCP server endpoint** (remote URL at Elementor infrastructure)
- The site can receive **programmatic tool calls** from agents
- For **banking/finance sites**, this is anomalous — implies the site architecture anticipates agent-driven workflows

## How to Investigate

```javascript
// From browser console — detect the connector
const scripts = Array.from(document.querySelectorAll('script'));
const mcp = scripts.find(s => s.src?.includes('mcp-to-angie'));

if (mcp) {
  // Fetch and analyze
  const resp = await fetch(mcp.src);
  const code = await resp.text();
  
  // Extract remote MCP server URL
  const urlMatch = code.match(/url:\s*"([^"]+)"/);
  const url = urlMatch ? urlMatch[1] : 'unknown';

  // Extract registered server name  
  const nameMatch = code.match(/name:\s*"([^"]+)"/);
  const name = nameMatch ? nameMatch[1] : 'unknown';

  // Check for Zod schema version
  const zodVersion = code.includes('"2.0"') ? '2.0' : 'unknown';
  
  console.log({ url, name, zodVersion, scriptSize: code.length });
}
```

```bash
# From terminal — check the MCP server endpoint
curl -sI "https://my.elementor.com/hosting/api/v4/hosting-mcp/mcp"
# If 401: endpoint exists but requires auth (expected)
# If 404/403: endpoint may be disabled or different
```

## Related Skills

- `website-research` — parent skill for site code analysis

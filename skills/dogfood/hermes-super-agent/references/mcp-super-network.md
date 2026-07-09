# Super Agent MCP Network — Multi-Agent Integration

## Architecture

A multi-agent MCP network connects independent AI services via stdio or HTTP MCP wrappers, making each agent's tools discoverable within the primary agent's tool registry.

```
Hermes Agent (primary)
  ├── MCP: obsidian-fs          (filesystem access)
  ├── MCP: mythos               (OpenCode ACP → Cerebras AI)
  ├── MCP: opencode-acp         (direct OpenCode ACP)
  └── MCP: openclaw-gateway     (OpenClaw tools) [future]
```

## Pattern: Wrapping PM2 Services as stdio MCP Servers

Existing long-running services (PM2, Docker) expose HTTP APIs but not MCP. Wrap them with a lightweight stdio MCP server that proxies tool calls:

```
Agent ⇄ STDIO JSON-RPC ⇄ MCP Wrapper ⇄ HTTP API ⇄ Existing Service
```

### Template for a PM2 MCP Wrapper

```javascript
/**
 * MCP Wrapper for existing services
 * STDIO JSON-RPC → HTTP proxy to running service
 */
const http = require('http');

const SERVICE_PORT = 4096;
const SERVICE_HOST = '127.0.0.1';

const TOOLS = [
  {
    name: 'my_tool',
    description: 'Tool description shown to the agent',
    inputSchema: {
      type: 'object',
      properties: {
        prompt: { type: 'string', description: 'Input parameter' },
      },
      required: ['prompt']
    }
  }
];

// STDIO MCP protocol handler
let buffer = '';
process.stdin.setEncoding('utf8');
process.stdin.on('data', chunk => {
  buffer += chunk;
  const lines = buffer.split('\n');
  buffer = lines.pop();
  for (const line of lines) {
    try { handleMessage(JSON.parse(line)); } catch(e) {}
  }
});

function send(msg) {
  process.stdout.write(JSON.stringify(msg) + '\n');
}

async function callService(prompt) {
  // Proxy to the existing service
  return new Promise((resolve, reject) => {
    const payload = JSON.stringify({ prompt, stream: false });
    const req = http.request({
      hostname: SERVICE_HOST, port: SERVICE_PORT,
      path: '/run', method: 'POST',
      headers: { 'Content-Type': 'application/json',
                 'Content-Length': Buffer.byteLength(payload) }
    }, res => {
      let body = '';
      res.on('data', d => body += d);
      res.on('end', () => resolve(body));
    });
    req.on('error', reject);
    req.write(payload);
    req.end();
  });
}

async function handleMessage(msg) {
  switch (msg.method) {
    case 'initialize':
      send({ jsonrpc: '2.0', id: msg.id, result: {
        protocolVersion: '0.1.0',
        capabilities: { tools: {} },
        serverInfo: { name: 'my-service-mcp', version: '1.0.0' }
      }});
      break;
    case 'tools/list':
      send({ jsonrpc: '2.0', id: msg.id, result: { tools: TOOLS }});
      break;
    case 'tools/call':
      try {
        const result = await callService(msg.params.arguments.prompt);
        send({ jsonrpc: '2.0', id: msg.id, result: {
          content: [{ type: 'text', text: result.substring(0, 50000) }]
        }});
      } catch(e) {
        send({ jsonrpc: '2.0', id: msg.id, result: {
          content: [{ type: 'text', text: e.message }], isError: true
        }});
      }
      break;
    case 'notifications/initialized': break;
    default:
      if (msg.id)
        send({ jsonrpc: '2.0', id: msg.id,
               error: { code: -32601, message: `Unknown: ${msg.method}` }});
  }
}

send({ jsonrpc: '2.0', method: 'log',
       params: { message: 'MCP Wrapper started' }});
```

### Registering in config.yaml

```yaml
mcp_servers:
  my-service:
    command: node
    args:
      - /opt/my-service/mcp-wrapper.js
    timeout: 120
```

After restart, tools appear as `mcp_my_service_my_tool`.

## Existing Wrappers (this system)

| Wrapper | Location | Connects to |
|---------|----------|-------------|
| Mythos MCP | `/opt/mythos-mcp/mcp-wrapper.js` | OpenCode ACP (port 4096) |
| OpenCode ACP | `/opt/mythos-mcp/opencode-acp-mcp.js` | OpenCode ACP (port 4096) |

## 11-Agent Super Network Reference

Full config from `koraussie7/-AI-agent` repo (`super-agent/mcp/mcp-servers.json`):

```json
{
  "servers": {
    "openclaw-gateway": {
      "command": "node",
      "args": ["dist/index.js", "gateway", "run"],
      "env": {"OPENCLAW_HOME": "/root/.openclaw"}
    },
    "hermes-agent": {
      "command": "/root/.local/bin/hermes",
      "args": ["gateway", "run"],
      "env": {"HERMES_HOME": "/root/.hermes"}
    },
    "openclaude": {
      "command": "/usr/local/bin/oc",
      "args": ["-p", "Ready. Send code task."],
      "env": {
        "CLAUDE_CODE_USE_OPENAI": "0",
        "OPENAI_BASE_URL": "https://opencode.ai/zen/go/v1"
      }
    },
    "mythos-router": {
      "command": "node",
      "args": ["mythos-router/dist/index.js"]
    },
    "tavily-search": {
      "command": "node",
      "args": ["tavily-search/src/index.js"]
    },
    "openviking": {
      "command": "openviking/target/release/openviking",
      "args": ["--mcp"]
    },
    "wrenai": {
      "command": "python3",
      "args": ["wrenai/server.py"]
    },
    "memind": {
      "command": "java",
      "args": ["-jar", "memind/target/memind.jar"]
    },
    "roo-memory-bank": {
      "command": "node",
      "args": ["roo-memory-bank/index.js"]
    },
    "obscura": {
      "command": "obscura/target/release/obscura",
      "args": ["--mcp"]
    },
    "open-mythos": {
      "command": "python3",
      "args": ["-m", "open_mythos.mcp_server"]
    }
  }
}
```

### Key Principles

1. Each agent runs independently (PM2, Docker, or direct binary)
2. MCP wrappers expose their tools as STDIO JSON-RPC
3. No agent-to-agent coupling — MCP is the integration boundary
4. Tools are namespaced (`mcp_{server}_{tool}`) to avoid collisions
5. Unified config via `.env.opencode` (shared API key, base URL, model)

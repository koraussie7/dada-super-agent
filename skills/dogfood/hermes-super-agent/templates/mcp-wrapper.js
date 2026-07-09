/**
 * MCP STDIO Wrapper Template
 * 
 * Copy this template and modify for any existing HTTP service you want
 * to expose as an MCP server. Hermes Agent's native MCP client will
 * discover and register tools automatically at startup.
 *
 * How it works:
 * 1. MCP client sends JSON-RPC over stdin/stdout
 * 2. This wrapper translates calls to HTTP requests to your service
 * 3. Responses are sent back as JSON-RPC over stdout
 *
 * Registration: Add to ~/.hermes/config.yaml under mcp_servers:
 *   service-name:
 *     command: node
 *     args: ["/path/to/your-wrapper.js"]
 *     timeout: 120
 */

const http = require('http');

const TARGET_PORT = 4096;      // ← CHANGE: your HTTP service port
const TARGET_HOST = '127.0.0.1';
const SERVER_NAME = 'my-service';  // ← CHANGE: becomes mcp_my_service_* tool prefix
const SERVER_VERSION = '1.0.0';

const TOOLS = [
  {
    name: 'run',  // ← CHANGE: your tool names
    description: 'Execute a task through the service',
    inputSchema: {
      type: 'object',
      properties: {
        prompt: { type: 'string', description: 'Task to execute' },
      },
      required: ['prompt']
    }
  }
];

// ── STDIO JSON-RPC Transport ──────────────────────────────────────

let buffer = '';
process.stdin.setEncoding('utf8');

process.stdin.on('data', chunk => {
  buffer += chunk;
  const lines = buffer.split('\n');
  buffer = lines.pop();
  for (const line of lines) {
    try { handleMessage(JSON.parse(line)); }
    catch(e) {}
  }
});

function send(msg) {
  process.stdout.write(JSON.stringify(msg) + '\n');
}

// ── HTTP Call Helper ──────────────────────────────────────────────

function callService(payload) {
  return new Promise((resolve, reject) => {
    const data = JSON.stringify(payload);
    const req = http.request({
      hostname: TARGET_HOST, port: TARGET_PORT,
      path: '/run', method: 'POST',
      headers: { 'Content-Type': 'application/json', 'Content-Length': Buffer.byteLength(data) }
    }, res => {
      let body = '';
      res.on('data', d => body += d);
      res.on('end', () => resolve(body));
    });
    req.on('error', reject);
    req.write(data);
    req.end();
  });
}

// ── MCP Protocol Handlers ─────────────────────────────────────────

async function handleMessage(msg) {
  switch (msg.method) {
    case 'initialize':
      send({ jsonrpc: '2.0', id: msg.id, result: {
        protocolVersion: '0.1.0',
        capabilities: { tools: {} },
        serverInfo: { name: SERVER_NAME, version: SERVER_VERSION }
      }});
      break;

    case 'tools/list':
      send({ jsonrpc: '2.0', id: msg.id, result: { tools: TOOLS }});
      break;

    case 'tools/call': {
      const toolName = msg.params.name;
      const args = msg.params.arguments || {};
      
      try {
        const result = await callService(args);
        send({ jsonrpc: '2.0', id: msg.id, result: {
          content: [{ type: 'text', text: result.substring(0, 50000) }]
        }});
      } catch(e) {
        send({ jsonrpc: '2.0', id: msg.id, result: {
          content: [{ type: 'text', text: e.message }], isError: true
        }});
      }
      break;
    }

    case 'notifications/initialized':
      break;

    default:
      if (msg.id)
        send({ jsonrpc: '2.0', id: msg.id, error: { code: -32601, message: `Unknown: ${msg.method}` }});
  }
}

// ── Startup Signal ────────────────────────────────────────────────

send({ jsonrpc: '2.0', method: 'log', params: { message: `${SERVER_NAME} MCP wrapper started` }});

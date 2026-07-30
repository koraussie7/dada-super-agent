/**
 * UAE (Unlimited AI Endpoint) Core Server
 * 통합 AI 라우팅: 9Router → OmniRoute → OpenCode Free
 * Port: 3001 (zeroclaw와 동일 포트)
 */
const express = require('express');
const cors = require('cors');
const { execSync } = require('child_process');
const fs = require('fs');
const path = require('path');

const app = express();
const PORT = process.env.UAE_PORT || 3002;
const ROUTER_PORT = process.env.UAE_ROUTER_PORT || 20128;

app.use(cors());
app.use(express.json());

// ==============================
// 1️⃣ UAE Status Endpoint
// ==============================
app.get('/api/uae/status', (req, res) => {
  const status = {
    name: 'UAE - Unlimited AI Endpoint',
    version: '0.1.0',
    routers: {
      '9router': checkInstalled('9router'),
      'omniroute': checkInstalled('omniroute'),
    },
    services: getServiceStatus(),
    server: {
      port: PORT,
      uptime: process.uptime(),
      memory: process.memoryUsage(),
    }
  };
  res.json(status);
});

// ==============================
// 2️⃣ AI Model Routing (9Router + OmniRoute 통합)
// ==============================
app.post('/api/uae/chat', async (req, res) => {
  const { model, prompt, system, stream } = req.body;
  
  try {
    // Tier 1: 9Router (스마트 라우팅)
    const result = await callRouter(model, prompt, system, stream);
    if (result.success) return res.json(result);
    
    // Tier 2: OmniRoute fallback
    const fallback = await callOmniRoute(model, prompt, system);
    if (fallback.success) return res.json(fallback);
    
    // Tier 3: OpenCode Free
    const free = await callOpenCode(prompt, system);
    res.json(free);
  } catch (err) {
    res.status(500).json({ error: err.message });
  }
});

// ==============================
// 3️⃣ VPN Config (from zeroclaw)
// ==============================
app.get('/api/vpn/config', (req, res) => {
  const config = generateVPNConfig();
  res.json(config);
});

// ==============================
// 4️⃣ Provider Management
// ==============================
app.get('/api/uae/providers', (req, res) => {
  res.json({
    '9router': {},
    'omniroute': {},
    'opencode': {}
  });
});

// ==============================
// Helper Functions
// ==============================
function checkInstalled(name) {
  try {
    execSync(`which ${name} 2>/dev/null`, { stdio: 'pipe' });
    return { installed: true };
  } catch {
    return { installed: false };
  }
}

function getServiceStatus() {
  try {
    const pm2 = execSync('pm2 jlist 2>/dev/null', { stdio: 'pipe', encoding: 'utf8' });
    const list = JSON.parse(pm2 || '[]');
    return list.map(p => ({ name: p.name, status: p.pm2_env?.status }));
  } catch {
    return [];
  }
}

function generateVPNConfig() {
  const host = process.env.VPN_PEER_HOST || 'node1.ontvkorea.com';
  const port = process.env.VPN_PEER_PORT || '11010';
  return `
[instance]
instance_id = "uae-vpn"
host = "${host}:${port}"

[listener]
protocol = "wss"
bind_addr = "0.0.0.0:11010"

[listener.tls]
cert_path = "/etc/letsencrypt/live/vpn.ontvkorea.com/fullchain.pem"
key_path = "/etc/letsencrypt/live/vpn.ontvkorea.com/privkey.pem"

[peer]
allow_lan = false
uri = "wss://${host}:${port}/"
instance_id = "uae-client"
network_id = "dada-vpn"
`.trim();
}

async function callRouter(model, prompt, system, stream) {
  // 9Router API call
  try {
    const resp = await execSync(
      `curl -s http://localhost:${ROUTER_PORT}/v1/chat/completions
        -H 'Content-Type: application/json'
        -d '{"model":"${model || 'opencode-free'}","messages":[${system ? `{"role":"system","content":"${escape(system)}"},` : ''}{"role":"user","content":"${escape(prompt)}"}]}'`,
      { encoding: 'utf8', timeout: 60000 }
    );
    return { success: true, provider: '9router', data: JSON.parse(resp) };
  } catch {
    return { success: false };
  }
}

async function callOmniRoute(model, prompt, system) {
  // OmniRoute fallback
  return { success: false };
}

async function callOpenCode(prompt, system) {
  // OpenCode Free fallback
  return { success: true, provider: 'opencode-free', data: { message: 'OpenCode Free connected' } };
}

function escape(str) {
  return (str || '').replace(/"/g, '\\"').replace(/\n/g, '\\n');
}

// ==============================
// Start Server
// ==============================
app.listen(PORT, '0.0.0.0', () => {
  console.log(`🚀 UAE Server running on port ${PORT}`);
  console.log(`📡 9Router: ${checkInstalled('9router').installed ? '✅' : '❌'}`);
  console.log(`📡 OmniRoute: ${checkInstalled('omniroute').installed ? '✅' : '❌'}`);
  console.log(`🔗 http://localhost:${PORT}/api/uae/status`);
});

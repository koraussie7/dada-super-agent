# Remote Connection to OpenClaw Control

Connect to the **OpenClaw Control web UI** (port 18789) from another device on the same Tailnet or LAN.

## Architecture

```
┌─── Remote Machine ───┐           ┌─── Local Device ───┐
│  OpenClaw Control UI  │           │  Browser            │
│  (port 18789)         │  ←──→    │  (Chrome/Edge)      │
│  Hermes Gateway       │           │                     │
│  (port 8643)          │           │                     │
└───────────────────────┘           └─────────────────────┘
```

**OpenClaw Control** (port 18789) is a **web UI** — accessed via browser, NOT a standalone desktop app. The browser connects to OpenClaw control which in turn talks to Hermes Gateway (port 8643).

## Option A: Tailscale Serve (Recommended)

### Prerequisites
- Both machines logged into the **same Tailnet** (same Tailscale account)
- Tailscale installed on both

### Step 1 — Start Tailscale Serve on the gateway host

```bash
tailscale serve --yes --bg --https 443 http://127.0.0.1:18789
```

This proxies `https://<hostname>.ts.net/` → `http://127.0.0.1:18789`.

Verify:
```bash
tailscale serve status
# → https://<hostname>.tailXXXX.ts.net/ |-- / proxy http://127.0.0.1:18789
```

### Step 2 — Connect from a remote device

Open **a browser** (Chrome, Edge, etc.) on the remote device and go to:

```
https://<hostname>.tailXXXX.ts.net/
```

**⚠️ Crucially:** Use `https://` not `wss://` — the browser opens a normal HTTPS page. WebSocket upgrades happen automatically inside the page's JavaScript if needed. The first connection is always a regular HTTPS page load.

### Step 3 — Device approval (if needed)

If a new browser/device shows a blank page or auth error:
```bash
openclaw devices approve --latest
```

## Option B: SSH Tunnel (No Tailscale)

When the remote device is **not on the same Tailnet**, use SSH port forwarding.

### Step 1 — Open SSH tunnel on the local device

```bash
ssh -L 18789:127.0.0.1:18789 user@<gateway-host>
```

Keep this terminal open — closing it drops the tunnel.

### Step 2 — Connect in browser

Go to:
```
http://localhost:18789
```

## Step 4 — Configure Gateway URL + Token in OpenClaw Control

After the OpenClaw Control page loads in your browser, you'll see a **settings/login screen** asking for:

| Field | What to enter |
|-------|---------------|
| **Gateway URL** | `http://<tailscale-ip>:8643` or `http://<hostname>.tailXXXX.ts.net:8643` |
| **Token** | The `api_server.key` from `~/.hermes/config.yaml` on the gateway host |

### How to find the values

**Gateway URL** — Use one of:
```bash
# Option A: Tailscale IP (simplest)
echo "http://$(tailscale ip -4):8643"
# → http://100.x.x.x:8643

# Option B: Tailscale FQDN
tailscale status | head -1 | awk '{print "http://"$2".tailXXXX.ts.net:8643"}'
# → http://privseai.tailXXXX.ts.net:8643
```

> **Why this works:** Tailscale allows direct TCP access to **any port** on any same-tailnet device. Port 8643 (Hermes API server) is reachable from your remote browser without `tailscale serve` — the Tailscale Serve is only needed for the OpenClaw Control UI (port 18789 → HTTPS 443).

**Token** — Read from Hermes config:
```bash
grep -A1 'api_server:' ~/.hermes/config.yaml | grep 'key:' | awk '{print $2}'
# → hermes-desktop-key
```

### What happens after you enter them

The browser's JavaScript connects directly to the Hermes Gateway API server on port 8643 (via WebSocket upgrade). You should see the OpenClaw Control dashboard with agent status, session list, and real-time 3D visualization if enabled.

### If connection fails after entering Gateway URL + Token

| Symptom | Likely Cause | Fix |
|---------|-------------|-----|
| Loading spinner never resolves | Port 8643 not reachable from remote browser | Verify `ss -tlnp \| grep 8643` on gateway host. Check `ufw`/firewall allows Tailscale interface. |
| "Unauthorized" or "Invalid token" | Wrong token, or token changed | Re-read `api_server.key` from `~/.hermes/config.yaml`. It's case-sensitive. |
| CORS error in browser console | `cors_origins` not set to `*` | Check `api_server.cors_origins` in config.yaml -- must be `'*'` for cross-origin browser access. |
| **"origin not allowed (open the Control UI from the gateway host)"** | OpenClaw Control's `gateway.controlUi.allowedOrigins` doesn't include the Tailscale FQDN origin | **Fix:** Add the Tailscale origin to `~/.openclaw/openclaw.json`: add `"https://<hostname>.tailXXXX.ts.net"` to `gateway.controlUi.allowedOrigins`, then restart OpenClaw gateway with `systemctl --user restart openclaw-gateway`. Alternatively use wildcard `"*"`. |

## Critical: OpenClaw Has Its Own Auth Token (Separate from Hermes)

The biggest gotcha when setting up remote access: **OpenClaw Control has two auth layers**, and confusing them causes `token_mismatch` errors.

### Two Auth Layers

| Layer | What it protects | Config location | Default token |
|-------|-----------------|-----------------|---------------|
| **OpenClaw gateway auth** | WebSocket connection from browser to port 18789 (Control UI) | `~/.openclaw/openclaw.json` → `gateway.auth.token` | `claw-token-xyz` |
| **Hermes API server key** | API calls to Hermes Gateway (port 8643) | `~/.hermes/config.yaml` → `api_server.key` | `hermes-desktop-key` |

### The Connection Flow

1. Browser opens `https://<hostname>.ts.net/` → Tailscale Serve proxies to `http://127.0.0.1:18789` (OpenClaw Control)
2. OpenClaw Control JS loads in browser and immediately opens a **WebSocket back to port 18789**
3. This WebSocket must authenticate with the **OpenClaw gateway auth token** (layer 1)
4. Only after that succeeds, the user enters a Gateway URL + Token to connect to the **Hermes API** (layer 2)

### The `token_mismatch` Error

**Symptom:** Browser shows `reason=token_mismatch` in OpenClaw gateway logs:
```
[ws] unauthorized ... reason=token_mismatch ... origin=https://privseai.tailXXXX.ts.net
```

**Root cause:** The user entered `hermes-desktop-key` (the Hermes API key) in the Control UI, but the Control UI's WebSocket to port 18789 needs the OpenClaw gateway's own auth token (`claw-token-xyz`).

**Fix — Unify the tokens:**

The simplest approach: **change the OpenClaw gateway auth token to match the Hermes API key** so both layers use the same credential.

```bash
# Edit ~/.openclaw/openclaw.json
# Under `gateway.auth.token`, change from "claw-token-xyz" to "hermes-desktop-key"
```

```json
{
  "gateway": {
    "auth": {
      "mode": "token",
      "token": "hermes-desktop-key"   // ← match Hermes API key
    }
  }
}
```

Then restart:
```bash
systemctl --user restart openclaw-gateway.service
```

After the fix, the user enters `hermes-desktop-key` in the Control UI and it authenticates correctly at both layers.

## Known Issue: Systemd Restart Loop After Config Change

When you edit `openclaw.json` and restart via `systemctl --user restart openclaw-gateway`, the service may briefly enter an `activating (auto-restart)` loop. The original OpenClaw process (started independently, not via systemd) holds port 18789, causing each systemd-spawned instance to detect "already running under systemd" and exit cleanly. systemd then respawns it immediately, creating a restart cycle.

**Diagnosis:**
```bash
systemctl --user status openclaw-gateway --no-pager
# → Shows high restart counter: "restart counter is at 5"
# → Process code=exited, status=0/SUCCESS
# BUT: ss -tlnp | grep 18789 shows a DIFFERENT PID from the systemd MainPID
```

**Fix — Kill the stale process then restart systemd service:**
```bash
# 1. Find and kill the original (non-systemd) PID
kill $(ss -tlnp | grep 18789 | grep -oP 'pid=\K[0-9]+') 2>/dev/null

# 2. Wait for port to be free
sleep 3

# 3. Restart systemd service cleanly
systemctl --user restart openclaw-gateway

# 4. Wait and verify
sleep 10
curl -s -o /dev/null -w "%{http_code}" http://127.0.0.1:18789/
# → Should return 200 with new PID matching systemd
```

## `gateway.bind` Constraints With Auth

OpenClaw's `bind` setting interacts with `auth.mode`:

| `bind` value | `auth: "none"` | `auth: "token"` |
|-------------|----------------|-----------------|
| `"lan"` | ❌ **REFUSED** — gateway refuses to start: `"Refusing to bind gateway to lan without auth."` | ✅ Works — but needs `allowInsecureAuth: true` in `controlUi` |
| `"localhost"` (auto-normalized to `"loopback"`) | ✅ Allowed — binds to 127.0.0.1 only | ✅ Allowed |
| `"loopback"` | ✅ Allowed | ✅ Allowed |

**Key insight:** When connecting via Tailscale Serve (which proxies `https://<hostname>.ts.net/` → `http://127.0.0.1:18789`), the gateway only needs to bind to `localhost`/`loopback` because Tailscale Serve handles external TLS termination. You can safely disable auth with `bind: loopback`:

```json
{
  "gateway": {
    "bind": "loopback",        // or "localhost" (auto-normalizes)
    "auth": { "mode": "none" }
  }
}
```

This is especially useful for SSH tunnel setups where the browser connects via `http://localhost:18789/` — no auth token needed in the URL or settings.

> **Note:** OpenClaw normalizes `bind: "localhost"` to `"loopback"` in the config file on save. Don't be surprised if you see `"loopback"` after setting `"localhost"`.

## Common Pitfalls

| Symptom | Likely Cause | Fix |
|---------|-------------|-----|
| Browser says "connection refused" | Tailscale not logged in on the remote device, or wrong hostname | Verify both devices show in `tailscale status`. Check the FQDN shown in `tailscale serve status`. |
| Browser loads but shows blank/error | Port 18789 isn't serving the UI | Check `ss -tlnp \| grep 18789`. If empty, restart OpenClaw gateway. |
| `wss://` URL doesn't connect in browser | Browsers don't open bare WebSocket URLs as pages | Use `https://` instead. The page JS will upgrade to wss:// internally. |
| "This site can't be reached" on HTTPS | Tailscale cert not ready yet | Wait ~10 seconds after running `tailscale serve`. First-time TLS cert provisioning takes a moment. |
| New browser needs approval | OpenClaw gatekeeper prevents unauthorized devices | Run `openclaw devices approve --latest` on the gateway host. |
| SSH tunnel works but UI is broken | WebSocket connections crossing the tunnel need upgrade header | Make sure `-L` forwards to the correct destination port and nothing else is binding localhost:18789. |
| **"origin not allowed"** when entering Gateway URL + Token | Tailscale FQDN not in `gateway.controlUi.allowedOrigins` in openclaw.json | Add the Tailscale origin to the list (or use `"*"`) and restart gateway. |
| **"token_mismatch"** in gateway logs | Browser is using the Hermes API key but OpenClaw gateway expects its own auth token | Unify tokens — change `gateway.auth.token` to match `api_server.key` from Hermes config. |
| **"gateway token missing"** after setting `auth.mode: "none"` _and_ `bind: "lan"` | Gateway refuses to start without auth when bind=lan | Change `bind` to `"loopback"` (safe behind Tailscale Serve) or add a proper auth token. |
| **Systemd keeps restarting** after config edit | Original stale process holds port 18789, new systemd instances detect it and exit | Kill the original PID directly, then restart systemd service. |
| **Old gateway process refuses to die after `systemctl stop`** | The original process was started manually (`node ... gateway --port 18789`), not via systemd | Use `ss -tlnp \\| grep 18789` to find the PID, then `kill <PID>` (or `kill -9` if stubborn). Verify port is free before restarting. |
| **Browser shows "protocol mismatch" error** | OpenClaw version was updated; browser has OLD index.html cached referencing stale asset filenames | Hard refresh: `Ctrl+Shift+R` or DevTools → Network → "Disable cache" → reload. |
| **Agent uses wrong model despite `model.primary` being set** | `agentRuntime.id: "codex"` overrides the model selection | Remove `agentRuntime` from `openclaw.json` entirely to let `model.primary` take effect. |

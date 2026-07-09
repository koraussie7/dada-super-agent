---
name: minima-node
description: Setup, manage, and interact with Minima blockchain nodes — private testnet, MDS API, token operations, and multi-server deployment
---

# Minima Blockchain Node Management

## When to Use

- Setting up a new Minima node on a server (Java JAR + systemd)
- Creating/managing Minima private testnets with genesis flag (this IS the "fork")
- Interacting with Minima MDS API (port 9003) for token creation and transfer
- Deploying or troubleshooting the Minima Token API web server
- Multi-server Minima node topology (separate p2p/testnet instances)
- Investigating Minima issues — always check server source code/config first

## Understanding "Fork" in Minima Context

A **Minima fork** in this project means running a **private testnet with `-genesis`** that creates a completely new blockchain starting from block 1. This is the correct meaning of "fork" in this context — NOT a GitHub code fork.

```
java -jar minima.jar -test -nop2p -genesis ...
                    ↓        ↓        ↓
              private net  no main  brand-new
                           net P2P  genesis block
```

### What Happens at Genesis

On first run with `-genesis`, Minima creates:
- **chainid**: `0x00`
- **Block #1** (genesis) with current timestamp
- **Total supply**: **1,000,000,000** (1 billion) coins minted
- The coinbase is labeled `SPARTACUSLOVESMINIMA` (hardcoded in Minima)
- Genesis transaction: 1 input (coinbase) → 1 output (first address)
- This is a **private, isolated chain** — not connected to Minima mainnet or public testnet

## Server Architecture

### Two-Server Topology
```
┌──────────────────────────┐     ┌──────────────────────────┐
│  #1 privseai (225)       │     │  #2 p2p (110)            │
│                          │     │                          │
│  Token API (port 8766)   │────→│  Minima Node             │
│  FastAPI proxy           │     │  Port 9003 (MDS HTTPS)   │
│  serv: /root/minima-api/ │     │  Port 9001 (P2P)         │
│  config: minima-conf.yaml│     │  Data: /root/minima-data │
└──────────────────────────┘     └──────────────────────────┘
```

- Token API (FastAPI on privseai) proxies MDS commands to the Minima node
- Minima node can run on the same server or a different server
- Custom config file at `/root/minima-conf.yaml` for persistent settings

### Source Code Location
The Minima source repository is at `/root/Minima/` (cloned from `github.com/minima-global/Minima`). The built JAR is at `/root/Minima/jar/minima.jar`. This is the upstream code — customization is via runtime flags only, not code modification.

### Flags
- `-data <path>` — blockchain data storage directory
- `-test` — private testnet mode (no mainnet connection)
- `-genesis` — generate genesis block on first run (**this is the fork!**)
- `-nop2p` — disable P2P networking (isolated node; prevents connecting to public testnet peers)
- `-mdsenable` — enable MDS (Minima Data Server) for API access
- `-mdspassword <pwd>` — MDS authentication password
- `-daemon` — run as daemon (no interactive console)

### Ports
| Port | Protocol | Purpose |
|------|----------|---------|
| 9001 | P2P | Minima peer-to-peer networking |
| 9003 | HTTPS | MDS API + Web UI (JSON RPC via long-poll) |
| 9005 | HTTP | RPC endpoint (enabled via `-rpc` flag; NOT enabled by default). Uses HTTP Basic Auth. |

> **Note on RPC availability**: Port 9005 is only available when the node is started with `-rpc` (e.g., `-rpc -rpcpassword mypass`). The `-daemon` flag alone does NOT enable RPC. If port 9005/9003 doesn't respond to HTTP POST, use SSH+tmux interaction instead (see below).

## Investigation Workflow (User Preference)

When investigating Minima issues, prefer this order:
1. **Check server first** — look at running processes, systemd logs, source files, config files
2. **Check local git repo** — `/root/Minima/` for source reference
3. **Search GitHub/web** — only after server-side investigation is exhausted

The user explicitly prefers: *"서버코드보면 알수있지않나"* (looking at server code will tell you) over external searches.

## Steps

### 1. Install Minima

```bash
# Download the JAR
wget -O /root/minima.jar https://github.com/minima-global/Minima/releases/latest/download/minima.jar

# Or clone source and build
cd /root
rm -rf Minima 2>/dev/null
git clone https://github.com/minima-global/Minima.git
cd Minima
# Build JAR
chmod +x ./buildjars.sh
./buildjars.sh
# Built JARs go to Minima/jar/
```

### 2. Create Custom Config (Optional)

Create `/root/minima-conf.yaml` for persistent flag settings:
```yaml
data: /root/minima-data
test: true
genesis: true
port: 19001
mdsenable: true
mdspassword: <PASSWORD>
daemon: true
```

### 3. Create systemd Service

Create `/etc/systemd/system/minima.service`:

```ini
[Unit]
Description=Minima Blockchain Node (Private Testnet)
After=network.target

[Service]
Type=simple
ExecStart=/usr/bin/java -jar /root/minima.jar -data /root/minima-data -test -nop2p -genesis -mdsenable -mdspassword <PASSWORD> -daemon
Restart=on-failure
RestartSec=5
User=root
WorkingDirectory=/root
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
```

Flags for different modes:
- **Private testnet (isolated, forked chain)**: `-test -nop2p -genesis`
- **Testnet with peers**: `-test -genesis` (remove `-nop2p`)
- **Mainnet**: remove `-test`, keep `-genesis` only if first run

### 4. Start & Enable

```bash
systemctl daemon-reload
systemctl enable minima
systemctl start minima

# Verify
systemctl status minima
journalctl -u minima -f --no-hostname
```

### 5. Verify Node Running

```bash
# Check process
ps aux | grep minima.jar

# Check ports
ss -tlnp | grep -E '9001|9003'

# Check genesis from logs (look for block 1 in journal)
journalctl -u minima --no-hostname | grep -o '"block":"1"' | head -1

# Quick check via MDS (from localhost)
curl -sk "https://localhost:9003/" -d "novel=1&pwd=<PASSWORD>&mod=1&json=Y" | jq .
```

### 6. Verify Genesis Block Details

Check the genesis block info from systemd logs:
```bash
journalctl -u minima --no-hostname | grep -o 'block.*"1"' | head -1
# Shows: block:1, chainid:0x00, total:1000000000, timestamp

# Extract total supply
journalctl -u minima --no-hostname | grep -o '"total":"[0-9]*"' | head -1
# Shows: "total":"1000000000"

# Check first address
journalctl -u minima --no-hostname | grep -o '"miniaddress":"[^"]*"' | head -2
```

### 7. Minima Token API Server

The Minima Token API is a **FastAPI** web server (`/root/minima-api/server.py`) that proxies commands to Minima MDS (port 9003).

**Architecture:**
```
Flutter App → privseai:8766 (FastAPI) → p2p:9003 (Minima MDS) → Minima Node
```

**Key points:**
- Runs on port 8766
- Connects to Minima MDS at `<MINIMA_HOST>:9003`
- Uses MDS password for authentication
- Handles SSL self-signed certs (ssl.CERT_NONE)

**Endpoints:**
- `GET /api/info` — node info via MDS long-poll
- `GET /api/balance` — wallet balance
- `GET /api/address` — get Minima address
- `POST /api/token/create` — create new tokens (`name`, `amount`, `decimals`)
- `POST /api/token/send` — send tokens (`tokenid`, `amount`, `address`)

**Start the API server:**
```bash
cd /root/minima-api && python3 server.py
```

**MDS API commands for Minima (raw):**
- `balance` — check balance
- `address` — get address
- `tokencreate name:X amount:Y` — create token
- `send tokenid:X address:Y amount:Z` — send token

**Test endpoints:**
```bash
# Node info
curl http://127.0.0.1:8766/api/info

# Balance
curl http://127.0.0.1:8766/api/balance

# Address
curl http://127.0.0.1:8766/api/address

# Create token (default: LBTT, 1,000,000)
curl -X POST http://127.0.0.1:8766/api/token/create \
  -H "Content-Type: application/json" \
  -d '{"name":"LBTT","amount":1000000,"decimals":0}'

# Send token
curl -X POST http://127.0.0.1:8766/api/token/send \
  -H "Content-Type: application/json" \
  -d '{"tokenid":"0x00...","amount":100,"address":"0x..."}'
```

### 8. Send Commands via SSH + tmux (No RPC Fallback)

When RPC/MDS are unavailable (common in daemon-only setups), interact with Minima via SSH + tmux:

```bash
# On the server running Minima:
# Create tmux session (one-time)
tmux new-session -d -s minima

# Or find existing: tmux has-session -t minima

# Send command
tmux send-keys -t minima 'balance' Enter

# Wait for response
sleep 2

# Capture output (last 30 lines)
tmux capture-pane -t minima -p -S -30

# Remotely (from another server):
sshpass -p '<PASSWORD>' ssh -o StrictHostKeyChecking=no root@<HOST> "
  tmux send-keys -t minima '$CMD' Enter
  sleep 2
  tmux capture-pane -t minima -p -S -30
"
```

**Common Minima CLI commands via tmux:**
| Command | Purpose |
|---------|---------|
| `balance` | Show all token balances |
| `address` | Show current address |
| `newaddress` | Generate new address |
| `tokenlist` | List all tokens on chain |
| `tokencreate name:TOKEN amount:1000000` | Create new token |
| `send <address> <amount> <tokenname>` | Send tokens (when RPC is down) |
| `check` | Node status / health check |
| `help` | List all commands |

> **Important**: The `send` command format differs by interface:
> - **RPC/HTTP API**: `send tokenid:<ID> address:<ADDR> amount:<AMT>`
> - **Console/tmux**: `send <ADDR> <AMT> <TOKEN_NAME>` (positional args)

### 9. PM2 OpenClaw Gateway Management

```bash
# List all PM2 processes
pm2 list

# Restart OpenClaw gateway
pm2 restart openclaw-gateway

# View logs
pm2 logs openclaw-gateway
```

## Cloudflare + Email Setup with Minima

### 11. PHP/Laravel RPC Integration (Port 9005)

MDS (port 9003) 대신 직접 RPC(port 9005)를 호출하는 방법. HTTP Basic Auth로 인증하며, Laravel `Http` 파사드로 간단히 연동 가능.

**핵심 코드:**
```php
$response = Http::withOptions(['verify' => false])
    ->withBasicAuth($password, '')
    ->post('https://172.20.0.1:9005/send', [
        'address' => $to, 'amount' => $amount, 'tokenid' => $tokenId
    ]);
```

자세한 내용은 `references/php-rpc-integration.md` 참고.

### 12. DADA Video Reward System (Loops Integration)

시청 보상을 DADA AI 토큰으로 지급하는 시스템. Laravel + Vue (Loops) 앱에 내장되어 Minima RPC로 직접 통신.

**아키텍처:**
```
Loops Vue (VideoPlayer)
    ↓ POST /api/v1/rewards/watch/{start,update,end}
Loops Laravel (RewardController)
    ↓ DadaRewardService
    ├─→ DB (dada_rewards 테이블) — recorded 모드
    └─→ MinimaRpcService → Minima RPC 9005 — paid 모드 (wallet 있을 때)
```

**파일 구조:**
| 파일 | 설명 |
|------|------|
| `config/minima.php` | RPC host/port/password + DADA tokenid + reward rate |
| `app/Services/MinimaRpcService.php` | `sendDada()`, `getBalance()`, `getDadaBalance()`, `sendCommand()` |
| `app/Services/DadaRewardService.php` | 세션 관리(cache), 보상 계산, DB 기록, daily limit 체크 |
| `app/Http/Controllers/Api/RewardController.php` | 6개 API 엔드포인트 |
| `app/Models/DadaReward.php` | profile_id, video_id, watched_seconds, reward_amount, wallet_address, txpowid, status |
| `database/migrations/*_create_dada_rewards_table.php` | `dada_rewards` 테이블 마이그레이션 |
| `resources/js/composables/useVideoRewards.js` | Vue 컴포저블 — 15초 주기 세션 업데이트 |
| `resources/js/components/Feed/DadaRewardBadge.vue` | 영상 위 ◆ DADA/s 뱃지 |

**보상 설계:**
- 1초당 10 DADA AI (config: `DADA_REWARD_PER_SECOND`)
- 최소 30초 시청 필요 (config: `DADA_MIN_WATCH_SECONDS`)
- 세션당 최대 100,000 DADA (config: `DADA_MAX_PER_SESSION`)
- 일일 최대 1,000 DADA (config: `DADA_DAILY_MAX`)
- Wallet 주소 입력 시 Minima RPC로 실제 토큰 전송
- Wallet 미입력 시 DB에만 기록 (recorded 모드)

**API 엔드포인트:**
```
GET  /api/v1/rewards/health         — 시스템 상태
POST /api/v1/rewards/watch/start    — 세션 시작 (video_id, video_title)
POST /api/v1/rewards/watch/update   — 진행 업데이트 (session_key, watched_seconds)
POST /api/v1/rewards/watch/end      — 종료 + 보상 (wallet_address optional)
GET  /api/v1/rewards/history        — 내 보상 내역
GET  /api/v1/rewards/status         — 오늘 누적 + 남은 한도
```

**인젝션 포인트:**
- `VideoPlayer.vue` (Clappr): `player.on('play')` → `rewardStartWatching()`, `player.on('pause')` → `rewardStopWatching()`
- `VideoPlayerTracking.vue` (video.js): 동일 패턴
- DadaRewardBadge는 영상 좌측 상단에 표시

자세한 구현은 `references/loops-reward-integration.md` 참고.

When setting up email routing for domains on Cloudflare:
- **DNS API Token** (starts with `cfut_`) — DNS:Edit only, **cannot** do Email Routing
- **Global API Key** (hex string) — required for Email Routing API changes
- Store both in memory/update_dns.py for reference

## Integration Status: Minima ↔ Loops (DADA Video Rewards)

**Minima blockchain — DADA AI video reward system is now FULLY integrated into Loops.**

### Component Status

| Component | Status | Location |
|-----------|--------|----------|
| Minima blockchain node | ✅ Running (systemd) | port 19001, `/root/minima-data` |
| Minima RPC (port 9005) | ✅ Accessible | `185.55.240.110:9005` |
| MinimaRpcService (Laravel) | ✅ Injected | `loops-fork/app/Services/MinimaRpcService.php` |
| DadaRewardService (Laravel) | ✅ Injected | `loops-fork/app/Services/DadaRewardService.php` |
| RewardController (Laravel) | ✅ Injected | `loops-fork/app/Http/Controllers/Api/RewardController.php` |
| useVideoRewards.js (Vue) | ✅ Injected | `loops-fork/resources/js/composables/useVideoRewards.js` |
| DadaRewardBadge.vue (Vue) | ✅ Injected | `loops-fork/resources/js/components/Feed/DadaRewardBadge.vue` |
| VideoPlayer injection (Clappr) | ✅ Injected | `VideoPlayer.vue` play/pause hooks |
| VideoPlayer injection (video.js) | ✅ Injected | `VideoPlayerTracking.vue` play/pause hooks |
| dada_rewards DB table | ✅ Migration ready | `database/migrations/*_create_dada_rewards_table.php` |
| DADA AI Token on Minima | ✅ Created | `0x9A9A8FCCA41541FF5678EBF1648736E8E58CFCFC120A33006DAB7A233DCB7D0F` |

### Two-Mode Reward Flow

1. **Recorded mode** (no wallet) — rewards tracked in DB only, no blockchain interaction
2. **Paid mode** (with wallet) — MinimaRpcService sends actual DADA AI tokens via RPC 9005

### Known Issue: Docker Build

The `serversideup/php:8.4-fpm-nginx` base image uses `$NGINX_FASTCGI_BUFFERS` variable in its nginx template. The default value is `8 8k` (correct). The Loops `.env` file may override this to `88k` (invalid). Check `.env` first before modifying nginx templates or Dockerfile.

```
# WRONG in .env → nginx fails with "invalid number of arguments"
NGINX_FASTCGI_BUFFERS=88k

# CORRECT
NGINX_FASTCGI_BUFFERS=8 8k
```

**Key insight**: The error log mentions `/etc/nginx/site-opts.d/http.conf:45` but that's the runtime-rendered result. The template is at `site-opts.d/http.conf.template`. The variable override comes from `.env` → container env → nginx config processor. Fix the `.env`, not the Dockerfile. To apply to a running container: `sed -i 's/NGINX_FASTCGI_BUFFERS=88k/NGINX_FASTCGI_BUFFERS=8 8k/' .env && docker compose up -d loops`.

- **MDS port 9003 uses HTTPS with self-signed cert** — always use `CERT_NONE` / `verify_mode = ssl.CERT_NONE` in Python clients, or `-k` in curl
- **MDS long-poll never returns empty** — the API returns JSON events as newline-delimited stream; parse line-by-line, not as a single JSON object
- **Forgot genesis flag on first run** — if you start without `-genesis` on a fresh data directory, the node won't initialize. Delete `/root/minima-data` and restart with `-genesis`
- **MDS password used in URL params** — the password is sent as `pwd=` form parameter in POST body to `/` endpoint (not `/mds/`)
- **Token creation is one-way** — once created, token details (name, amount) are on-chain and immutable
- **Java memory** — Minima Java process can use 500MB-4GB RAM; monitor with `ps aux | grep java`
- **"What is the fork?"** — the fork IS the private testnet with genesis. If asked, check server's `systemctl status minima` and `ps aux | grep minima` to see the `-genesis` flag. Do NOT search GitHub for a code fork unless server evidence suggests one exists
- **MDS long-poll on remote host** — MDS connection is slow (15s timeout default). Use `timeout` or short polling for health checks
- **Same token name, multiple token IDs** — `tokencreate` can be called multiple times with the same name, creating different token IDs. Always check `tokenid` when sending, not just the name. The `balance` response shows the full hex token ID for each entry
- **send command format differs by interface** — RPC/HTTP API uses key=value params (`send tokenid:X address:Y amount:Z`), console/tmux uses positional args (`send <ADDR> <AMT> <NAME>`). Using the wrong format silently fails

## References

- [Minima GitHub](https://github.com/minima-global/Minima)
- [Minima MDS Documentation](https://docs.minima.global)
- `references/token-api-server.md` — FastAPI proxy setup for Minima MDS
- `references/dada-token-on-minima.md` — DADA_AI token details, addresses, reward integration
- `references/loops-reward-integration.md` — Full video watch-to-earn integration with Laravel+Vue (Loops)

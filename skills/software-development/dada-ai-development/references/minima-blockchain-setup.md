# Minima Blockchain Private Testnet Setup

> Created: 2026-05-22 — Servers: privseai (185.55.243.225) + p2p (185.55.240.110)

## Overview

Minima is a Java-based blockchain protocol. Two servers run identical private testnets using the `-genesis` flag, creating a fresh fork of the Minima chain with a new genesis block.

## Server Deployment

| # | Host | IP | Minima Status | Data Dir |
|---|------|-----|--------------|----------|
| 1 | privseai | 185.55.243.225 | ✅ Running | `/root/minima-data` |
| 2 | p2p | 185.55.240.110 | ✅ Running | `/root/minima-data` |
| 3 | (empty) | — | ❌ Not installed | — |

## Running Process

```bash
/usr/bin/java -jar /root/Minima/jar/minima.jar \
  -data /root/minima-data \
  -test \              # Private testnet mode
  -nop2p \             # No mainnet P2P connections
  -genesis \           # Create fresh genesis block (THE FORK)
  -mdsenable \         # Enable MDS API
  -mdspassword privseaipwd \
  -daemon
```

## Systemd Service

File: `/etc/systemd/system/minima.service`

```ini
[Unit]
Description=Minima Blockchain Node (Private Testnet)
After=network.target

[Service]
Type=simple
User=root
ExecStart=/usr/bin/java -jar /root/Minima/jar/minima.jar \
  -data /root/minima-data -test -nop2p -genesis \
  -mdsenable -mdspassword privseaipwd -daemon
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

```bash
systemctl enable minima
systemctl start minima
systemctl status minima
```

## Genesis Block Info

Generated: **Fri May 22 09:44:00 UTC 2026**

| Field | Value |
|-------|-------|
| Block # | 1 |
| Chain ID | `0x00` |
| Total Supply | **1,000,000,000** (10억) |
| Input Coin ID | `0x5350415254414355534C4F5645534D494E494D41` ("SPARTACUSLOVESMINIMA") |
| Genesis Address | `MxG082Z5AW0TACM86D3R2WT4Z1PKJKYGWRKDGM2DU30RB43EAVA8HBQURHCQE9V` |
| Recipient Address | `MxG087CQWRJKYD7N94T4B6NV67SG297628G8VWJ85UV0188BZE2V0FEU60E30EY` |
| Nonce | 256 |
| Magic | Block size: 65536, Max TX: 256, Min work: `0x068D...` |

## Network Ports

| Port | Protocol | Purpose |
|------|----------|---------|
| 9001 | TCP | P2P (disabled with `-nop2p`) |
| 9003 | HTTPS | MDS (MiniDAPP Server) API |

## MDS Connection

```bash
# Long-poll MDS
curl -sk 'https://185.55.240.110:9003/' \
  --data 'novel=1&pwd=privseaipwd&mod=1&json=Y'

# Send command
curl -sk 'https://185.55.240.110:9003/mds/' \
  --data-urlencode 'command=balance'

curl -sk 'https://185.55.240.110:9003/mds/' \
  --data-urlencode 'command=address'
```

## Credentials

- **MDS Password**: `privseaipwd`
- **Minima JAR**: `/root/Minima/jar/minima.jar` (Git: `github.com/minima-global/Minima`, branch master, commit `74a1805`)
- **Config**: `/root/minima-conf.yaml`
- **Token API**: `/root/minima-api/server.py` (port 8766)

## Token API Server

File: `/root/minima-api/server.py`

FastAPI-based REST API that relays commands to Minima MDS:

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/` | GET | Service info + available endpoints |
| `/api/info` | GET | Minima node info (long-poll) |
| `/api/balance` | GET | Wallet balance |
| `/api/address` | GET | Wallet address |
| `/api/token/create` | POST | Create new token (name, amount) |
| `/api/token/send` | POST | Send token (tokenid, amount, address) |

Default token params: name=`LBTT`, amount=1,000,000

### Token Creation

```bash
curl -X POST http://127.0.0.1:8766/api/token/create \
  -H 'Content-Type: application/json' \
  -d '{"name": "MYCOIN", "amount": 1000000}'

# Or direct MDS command:
curl -sk 'https://185.55.240.110:9003/mds/' \
  --data-urlencode 'command=tokencreate name:MYCOIN amount:1000000'
```

## Source Code

```bash
# Minima source is at /root/Minima/
cd /root/Minima
git remote -v
# → origin  https://github.com/minima-global/Minima.git

# No modifications made to source code — "fork" is runtime only
# via -test -genesis flags creating a new genesis chain
```

## Fork vs. Clone

The Minima code is **unmodified** from the upstream repo. The "fork" is:
- **Runtime fork**: Minima with `-test -genesis` creates a brand-new blockchain
- **Private network**: `-nop2p` prevents connecting to mainnet
- **Independent genesis**: Fresh genesis block with 10亿 coins, independent transaction history

This is NOT a GitHub fork — it's a blockchain-level fork achieved via runtime flags.

## Related

- Loops Token API connects to Minima for reward token minting
- Flutter app can call Token API for in-app rewards
- For custom Minima code modifications, consider GitHub forking minima-global/Minima

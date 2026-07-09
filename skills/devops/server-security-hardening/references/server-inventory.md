# Server Inventory — privseai Infrastructure

## Network Topology

```
privseai (185.55.243.225:2222 / 100.92.78.41)
├── Tailscale: privseai
├── OS: Ubuntu, runs PM2 + Docker
├── Services: DADA-AI server, Hermes Agent, OpenClaude, OpenClaw, Caddy
├── Docker: rustfs, loops-app/db/redis, synapse, livekit, beszel, etc.
└── SSH: opencode-bot, macbook-user, test@kommau, korau@windows

p2p / 110server (185.55.240.110:2222 / 100.116.169.93)
├── Tailscale: p2p
├── Services: Loops Docker, Matrix Synapse, Whisper.cpp
└── SSH: opencode-bot, test@kommau, korau@windows, root@privseai

vps-6fc99282 (15.204.211.233:2222 / 100.87.68.4)
├── Tailscale: vps-6fc99282
└── SSH: opencode-bot, macbook-user, root@privseai, test@kommau, korau@windows
```

## SSH Key Inventory

| Key Name | Type | Fingerprint | Servers |
|----------|------|-------------|---------|
| `opencode-bot` | ed25519 | SHA256:6qLkWG0ICTpyqsnUmQ9a8RUaXAHhkyrIVDlRSwwpt8Y | privseai, p2p, vps |
| `test@kommau` | RSA-4096 | — | privseai, p2p, vps |
| `korau@windows` | ed25519 | — | privseai, p2p, vps |
| `macbook-user` | ed25519 | SHA256:...FNov9ZcgJ/o4vDsFJR6YRXShac63sdZJ33CWgHV//b | privseai, p2p, vps |
| `root@privseai` | ed25519 | — | p2p, vps |
| `opencode-mac` | ed25519 | SHA256:...NpgVB3hlBEKzFeAvB7MzHGY6noAv+qkEsB1/VMrsSRT | privseai, p2p, vps |

## Security Settings

| Server | SSH Port | PasswordAuth | Permitted IPs | Key-Only |
|--------|----------|-------------|--------------|----------|
| privseai | 2222 ❌22 | no | Anywhere (UFW) | ✅ |
| p2p | 2222 ❌22 | no | Tailscale + public | ✅ |
| vps | 2222 | no | — | ✅ |

## Blocked Hosts

| IP | Reason | Direction |
|----|--------|-----------|
| 185.55.243.220 | Third-party mail server (biels03.bielsconsultancy.co.uk) | IN + OUT blocked |

## Tailscale Network

| Node | Tailscale IP | Owner |
|------|-------------|-------|
| privseai | 100.92.78.41 | buldak747@ |
| p2p | 100.116.169.93 | buldak747@ |
| kommau (Windows) | 100.83.188.5 | buldak747@ |
| vps-6fc99282 | 100.87.68.4 | buldak747@ |

## Key Generation History

- `opencode-bot` — Hermes agent's own key (auto-generated)
- `/tmp/macbook_ssh_key` — Generated for user's Mac, delivered via MEDIA, cleaned from /tmp
- `opencode-mac` — User-generated key from Mac, manually added

# PM2 Process Management (privseai server)

The DADA-AI server (`dada-ai-server`) on port 8000 is managed by **PM2 v6**, not systemd.

## PM2 Process List

| ID | Name | Port | Restarts | Status |
|----|------|------|----------|--------|
| 4 | `dada-ai-server` | 8000 | varied | online |
| 2 | `openclaw-gateway` | - | 0 | online |
| 3 | `opencode-server` | - | 0 | online |
| 1 | `opencode-telegram-bot` | - | 0 | stopped |

## Useful Commands

```bash
pm2 list                           # Show all processes
pm2 logs dada-ai-server            # Tail logs
pm2 logs dada-ai-server --lines 30 # Last 30 lines
pm2 restart dada-ai-server         # Graceful restart (picks up new code)
pm2 stop dada-ai-server            # Stop
pm2 start dada-ai-server           # Start
pm2 show 4                         # Details of process ID 4
```

## Other Services (systemd)

| Service | Port | Description |
|---------|:----:|-------------|
| `dada-reward-api.service` | 8766 | Minima reward API (systemd managed) |
| `apache2.service` | 8080 | Apache HTTP |
| `matrix-bot.service` | - | Matrix wallet bot |
| `teamchat.service` | - | Team chat API |

## Quick Detection
To confirm which manager controls a port:
```bash
# Check if PM2 manages it
pm2 list | grep <port_or_service>

# Check systemd
systemctl list-units --type=service --state=running | grep <service>
```

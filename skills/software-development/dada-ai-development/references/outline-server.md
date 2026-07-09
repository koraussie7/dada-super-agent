# Outline Server (VPN)

Outline Server is a Shadowsocks-based VPN (by Jigsaw/Google) running via Docker on privseai.

## Connection Info

| Field | Value |
|-------|-------|
| **Host** | 185.55.243.225 |
| **Management Port** | 21170 (TCP) |
| **Access Key Port** | 53892 (TCP+UDP) |
| **Docker Container** | `shadowbox` |

## Installation

```bash
sudo bash -c "$(wget -qO- https://raw.githubusercontent.com/OutlineFoundation/outline-apps/master/server_manager/install_scripts/install_server.sh)"
```

The script auto-installs Docker if missing, generates TLS certs, and configures a random management port.

## Management

Use **Outline Manager** app (https://www.getoutline.org/get-started/#step-1):

1. Add Server → paste `apiUrl` JSON from install output
2. Create access keys → share with users
3. Set data limits per key if needed

## API

```bash
# List keys
curl --insecure $API_URL/access-keys/

# Create new key
curl --insecure -X POST $API_URL/access-keys

# Get apiUrl
grep "apiUrl" /opt/outline/access.txt
```

## Firewall

Open these ports in the cloud provider:
- `21170` TCP (management)
- `53892` TCP+UDP (Shadowsocks access)

## Docker Status

```bash
docker ps --filter name=shadowbox
```

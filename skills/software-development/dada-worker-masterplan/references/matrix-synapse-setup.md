# Matrix Synapse Docker Setup

## Installation (110서버)

```bash
mkdir -p /root/matrix && cd /root/matrix

# docker-compose.yml
cat > docker-compose.yml << 'EOF'
version: '3.8'
services:
  synapse:
    image: matrixdotorg/synapse:latest
    container_name: matrix-synapse
    ports:
      - "8008:8008"
    volumes:
      - ./data:/data
    environment:
      - SYNAPSE_SERVER_NAME=matrix.dada.privseai.com
      - SYNAPSE_REPORT_STATS=yes
    restart: unless-stopped
EOF

# Generate config
docker compose run --rm synapse generate

# Fix signing key ownership (container UID 991)
chown -R 991:991 /root/matrix/data/

# Enable registration (dev mode)
sed -i 's/enable_registration: false/enable_registration: true/' data/homeserver.yaml
echo "enable_registration_without_verification: true" >> data/homeserver.yaml
echo "allow_guest_access: true" >> data/homeserver.yaml

# Start
docker compose up -d
```

## Admin 계정 생성

```bash
# Register admin user
docker exec -it matrix-synapse register_new_matrix_user http://localhost:8008 \
  -c /data/homeserver.yaml -u admin -p DadaMatrix2026! --admin
```

## Caddy Reverse Proxy (225서버)

```caddy
matrix.dada.privseai.com {
    reverse_proxy 185.55.240.110:8008
}
# TLS는 tls 지시어 생략 → Caddy auto-HTTPS (Let's Encrypt)
```

## Cloudflare DNS
- Type: A record
- Name: matrix.dada.privseai.com
- Content: 185.55.243.225 (225서버 IP — Caddy가 여기서 실행)
- Proxy: DNS-only (grey cloud) for dev
- TTL: 120

## 방화벽 (110서버 UFW)
```bash
ufw allow 8008/tcp
```

## 확인
```bash
curl -s http://localhost:8008/_matrix/static/  # "Synapse is running"
curl -s -X POST -d '{"user":"admin","password":"DadaMatrix2026!","type":"m.login.password"}' \
  http://localhost:8008/_matrix/client/v3/login
```

## nio Bot Callback Pattern (matrix-nio 0.25.2)
```python
# CORRECT: callback receives (room, event)
async def message_callback(room, event):
    # NOT: (event) alone — that causes "takes 1 positional argument but 2 were given"
    # NOT: (room: MatrixRoom, event: RoomMessageText) — type hints OK but keep 2 params
    
# Registration:
client.add_event_callback(message_callback, RoomMessageText)
```

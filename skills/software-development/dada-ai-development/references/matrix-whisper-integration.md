# DADA-AI Matrix + Whisper Integration

## Matrix Synapse (110 Server)

- **URL**: https://matrix.dada.privseai.com
- **Backend**: `185.55.240.110:8008` (Docker container)
- **Container**: `matrix-synapse` at `/root/matrix/` on 110 server
- **Admin user**: `@admin:matrix.dada.privseai.com` / `DadaMatrix2026!`
- **Registration**: Enabled for development (`enable_registration: true`, `enable_registration_without_verification: true`)
- **Federation**: Enabled (`x_forwarded: true` for Caddy proxy)
- **Data**: SQLite at `/root/matrix/data/`
- **Caddy**: reverse_proxy on 225 to `185.55.240.110:8008`, auto-HTTPS via Let's Encrypt

### Docker Compose
Located at `/root/matrix/docker-compose.yml`:
```yaml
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
```

### Useful Commands
```bash
# Check container status
ssh root@185.55.240.110 "docker ps | grep matrix"

# View logs
ssh root@185.55.240.110 "docker logs matrix-synapse --tail 50"

# Create new user
ssh root@185.55.240.110 "docker exec -i matrix-synapse register_new_matrix_user http://localhost:8008 -c /data/homeserver.yaml -u <user> -p <pass> --admin"

# Restart
ssh root@185.55.240.110 "cd /root/matrix && docker compose restart"

# Login test
curl -s -X POST -d '{"user":"admin","password":"DadaMatrix2026!","type":"m.login.password"}' \
  https://matrix.dada.privseai.com/_matrix/client/v3/login
```

## Whisper.cpp STT (110 Server)

- **URL**: https://stt.dada.privseai.com
- **Backend**: `185.55.240.110:8090` (Python FastAPI)
- **Source**: `/root/whisper.cpp/` (git cloned from ggerganov/whisper.cpp)
- **Server**: `/root/whisper-server/server.py` (FastAPI, uvicorn)
- **Model**: `ggml-tiny.bin` (~74MB) at `/root/whisper.cpp/models/`
- **Build**: cmake + make, AVX2/AVX512 accelerated, CPU-only (no GPU)

### Build Commands
```bash
ssh root@185.55.240.110
cd /root/whisper.cpp
cmake -B build
cmake --build build --config Release -j4
bash models/download-ggml-model.sh tiny
```

### Test
```bash
# CLI test
ssh root@185.55.240.110 "/root/whisper.cpp/build/bin/whisper-cli -m /root/whisper.cpp/models/ggml-tiny.bin -f /root/whisper.cpp/samples/jfk.wav"

# API test (via 110 directly)
ssh root@185.55.240.110 "curl -s -X POST -F 'file=@/root/whisper.cpp/samples/jfk.wav' http://localhost:8090/stt"

# API test (via Caddy)
curl -s -X POST -F 'file=@/path/to/audio.wav' https://stt.dada.privseai.com/stt

# Health check
curl -s https://stt.dada.privseai.com/health
```

### STT Server Status
```bash
# Check process
ssh root@185.55.240.110 "ps aux | grep server.py | grep -v grep"

# Check log
ssh root@185.55.240.110 "tail -20 /root/whisper-server/server.log"
```

### Server Code
Located at `/root/whisper-server/server.py`:
- FastAPI app with `POST /stt` endpoint (accepts audio files, runs whisper-cli, returns JSON)
- `GET /health` endpoint
- Runs with uvicorn on 0.0.0.0:8090

### Caddy Config
(On 225 server, in `/etc/caddy/Caddyfile`)
```caddyfile
matrix.dada.privseai.com {
    reverse_proxy 185.55.240.110:8008
}
stt.dada.privseai.com {
    reverse_proxy 185.55.240.110:8090
}
```
No `tls` directive = Caddy auto-HTTPS via Let's Encrypt.

## Flutter Build Pipeline (110 Server)

Flutter SDK 3.41.9 installed at `/opt/flutter/bin/flutter` on 110 server.
Build workflow (automated via `dada-worker-5-flutter-build` cron job every 30m):

```bash
# 1. Sync source from 225 to 110
rsync -avz --delete /root/liberty-reach/flutter_app/ root@185.55.240.110:/root/liberty-reach/flutter_app/

# 2. Build on 110
ssh root@185.55.240.110 "export PATH=/opt/flutter/bin:\$PATH && cd /root/liberty-reach/flutter_app && flutter build web --release"

# 3. Sync build back to 225
rsync -avz --delete root@185.55.240.110:/root/liberty-reach/flutter_app/build/web/ /var/www/privseai/build/web/

# 4. Tag version
echo "$(date +%Y%m%d_%H%M)" > /var/www/privseai/build/web/version.txt
```

## Infrastructure Setup Steps

When replicating this setup:

1. **SSH key**: Generate on 225, copy to 110 and VPS3
2. **Firewall**: Open necessary ports on 110 (`ufw allow 8008 8090`)
3. **Caddy**: Add subdomain blocks at `/etc/caddy/Caddyfile`, reload
4. **Cloudflare DNS**: Create A records pointing to 225 IP
5. **Services**: Docker compose up (Matrix) / uvicorn (Whisper)
6. **Verify**: curl endpoints through Caddy HTTPS

# RustFS + Loops S3 Integration

RustFS를 Loops (Laravel) 앱의 S3-compatible storage 백엔드로 구성하는 패턴.
**rclone mount (FUSE)** 방식과 **직접 AWS SDK** 방식 두 가지를 제공한다.

---

## 🥇 Recommended: Rclone Mount (Zero-Downtime, No Code Changes)

`rclone mount`로 RustFS S3 버킷을 Loops의 `storage/` 디렉토리에 직접 마운트하는 방식.
앱은 `FILESYSTEM_DISK=local`을 그대로 사용하며, S3 전환을 전혀 인지하지 못한다.

### 장점

| 항목 | 설명 |
|------|------|
| ✅ **코드 변경 0** | Laravel AWS SDK 불필요, `FILESYSTEM_DISK=local` 유지 |
| ✅ **기존 파일 보존** | 마운트 전에 rclone sync로 기존 파일 자동 이전 |
| ✅ **제로 다운타임** | sync는 앱 실행 중에 가능 |
| ✅ **VFS 캐싱** | 자주 쓰는 파일은 로컬 캐시에서 빠르게 serving |
| ✅ **S3 독립성** | RustFS/MinIO/Cloudflare R2 모두 교체 가능 |

### 아키텍처

```
225 서버                        110 서버 (Loops)
┌──────────────┐              ┌──────────────────────────────┐
│ RustFS:9000  │◄───S3 API───│ rclone mount (FUSE)           │
│  /data/      │              │  /root/loops/storage/         │
│  rustfs/     │              │    ├── app/public/videos/     │
└──────────────┘              │    ├── app/public/avatars/    │
                              │    └── ...                    │
                              │                               │
                              │ Laravel App (Docker)          │
                              │  FILESYSTEM_DISK=local (유지)  │
                              │  Volume: ./storage → /var/www │
                              │         /html/storage         │
                              └──────────────────────────────┘
```

### Step-by-Step

#### 1. Install rclone on client server

```bash
# Debian/Ubuntu
apt install -y rclone

# Or latest from official script
curl -s https://rclone.org/install.sh | bash
```

#### 2. Configure rclone remote

```bash
mkdir -p /root/.config/rclone
cat >> /root/.config/rclone/rclone.conf << 'EOF'
[rustfs]
type = s3
provider = Other
access_key_id = <service-access-key>
secret_access_key = <service-secret-key>
region = us-east-1
endpoint = http://<RUSTFS_IP>:9000
acl = private
EOF

# Verify connectivity
rclone ls rustfs:<bucket>
```

#### 3. Create dedicated service account (optional but recommended)

225 서버에서 실행:
```bash
mc admin user svcacct add rustfs <root-user> \
  --access-key <key> --secret-key <secret>
```

#### 4. Initial sync: copy existing files to S3

```bash
# Before mounting — app keeps running, existing files copied
rclone sync --progress /root/loops/storage rustfs:loops/
```

#### 5. Stop app, mount, restart

```bash
# Stop container
cd /root/loops && docker compose stop loops -t 30

# Backup original storage
mv /root/loops/storage /root/loops/storage.bak
mkdir -p /root/loops/storage

# Mount RustFS bucket at storage path
rclone mount rustfs:loops /root/loops/storage \
  --daemon \
  --vfs-cache-mode=writes \
  --allow-other \
  --attr-timeout=5s \
  --dir-cache-time=60s \
  --vfs-read-chunk-size=1M \
  --vfs-read-chunk-size-limit=16M \
  --uid=33 --gid=33

# Verify mount
mount | grep rclone
ls /root/loops/storage/app/public/  # Files should be visible

# Start container
docker compose up -d loops
```

#### 6. Systemd auto-mount (survives reboot)

```bash
cat > /etc/systemd/system/rclone-loops.service << 'EOF'
[Unit]
Description=Rclone mount for Loops S3 storage (RustFS)
After=network-online.target docker.service
Wants=network-online.target

[Service]
Type=forking
User=root
ExecStart=/usr/bin/rclone mount rustfs:loops /root/loops/storage \
  --vfs-cache-mode=writes --allow-other \
  --attr-timeout=5s --dir-cache-time=60s \
  --vfs-read-chunk-size=1M --vfs-read-chunk-size-limit=16M \
  --uid=33 --gid=33
ExecStop=/bin/fusermount -u /root/loops/storage
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
EOF

systemctl daemon-reload
systemctl enable rclone-loops.service
```

#### 7. Verify end-to-end

```bash
# From 225 (RustFS): check objects
mc ls rustfs/loops/ | head -5

# From 110 (mount): check visibility
ls /root/loops/storage/app/public/videos/ | head -5

# From 110 (app): check HTTP
curl -s -o /dev/null -w "%{http_code}" http://localhost:8080/  # → 200

# From 110 (inside container): S3 write test
docker compose exec -T loops php artisan tinker --execute="echo Storage::disk('local')->put('test.txt', 'OK');"
# → 1 (success)
```

### Rclone VFS Cache Settings Explained

| Flag | Value | Description |
|------|-------|-------------|
| `--vfs-cache-mode` | `writes` | Cache writes locally first, upload async. Read-heavy workloads: `full` (caches reads too). |
| `--attr-timeout` | `5s` | How long to cache file metadata. Higher = fewer S3 requests but slower update propagation. |
| `--dir-cache-time` | `60s` | How long to cache directory listings. |
| `--vfs-read-chunk-size` | `1M` | Per-file read-ahead chunk size. Increase to 4-8M for video streaming. |
| `--vfs-read-chunk-size-limit` | `16M` | Max read-ahead per file. |
| `--uid/--gid` | `33:33` | Map files to www-data user (UID/GID 33) so the web server/php can write. |

### Pitfalls

- **Docker restart doesn't reload .env:** `docker compose restart` keeps the old container's env. `docker compose up -d --force-recreate` (or `--force-recreate`) must be used to pick up .env changes.
- **Docker compose service name != container name:** Container might be `loops-app` but docker-compose service is just `loops`. Check with `docker compose ps --services`.
- **Old rclone version:** Ubuntu apt may install v1.53 (2022). Always run `curl -s https://rclone.org/install.sh | bash` for the latest.
- **Minima uses port 9001** — RustFS console must be mapped to a different port (e.g., 9002). No conflict with S3 API on 9000.
- **Disk `mke2fs` kernel lock after hot-plug** — If `mke2fs -t ext4 /dev/vdb1` says "in use by the system", the disk was hot-plugged and the kernel cached the partition table. See `linux-storage-diagnostics` → "KVM 핫 플러그 디스크" pitfall for resolution.

---

## 🥈 Alternative: Direct AWS SDK (FILESYSTEM_DISK=s3)

RustFS를 Loops (Laravel) 앱이 **AWS SDK로 직접 호출**하는 방식.
앱 설정만 바꾸면 되지만, 기존 로컬 파일이 안 보이는 문제가 있음.

### Overview

```
225 서버 (프랑크푸르트)        110 서버 (Loops)
┌──────────────────────┐    ┌────────────────────┐
│  RustFS (Docker)     │    │  Loops Laravel App │
│  :9000 (S3 API)      │◄───┤  (AWS SDK)         │
│  :9001 (Console)     │    │                     │
│  ┌────────────────┐  │    │  .env:             │
│  │ /dev/vdb 1TB   │  │    │  AWS_ENDPOINT=http:│
│  │ /data/rustfs   │  │    │  //225:9000        │
│  └────────────────┘  │    │  AWS_BUCKET=loops  │
└──────────────────────┘    └────────────────────┘
```

### Step 1: RustFS Docker Deployment (on 225)

```bash
# Create directories (UID 10001 = rustfs container user)
mkdir -p /data/rustfs /data/rustfs-logs
chown -R 10001:10001 /data/rustfs /data/rustfs-logs

# Run container
docker run -d --name rustfs \
  --restart unless-stopped \
  -p 9000:9000 -p 9001:9001 \
  -v /data/rustfs:/data \
  -v /data/rustfs-logs:/logs \
  -e RUSTFS_ROOT_USER=loops \
  -e RUSTFS_ROOT_PASSWORD=<secure-password> \
  rustfs/rustfs:latest
```

### Container resource limits (recommended for shared server):
```yaml
# In docker-compose.yml or docker run
--memory=2g --cpus=2
```

### Verification:
```bash
curl -s http://localhost:9000/minio/health/live
# → {"status": "ok"}
```

## Step 2: Create Bucket via Console or mc

```bash
# Install mc client
curl -sL https://dl.min.io/client/mc/release/linux-amd64/mc -o /usr/local/bin/mc
chmod +x /usr/local/bin/mc

# Configure and create bucket
mc alias set rustfs http://localhost:9000 loops <password>
mc mb rustfs/loops
```

## Step 3: Loops .env Configuration (on 110 or in docker-compose env)

```env
# S3 기본 설정
FILESYSTEM_DISK=s3
AWS_ACCESS_KEY_ID=loops
AWS_SECRET_ACCESS_KEY=<password>
AWS_DEFAULT_REGION=us-east-1
AWS_BUCKET=loops
AWS_ENDPOINT=http://<225-ip>:9000
AWS_USE_PATH_STYLE_ENDPOINT=true
AWS_URL=http://<225-ip>:9000/loops

# (선택) 백업 S3
BACKUP_AWS_ACCESS_KEY_ID=loops
BACKUP_AWS_SECRET_ACCESS_KEY=<password>
BACKUP_AWS_DEFAULT_REGION=us-east-1
BACKUP_AWS_BUCKET=loops-backup
BACKUP_AWS_ENDPOINT=http://<225-ip>:9000
BACKUP_AWS_USE_PATH_STYLE_ENDPOINT=false
BACKUP_AWS_URL=http://<225-ip>:9000/loops-backup
```

### Key Configuration Details

- `AWS_USE_PATH_STYLE_ENDPOINT=true` — **필수** for non-AWS S3 (MinIO, RustFS, Ceph). AWS uses virtual-hosted style (`bucket.endpoint.com`), but self-hosted S3 uses path style (`endpoint.com/bucket`).
- `AWS_ENDPOINT` — Must point to the RustFS server's IP:port. Don't use `localhost` if Loops runs on a different machine.
- `AWS_URL` — Public-facing URL for generated asset URLs. Same as endpoint for internal setups.
- `FILESYSTEM_DISK=s3` — Laravel에서 기본 디스크를 s3로 설정. 기존 `local` → `s3`로 전환하면 기존 업로드 파일이 안 보일 수 있으니 주의 (migration 필요).

## Step 4: Migrate Existing Files (from local storage to S3)

Loops가 이미 `storage/app/public/` 아래에 파일이 있다면 S3로 이전 필요:

```bash
# Loops artisan command (if exists)
php artisan loops:storage-migrate s3

# Or manual rsync to mc
mc mirror /root/loops-fork/storage/app/public rustfs/loops/
```

## Pitfalls

- **Network latency:** 225(프랑크푸르트)와 110 사이 latency 확인. S3 API 호출이 많으면 느려질 수 있음.
- **Firewall:** 225서버의 9000번 포트가 110서버에서 접근 가능해야 함. `ufw allow from <110-ip> to any port 9000`
- **Permission:** RustFS container runs as UID 10001. All mounted host directories must be `chown -R 10001:10001` or set permissions accordingly.
- **Bucket creation:** RustFS doesn't auto-create buckets. Must create via mc or API before Loops can write.
- **CORS:** If Loops serves uploads directly from browser to RustFS, need CORS config:
  ```bash
  mc admin config set rustfs cors="*"
  ```
- **Disk format issues:** If the host disk (`/dev/vdb`) can't be formatted due to kernel lock (KVM hot-plug), see the main skill's Pitfalls section on "KVM 핫 플러그 디스크 — 커널 락 문제".

## Alternatives Considered

| Solution | Why Not |
|----------|---------|
| **MinIO** | AGPL license restriction, Go (not Rust) |
| **Ceph** | Too heavy for single-node 1TB setup |
| **Local storage** | No S3 API, harder to scale, ties storage to app server |
| **Cloud S3 (AWS/Wasabi)** | Monthly cost, egress fees, data sovereignty |

---

## 🛠️ Appendix: Rclone Web GUI + WebDAV Systemd Services

After the rclone mount is working, add these two companion services for browser-based administration.

### Rclone Web GUI (rcd — Remote Control Daemon)

Provides a browser GUI for managing rclone remotes, transfers, and config.

```bash
# 1. Open firewall
ufw allow 5572/tcp comment 'rclone Web GUI'

# 2. Create systemd service
cat > /etc/systemd/system/rclone-webgui.service << 'EOF'
[Unit]
Description=Rclone Web GUI (rcd)
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=root
ExecStart=/usr/bin/rclone rcd \
  --rc-user=admin \
  --rc-pass=<password> \
  --rc-addr=:5572 \
  --rc-web-gui \
  --rc-web-gui-no-open-browser \
  --rc-serve
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
EOF

systemctl daemon-reload
systemctl enable --now rclone-webgui.service

# 3. Verify
ss -tlnp | grep 5572
curl -s -u admin:pass -o /dev/null -w "%{http_code}" http://localhost:5572/
# → 200
```

**Flags explained:**
| Flag | Purpose |
|------|---------|
| `--rc-web-gui` | Enables the built-in React-based web UI |
| `--rc-web-gui-no-open-browser` | Headless server mode (no local browser to open) |
| `--rc-serve` | Serve the GUI files alongside the REST API |
| `--rc-user/--rc-pass` | HTTP basic auth for API + GUI |
| `--rc-addr=:5572` | Listen on all interfaces, port 5572 |

**Note:** The config dump API is at `GET /config/dump` — useful for verifying remotes from CLI:
```bash
curl -s -u admin:pass http://localhost:5572/config/dump | python3 -m json.tool
```

### Rclone WebDAV (Read-Only Bucket Access)

Serves the S3 bucket as a WebDAV share for admin browsing, file downloads, or Obsidian vault sync.

```bash
# 1. Open firewall
ufw allow 5573/tcp comment 'rclone WebDAV'

# 2. Create systemd service
cat > /etc/systemd/system/rclone-webdav.service << 'EOF'
[Unit]
Description=Rclone WebDAV for S3 bucket
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=root
ExecStart=/usr/bin/rclone serve webdav rustfs:loops \
  --addr=:5573 \
  --user=admin \
  --pass=<password> \
  --read-only
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
EOF

systemctl daemon-reload
systemctl enable --now rclone-webdav.service

# 3. Verify
ss -tlnp | grep 5573
curl -s -u admin:pass -o /dev/null -w "%{http_code}" http://localhost:5573/
# → 200
```

**Key flags:**
| Flag | Purpose |
|------|---------|
| `--read-only` | Prevent writes via WebDAV — safety for production data |
| `--addr=:5573` | Listen on port 5573 |
| `--user/--pass` | HTTP basic auth |

**Pitfall:** Both services return `401` without auth → that's expected (auth required). Always test with `-u user:pass`.

### UFW Status After Setup

```bash
ufw status | grep -E "5572|5573"
# → 5572/tcp ALLOW Anywhere
# → 5573/tcp ALLOW Anywhere
```

### Multi-Service rclone Stack (All Three)

Finally, all three rclone services on the same machine:

```
rclone-loops.service  → mount rustfs:loops at /app/storage   (FUSE)
rclone-webgui.service → browser GUI at :5572                 (rcd)
rclone-webdav.service → WebDAV at :5573                      (serve webdav)
```

All three are `systemctl enabled` and survive reboot.

---

## References

- `linux-storage-diagnostics` — 디스크 분석 및 포맷
- `self-hosted-docker-deployment` — Docker Compose 배포
- `caddy-web-server` — Caddy reverse proxy (RustFS behind Caddy if needed)

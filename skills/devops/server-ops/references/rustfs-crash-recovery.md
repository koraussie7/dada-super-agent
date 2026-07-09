# RustFS / MinIO S3 Container Crash Recovery

## Symptom

- `mc ls` returns: `The Access Key Id you provided does not exist in our records`
- `mc ls -r` returns: `The specified bucket does not exist`
- PHP upload/manage page shows 0 files
- Docker container status: `Restarting (1) N seconds ago`

## Root Cause

RustFS container crashes due to permission error on its data volume (`Permission denied (os error 13)`). On restart, the container's in-memory users, credentials, and bucket metadata are lost.

```log
[WARN] Failed to initialize file observability logging at '/logs': I/O error: Permission denied
[FATAL] Server encountered an error and is shutting down: Io error: Permission denied (os error 13)
```

## Recovery Steps

### 1. Diagnose

```bash
# Check container status
docker ps -a --format "{{.Names}} {{.Status}}" | grep rustfs

# Check logs for specific error
docker logs rustfs --tail 10

# Find the container user UID
docker run --rm --entrypoint id rustfs/rustfs:latest
# → uid=10001(rustfs) gid=10001(rustfs)

# If container appears "Up" but S3 endpoint is unreachable via rclone/mc:
# 1. Check if the HTTP listener is actually bound inside the container
docker exec rustfs cat /proc/net/tcp    # IPv4 listening sockets
docker exec rustfs cat /proc/net/tcp6   # IPv6 listening sockets
# Port 9000 = 0x2328 — look for 0x2328 in local_address column
# Empty = server not listening despite process running

# 2. Test S3 access directly inside the container (bypasses docker-proxy)
docker exec rustfs curl -s --connect-timeout 3 http://localhost:9000/
# → 403 AccessDenied = server IS working (expected for GET /)
# → Connection refused or timeout = server not accepting connections

# 3. Check if the server process is actually alive
docker exec rustfs ps aux
# PID 1 should show /usr/bin/rustfs with non-trivial CPU time
```

### 2. Fix Data Directory Permissions

```bash
# The container user (rustfs, UID 10001) needs write access to /data
chown -R 10001:10001 /data/rustfs/

# Verify
ls -la /data/rustfs/
```

### 3. Restart Container

```bash
docker restart rustfs
# Wait 3s, verify:
docker ps --format "{{.Names}} {{.Status}}" | grep rustfs
# → "rustfs Up N seconds"
```

### 4. Recreate S3 Bucket

The bucket is lost on restart:

```bash
mc alias set localminio http://127.0.0.1:9000 <access_key> <secret_key>
mc mb localminio/loops
```

### 5. Re-upload Data

Any data previously stored in the bucket is lost. If you have backups, restore them. If not, the data is gone — RustFS with default config stores data ephemerally.

### 6. Update All Credential References

The authentication config may change if the container uses root credentials (from env) vs. a specific user that was created at runtime. Update EVERYWHERE:

| Location | What to Update | File/Path |
|----------|---------------|-----------|
| s3fs password file | Access key / secret key | `/etc/passwd-s3fs` |
| PHP upload scripts | `ACCESS_KEY` / `SECRET_KEY` | `/var/www/html/upload/s3_delete.py`, `loops_upload.py` |
| Loops Laravel .env | `AWS_ACCESS_KEY_ID` / `AWS_SECRET_ACCESS_KEY` | `/root/loops-fork/.env` |
| mc alias | Access key / secret key | `mc alias set ...` |

### 7. Recreate Loops App Container (Force .env Reload)

```bash
cd /root/loops-fork
docker compose up -d loops
# Then clear config cache:
docker exec loops-app php artisan config:clear
```

## Docker Networking: Container Unreachable from Host (docker-proxy Blind Spot)

**Symptom:** Inside the container, `curl localhost:9000` works fine (403 AccessDenied). From the host, `mc ls` / `rclone ls` / `curl 127.0.0.1:9000` all time out. `docker ps` shows the port mapped (`0.0.0.0:9000->9000/tcp`).

**Diagnosis:**
```bash
# 1. Verify inside-container access
docker exec rustfs curl -s --connect-timeout 3 http://localhost:9000/
# → 403 = server IS working

# 2. Check docker-proxy and iptables
ps aux | grep docker-proxy | grep 9000   # docker-proxy running?
iptables -t nat -L DOCKER -n | grep 9000  # DNAT rule exists?
iptables -L DOCKER -n -v | grep 9000      # FORWARD ACCEPT rule with non-zero packet count?

# 3. Direct bridge connectivity test
ping -c 2 -W 2 <CONTAINER_IP>             # Does host reach container IP?
# 100% packet loss even when DNAT rules exist → Docker bridge is broken

# 4. Confirm it's a network-layer issue, not server issue
docker exec rustfs cat /proc/net/tcp6     # Check if listening on [::]:9000 (0x2328)
```

**Root cause:** The container's bridge network (`docker0` or custom bridge) stops routing traffic between host and container, even though `docker-proxy`, iptables DNAT, and inside-container listeners are all functional. Often the iptables FORWARD chain policy is DROP and the Docker-specific ACCEPT rules are missing or not matching.

**Workarounds (choose one):**

1. **Host networking mode** — bypasses docker-proxy entirely (container shares host network namespace):
   ```bash
   docker run -d --name rustfs --network host \
     -v /data/rustfs/data:/data \
     -v /data/rustfs/logs:/logs \
     -e RUSTFS_VOLUMES=/data \
     -e RUSTFS_ROOT_USER=loops \
     -e RUSTFS_ROOT_PASSWORD=<password> \
     rustfs/rustfs:latest \
     server --address 0.0.0.0:9000
   ```
   **Pitfall:** If any other process on the host already binds port 9000 (e.g., a stale docker-proxy from a stopped container), you get `Address in use (os error 98)`. Stop the old docker-proxy (`kill <PID>`) or use `ss -tlnp` to find the offender first.

2. **Fix Docker iptables** — restart the container or Docker daemon to regenerate rules:
   ```bash
   docker stop rustfs
   docker start rustfs
   # If that doesn't work, full Docker restart:
   systemctl restart docker   # ⚠️ restarts ALL containers
   ```

3. **Operate through `docker exec`** — route all S3 operations via the container:
   ```bash
   # Instead of mc/rclone on host:
   docker exec rustfs curl -s http://localhost:9000/<bucket>/
   # Or copy mc binary into container:
   docker cp /usr/local/bin/mc rustfs:/usr/local/bin/mc
   docker exec rustfs mc alias set local http://localhost:9000 <key> <secret>
   ```

## RustFS Binding Address

By default, RustFS binds to `[::]:9000` (IPv6 dual-stack). This causes docker-proxy issues on some systems. Force IPv4 with `--address`:

```bash
docker run ... rustfs/rustfs:latest server --address 0.0.0.0:9000
# Or via env: export RUSTFS_ADDRESS=0.0.0.0:9000
```

Check all available options:
```bash
docker run --rm rustfs/rustfs:latest /usr/bin/rustfs server --help
```

## Pitfalls

- **Container user UID may differ per image version.** Always check with `docker run --rm --entrypoint id <image>` rather than assuming.
- **Bucket does NOT auto-recreate** on restart — must be manually created with `mc mb`.
- **All data in the bucket is lost** unless external backup/volume was configured. RustFS default config stores metadata in-memory with periodic flush — crash between flushes = data loss.
- **s3fs mount needs updating** after credential change: `umount /mnt/loops-s3; s3fs loops /mnt/loops-s3 -o ...`
- **`docker compose restart` does NOT reload `.env`** — must use `docker compose up -d` (recreate) for env var changes to take effect.
- **Python scripts with hardcoded credentials** are the most common missed location — always grep for old creds:
  ```bash
  grep -rn 'fe52e40bdd93e737fe511e81daf45bbd\|loops-app' /var/www/html/upload/ /root/loops-fork/
  ```

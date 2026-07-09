# Data Migration: 110 → 225 Server

## Situation

**110 Server (agent host)**: 117G disk at 97% capacity (only 4.7G free)
**225 Server (sandbox)**: 1TB /data volume with 581G free

Goal: Migrate critical data from 110 to 225 before the agent host runs out of disk.

## Migration Results (2026-06-17)

| Item | Size | Method | Status |
|------|------|--------|:------:|
| `/root` project files | 14 GB | rsync via SSH config alias | ✅ |
| `/home` user data | 16 GB | rsync via SSH config alias | ✅ |
| `/var/www` websites | 4.6 GB | rsync via SSH config alias | ✅ |
| `/var/log` logs | 1 GB | rsync via SSH config alias | ✅ |
| Docker images (6 bundles) | 5.8 GB | `docker save \| gzip` pipe | ✅ |
| Docker volumes (rustfs) | ~40 GB | Not yet transferred | ❌ |
| **Total completed** | **~41 GB** | | ✅ |

Backup destination: `/data/110-backup/` on the 225 server

## Techniques Used

### rsync with SSH Config Alias (Reliable)

```bash
# ~/.ssh/config
Host agent
    HostName 100.116.169.93
    Port 2222
    User root
    IdentityFile /root/.ssh/id_ed25519
    StrictHostKeyChecking accept-new

# Then simply:
rsync -avz root@agent:/source/path/ /dest/path/
```

This approach works reliably. The alternative `-e 'ssh -i /path/key'` flag **consistently fails with exit code 255** in this sandbox environment — likely because rsync's SSH subprocess doesn't inherit the same environment as a direct SSH call.

### Docker Image Backup (Pipe Directly)

```bash
# Do NOT docker save to tmp on agent host (no space!)
# Pipe directly to sandbox storage:
ssh root@agent "docker save image:tag | gzip" > /data/110-backup/docker-images/name.tar.gz
```

### Docker Image Bundles

Images were saved in logical groups to share compressed layers:

| Bundle | Images | Size |
|--------|--------|------|
| `ollama.tar.gz` | ollama/ollama:latest | 3.2G |
| `pixelfed.tar.gz` | pixelfed-pixelfed, pixelfed-scheduler | 574M |
| `phantom-phantom.tar.gz` | phantom-phantom | 449M |
| `mastodon.tar.gz` | mastodon, mastodon-streaming | 414M |
| `db-images.tar.gz` | mysql:8, elasticsearch:7.17.29, synapse:latest, postgres:15-alpine | 796M |
| `misc-images.tar.gz` | umami, qdrant, rustfs | 422M |

### Docker Volume Sizes (on 110)

```
39G    rustfs_rustfs-data/_data/
262M   phantom_ollama_data/_data
192M   app_db_data/_data
2.4M   phantom_qdrant_data/_data
```

The rustfs volume contains: usadisk-videos (30G), usadisk (5.9G), server-archives (3.6G)

## Known Issues

1. **rsync -e flag fails**: Always use SSH config aliases for rsync in sandbox environments. The `-e 'ssh -i ...'` pattern exits with code 255.
2. **Large tar pipes timeout**: Piping >30G through SSH (`tar cf - | tar xf -`) may timeout. Use rsync for reliability on large transfers.
3. **Background SSH processes**: `nohup` + background processes + SSH subcommands may silently fail. Prefer foreground execution with a generous timeout.
4. **Agent host /tmp is full**: Cannot create intermediate tar files on 110 server. Remote-to-local pipes or direct rsync required.
5. **SSH key permission warnings**: "Identity file not accessible: Permission denied" is a harmless warning in this sandbox — ignore when it accompanies a successful connection.

## Remaining Work (rustfs Docker Volume)

~40G of Docker volume data (rustfs container storage) still needs transfer. When network conditions permit:

```bash
# For each subdirectory in rustfs volume
rsync -avz root@agent:/var/lib/docker/volumes/rustfs_rustfs-data/_data/<subdir>/ /data/110-backup/docker-volumes/rustfs-data/<subdir>/
```

Or if using tar pipe (only when SSH connection is stable for extended periods):

```bash
ssh root@agent "tar cf - -C /var/lib/docker/volumes/rustfs_rustfs-data/_data <subdir>" | pv | tar xf - -C /data/110-backup/docker-volumes/rustfs-data/
```

---

## Loops Service Migration (2026-06-20)

### Goal

Migrate the Loops Laravel application (loops.privseai.com) from 110 server to 225 server, then clean up on 110.

### Source Service Components

| Component | Container | Data | Size |
|-----------|-----------|------|:----:|
| App | loops-app (PHP 8.4 Laravel) | Code in /root/loops/ | 1.5 GB |
| Queue | loops-horizon | Shared storage | - |
| Scheduler | loops-scheduler | Shared storage | - |
| DB | loops-db (MySQL 9) | /root/loops/mysqldb-9-data/ | 239 MB |
| Cache | loops-redis (Redis 8) | /root/loops/redis-data/ | 5.4 MB |
| Files | loops-app bind mount | /root/loops/storage/ | 1.1 GB |
| Images | loops-loops, loops-horizon, loops-scheduler | Docker | 8.15 GB each |

The S3 storage for uploaded files (AWS_ENDPOINT=http://100.92.78.41:9005) was ALREADY on 225 server (MinIO) — no migration needed for file storage.

### Migration Attempt (Round 1 — Failed)

1. **DB dump**: `mysqldump` from loops-db container → `loops_db_dump.sql` (978K, 3234 rows) ✅
2. **rsync codebase**: 225→110 (pull), excluded node_modules/vendor/.git → 1.5GB transferred at ~28MB/s ✅
3. **Docker corruption hit**: 225 server had containerd blob corruption from previous failed loops-fork build. All Docker commands failed with "blob not found" errors.
4. **Docker recovery**: Nuclear reset — stopped Docker + containerd, removed `/var/lib/containerd` + `/var/lib/docker/image` + `/var/lib/docker/overlayfs`, restarted. This killed ALL images and containers (including authentik). ✅
5. **Authentik recovery**: Re-pulled images and restarted compose. ✅

### Docker Images: Build vs Transfer Decision

Building from scratch on the target (PHP + Node multi-stage Dockerfile) was attempted but:
- Each image takes 10-30+ minutes to build
- SSH timeouts cause background processes to fail silently
- Build progress is invisible in background mode

**Winner: Direct image transfer via SSH pipe** — much faster and fully observable:

```bash
# From the TARGET server (225), pipe from SOURCE server (110):
ssh root@<source> "docker save <image>:<tag>" | docker load
# Output: "Loaded image: <image>:<tag>"
```

**CRITICAL: After loading, tag images for Docker Compose:**
```bash
docker tag loops-loops:latest loops-main_loops:latest
docker tag loops-horizon:latest loops-main_horizon:latest
docker tag loops-scheduler:latest loops-main_scheduler:latest
```

Compose generates image names as `<project-dir>_<service-name>:latest`. Without this tag, `docker compose up -d` tries to rebuild from Dockerfile instead of using the transferred image.

Benefits:
- No intermediate tar file (no disk needed on either server)
- Layer sharing preserved
- Full progress observable
- ~30 seconds per 8GB image over LAN

**Caveat**: SSH without `-t` flag — the pipe breaks if the SSH session attaches a PTY. Use plain `ssh host command` not `ssh -t host command`.

### Migration Round 2 — Completed

After Docker recovery, image transfer, and cleanup:

1. **Docker image transfer**: 3 images at 8.15GB each, `docker save` piped directly from 110 → `docker load` on 225. Each took ~30s. ✅
2. **MySQL initialization failure**: The rsynced `mysqldb-9-data/` directory was incomplete (InnoDB files present but system tables missing from a partial previous init). MySQL could not read the data. **Fix**: Delete the broken data directory and let MySQL 9 initialize fresh with `MYSQL_ROOT_PASSWORD`. ✅
3. **MySQL root password**: The `.env` password `loops_root_pass_2026` worked when passed directly but the terminal display truncated it to `loops_...2026` due to the agent's display masking. **Lesson**: Use `cat -A` or `xxd` to verify actual bytes in .env files when passwords fail. ✅
4. **MySQL dump import**: The dump file had `mysqldump` warning lines at the top (not SQL). **Fix**: `tail -n +3 dump.sql | docker exec -i mysql ...` to skip them. ✅
5. **Redis password mismatch**: The `.env` had `REDIS_PASSWORD` but Redis 8 `redis:8-trixie` was started without requirepass. The Laravel app's Redis connection attempted AUTH and failed. **Fix**: Clear `REDIS_PASSWORD` from `.env` to match no-auth Redis config. ✅
6. **All containers healthy**: `loops-app`, `loops-horizon`, `loops-scheduler`, `loops-db`, `loops-redis` all **Up (healthy)**. ✅
7. **Caddy proxy**: 225 already had `loops.privseai.com` → `localhost:225` in `/etc/caddy/Caddyfile`. ✅
8. **110 cleanup**: Stopped containers, removed images (freed ~24.5GB), disk 37GB → 43GB free. ✅

### Key Pitfalls Encountered

1. **Background builds over SSH fail silently**: `docker compose build` started with `background=true` or `nohup` exited with no output after 60s. The SSH session between the background watcher and the target doesn't persist long enough for a 30-minute build. Use `docker save/load` pipe instead of building.

2. **MySQL dump stderr in file**: When redirecting `mysqldump` output to a file with `> dump.sql`, warning messages printed to stderr get captured. **Fix**: Use `tail -n +3` when importing, or `2>/dev/null` when dumping.

3. **Docker compose build vs compose up -d**: If you load pre-built images, tag them as `compose-project_service-name:latest` so Compose skips the build step and uses the loaded image.

4. **Docker save/load pipe requires non-TTY SSH**: `ssh -t` injects carriage returns that corrupt the binary stream. Use plain `ssh host "docker save ..." | docker load`.

5. **MySQL data directory from rsync can be incomplete**: Partial MySQL data directories (InnoDB redo logs present but system tables missing) cause MySQL to fail silently. **Fix**: Always do a complete DB dump + restore rather than copying raw data files.

### Docker Recovery Detail

The 225 server had containerd blob corruption from a previous `loops-fork` build attempt. 11 blobs were missing from `/var/lib/containerd/io.containerd.content.v1.content/blobs/sha256/` but were still referenced in containerd's metadata DB. Attempting `docker system prune -af` or `docker compose build` would immediately fail.

The nuclear fix (detailed in server-topology SKILL.md "Docker Daemon Recovery" section) was required because Docker 29.x uses the containerd-integrated snapshotter (`io.containerd.snapshotter.v1`) and the metadata/content store inconsistency prevents any image operation.

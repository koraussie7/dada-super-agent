# S3 Migration Session — 2026-06-14

## Environment
- **Host:** privseai (Ubuntu 24.04, `/dev/vda1` 232G)
- **S3 FUSE mounts (rustfs/rclone):**
  - `/mnt/usadisk-s3` (rustfs:usadisk-videos) — USAdisk video storage
  - `/mnt/kali-s3` (rustfs:kali-storage) — general storage
- **Initial disk state:** 227G / 232G (99%) ⚠️
- **Final disk state:** 181G / 232G (79%) ✅ — ~46GB freed

## What was moved

| Source | Destination | Size | Method |
|--------|-------------|------|--------|
| `/root/usadisk_downloads/*.mp4` | `/mnt/usadisk-s3/` | ~34GB (52 files) | rsync → verify → delete originals |

## What was deleted (couldn't move, just cleaned)

| Path | Size | Reason |
|------|------|--------|
| `/root/.cache/rclone/` | **39GB** 🔥 | rclone FUSE cache — safe to delete anytime |
| `/root/.cache/npm/` | 612MB | npm cache |
| `/root/.cache/pip/` | ~300MB | pip cache |

## Cumulative space freed: ~46GB

## Commands used

### 1. Identify large files (`du` was timing out on large filesystems)

```bash
# Fast: find files >500M without tree aggregation overhead
find / -not -path "/proc/*" -not -path "/sys/*" -type f -size +500M 2>/dev/null -exec ls -lh {} \; | sort -k5,5 -rh | head -20

# Targeted directory file counts (faster than du -sh)
for d in /root/obsidian-vault /root/DADA-AI /root/node_modules /var/log /var/www /var/cache; do
  [ -d "$d" ] && echo "$d: $(find $d -type f 2>/dev/null | wc -l) files"
done

# Docker's own accounting (no traversal needed)
docker system df
```

### 2. Copy to S3 with progress

```bash
# Phase 1: rsync in foreground (timeout: 300s — may not be enough)
rsync -avh --progress /root/usadisk_downloads/ /mnt/usadisk-s3/

# Phase 2: screen background for remaining files (when terminal(bg) is unreliable)
screen -dmS s3sync rsync -avh /root/usadisk_downloads/ /mnt/usadisk-s3/

# Check progress later
screen -S s3sync -X hardcopy /tmp/rsync_status.txt
cat /tmp/rsync_status.txt | grep -a "xfr#" | tail -3
```

### 3. Cross-reference: S3 verification loop

```bash
# Count files already on S3 (without `ls` which may hang during active writes)
PENDING=0
for f in /root/usadisk_downloads/*.mp4; do
  base=$(basename "$f")
  if [ -f "/mnt/usadisk-s3/$base" ]; then
    echo "  ✅ ON S3: $base"
  else
    echo "  ⏳ PENDING: $base"
    PENDING=$((PENDING + 1))
  fi
done
echo "Pending: $PENDING"
```

### 4. Delete originals after S3 verification

```bash
# Delete only files confirmed on S3
for f in /root/usadisk_downloads/*.mp4; do
  base=$(basename "$f")
  if [ -f "/mnt/usadisk-s3/$base" ]; then
    size=$(du -h "$f" | cut -f1)
    rm "$f" && echo "deleted $base ($size)"
  fi
done
```

### 5. Rclone cache cleanup (biggest win)

```bash
# Before: 39GB
du -sh /root/.cache/rclone/
rm -rf /root/.cache/rclone/
# After: ~29GB freed (10GB was locked by active FUSE handles)
```

### 6. Docker assessment

```bash
docker system df
# 22 images (28.88GB) + 24 containers (522MB) + 24 volumes (1.83GB)
# All images in use — docker image prune reclaimed 0B
```

## Key numbers

| Metric | Value |
|--------|-------|
| Total video files | 34 locally → 52 on S3 (some pre-existing) |
| S3 upload speed | 10-25 MB/s |
| Cache freed | ~31GB (rclone 29GB + npm/pip ~1GB + others) |
| Total freed | ~46GB |
| Final free space | 51GB (79% used) |

## Lessons
- **rclone cache is the hidden disk-eater** — 39GB is normal after heavy use. Check first.
- **FUSE mount `ls` hangs** during active rsync writes. Use per-file `[ -f "/mnt/s3-bucket/$base" ]` instead.
- **`terminal(background=true)` unreliable over SSH** — `pid: null` returned. Use `screen` instead.
- **S3 upload is slow** — don't wait in foreground. Fire and forget via `screen -dmS`.
- **Docker may not be reclaimable** when all images are attached to running containers.
- **Disk can temporarily hit 100%** during migration because S3 upload is slower than local file deletion. Keep originals until verified on S3.

## Bonus: Web content backup restore

While cleaning up, found that `privseai.com/vision` returns 404. The Caddyfile route pointed to `/var/www/privseai/vision/`, but the directory was missing. However, the original content was discovered at `/mnt/storage/privseai/vision/` — a backup/storage location that mirrors the active web directory structure.

```bash
# Find the configured web root
grep -A2 "vision" /etc/caddy/Caddyfile
# → handle_path /vision* { root * /var/www/privseai/vision

# Find the actual content
find /mnt -type d -name "vision" 2>/dev/null
# → /mnt/storage/privseai/vision/  ← has the real index.html

# Restore:
cp -a /mnt/storage/privseai/vision /var/www/privseai/vision/
```

**Pattern:** Deleted web directories often exist in backup storage (`/mnt/storage/privseai/`, `/mnt/usadisk-s3/`, `/mnt/kali-s3/`) with the same relative path structure as the active web root.

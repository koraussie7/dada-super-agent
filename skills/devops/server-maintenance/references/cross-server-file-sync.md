# Cross-Server File Sync (rsync + SSH + Cron)

Pattern for setting up periodic file synchronization between two Linux servers using rsync over SSH with key-based auth and cron scheduling.

## Use Cases

- Sync TikTok/Loops video files from source server (110) to target server (225)
- Share media between app/mirror servers
- Periodic backup of uploaded content to a secondary machine
- Two-machine deployment where server A produces data and server B serves it

## Architecture

```
Source Server (110)               Target Server (225)
  /source/path/  ──rsync over SSH──►  /dest/path/
                  (cron: every 30m)
```

Two approaches:
- **Pull mode** (recommended): Target server pulls from source via cron
- **Push mode**: Source server pushes to target via cron

## Step-by-Step Setup

### 1. Generate SSH Key (on the PULLING server)

```bash
# On the server that will run cron (typically the TARGET)
ssh-keygen -t ed25519 -f /root/.ssh/id_sync_key -N ""
```

### 2. Install Public Key on the SOURCE server

```bash
# Copy key to source
cat /root/.ssh/id_sync_key.pub | ssh root@SOURCE_IP \
  "mkdir -p ~/.ssh && chmod 700 ~/.ssh && cat >> ~/.ssh/authorized_keys && chmod 600 ~/.ssh/authorized_keys"
```

### 3. Test the Connection

```bash
ssh -i /root/.ssh/id_sync_key -o StrictHostKeyChecking=no root@SOURCE_IP "echo 'OK'"
```

### 4. Create Sync Script

```bash
#!/bin/bash
# /root/scripts/sync_files.sh — runs from cron

REMOTE_HOST="SOURCE_IP"
REMOTE_USER="root"
SSH_KEY="/root/.ssh/id_sync_key"
LOG_FILE="/var/log/file_sync.log"

SOURCE_DIR="/remote/source/path/"
DEST_DIR="/local/dest/path/"

log() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] $1" | tee -a "$LOG_FILE"
}

log "=== Sync start ==="
rsync -avz --no-o --no-g \
    -e "ssh -i $SSH_KEY -o StrictHostKeyChecking=no" \
    "$REMOTE_USER@$REMOTE_HOST:$SOURCE_DIR" \
    "$DEST_DIR" 2>&1 | tee -a "$LOG_FILE"

if [ $? -eq 0 ]; then
    log "✅ Sync complete"
else
    log "⚠️  Sync finished with errors"
fi

# Summary
NEW_FILES=$(find "$DEST_DIR" -name "*.mp4" -mmin -60 -type f 2>/dev/null | wc -l)
TOTAL=$(find "$DEST_DIR" -name "*.mp4" -type f 2>/dev/null | wc -l)
log "📊 +${NEW_FILES} new, ${TOTAL} total"
log "=== End ==="
```

Key flags explained:
- `-a` — archive mode (preserves timestamps, recursive)
- `-v` — verbose
- `-z` — compress during transfer
- `--no-o --no-g` — skip owner/group preservation (avoids permission errors across different UID schemes)
- `-e "ssh -i KEY"` — use custom SSH key
- `--include`/`--exclude` — file filter patterns

### 5. Make Script Executable & Install Cron

```bash
chmod +x /root/scripts/sync_files.sh

# Install cron (runs every 30 minutes)
crontab -l 2>/dev/null | grep -v sync_files | crontab -
(crontab -l 2>/dev/null; echo "*/30 * * * * /root/scripts/sync_files.sh >> /var/log/sync_cron.log 2>&1") | crontab -

# Verify
crontab -l
```

### 6. Test

```bash
# Manual run
/root/scripts/sync_files.sh

# Check destination for synced files
ls -la /local/dest/path/

# Check log
tail -5 /var/log/file_sync.log
```

## Advanced Patterns

### File Filtering (sync only certain types)

```bash
rsync -avz \
    --include="*.mp4" --include="*/" --exclude="*" \
    -e "ssh -i $SSH_KEY" \
    "$REMOTE@$REMOTE_HOST:$SOURCE_DIR" "$DEST_DIR"
```

### Multi-Source Sync

```bash
# Sync multiple source dirs to same destination
for src in /source/dir1/ /source/dir2/; do
    rsync -avz -e "ssh -i $SSH_KEY" \
        "$REMOTE@$REMOTE_HOST:$src" "$DEST_DIR"
done
```

## Pitfalls

| Problem | Solution |
|---------|----------|
| rsync asks for password | SSH key wasn't added to authorized_keys correctly. Check file permissions (`chmod 600 ~/.ssh/authorized_keys`) |
| Permission denied on destination | Use `--no-o --no-g` to skip owner/group preservation, or match UIDs across servers |
| "Protocol major version mismatch" | Missing `-e "ssh ..."` flag — rsync defaults to RSH if SSH isn't specified |
| `du -sh source/` hangs | Wildcard globs on large remote dirs can be slow. Use `timeout 10` or check specific subdirs |
| duplicate cron entries | Always use `crontab -l | grep -v <script-name> | crontab -` before adding new entry |

## Concrete Example: TikTok 110→225

**Source:** 185.55.240.110 (110 server)
- `/root/loops/tiktok/` — kpop TikTok videos
- `/root/loops/storage/app/public/tiktok/` — TikTok storage

**Target:** 185.55.243.225 (225 server, aka privseai)
- `/root/youtube_shorts/` — consumed by DADA-AI Loops feed

**Cron:** Every 30 minutes
**SSH key:** `/root/.ssh/id_225to110` on 225 server

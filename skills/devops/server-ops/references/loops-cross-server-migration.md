# Loops (Pixelfed) Cross-Server Migration

## Overview

Migrate Loops (Pixelfed fork, Laravel-based video app) from a secondary server to main server. Storage (S3/RustFS) is often already on the main server — only DB + config needs to move.

## Pre-Migration Audit

```bash
# 1. Check running container env (may differ from .env file!)
docker inspect loops-app | python3 -c "
import json,sys; c=json.load(sys.stdin)[0]
env=c['Config'].get('Env',[])
for e in env: print(e)
" | grep -E 'AWS|DB_|APP_KEY|FILESYSTEM|REDIS'

# 2. Check actual filesystem disk usage
ssh -p2222 root@<SOURCE> "du -sh /root/loops/storage/"
# If storage is on S3, local storage dir will be nearly empty

# 3. Check DB size
ssh -p2222 root@<SOURCE> "docker exec loops-db mysql -u root -p<ROOT_PASS> -e '
  SELECT table_schema AS db,
    ROUND(SUM(data_length+index_length)/1024/1024,2) AS size_mb
  FROM information_schema.TABLES
  WHERE table_schema NOT IN (\"sys\",\"mysql\",\"performance_schema\")
  GROUP BY table_schema;'"

# 4. Count users, videos, tables
ssh -p2222 root@<SOURCE> "docker exec loops-db mysql -u root -p<ROOT_PASS> -e '
  SELECT COUNT(*) FROM loops_server.users;
  SELECT COUNT(*) FROM loops_server.videos;
  SELECT COUNT(*) FROM information_schema.TABLES WHERE table_schema=\"loops_server\";'"
```

## Migration Steps

### 1. Dump DB from source

```bash
# Dump to /tmp (Docker host accessible)
ssh -p2222 root@<SOURCE> \
  "docker exec loops-db mysqldump \
    -u root -p<ROOT_PASS> \
    --databases loops_server \
    --set-gtid-purged=OFF \
    --single-transaction \
    > /tmp/loops_db_dump.sql"

# Verify size
wc -c /tmp/loops_db_dump.sql
```

### 2. Copy dump to target

```bash
scp -P 2222 root@<SOURCE>:/tmp/loops_db_dump.sql /tmp/
```

### 3. Prepare target DB

```bash
# Copy dump into container (avoids docker exec streaming timeout on large files)
docker cp /tmp/loops_db_dump.sql loops-db:/tmp/

# Drop old data and import
docker exec -e MYSQL_PWD=<TARGET_ROOT_PASS> loops-db bash -c "
  mysql -u root -e 'DROP DATABASE IF EXISTS loops_server; CREATE DATABASE loops_server;'
  mysql -u root loops_server < /tmp/loops_db_dump.sql"

# Verify import
docker exec loops-db mysql -u root -p<TARGET_ROOT_PASS> -e "
  SELECT COUNT(*) as users FROM loops_server.users;
  SELECT COUNT(*) as videos FROM loops_server.videos;
  SELECT COUNT(*) as tables FROM information_schema.TABLES WHERE table_schema='loops_server';"
```

### 4. Update target .env

Copy the **running container's env** (not the file) from source to target:

```bash
# From source's docker inspect output, copy these to target's .env:
#   APP_KEY (critical — keeps sessions/cookies valid)
#   DB_* (update passwords to match target's MySQL)
#   AWS_* (S3 config — change endpoint to local if on same server)
#   FILESYSTEM_DISK (should be 's3')
#   REDIS_*
```

Key changes for S3 when moved to same server:
```diff
- AWS_ENDPOINT=http://<TARGET_IP>:9000
+ AWS_ENDPOINT=http://127.0.0.1:9000
```

**Pitfall:** The MySQL user password in the .env MUST match the actual MySQL user password. If the data volume persisted from an older setup (with old password), the .env password won't work. Check with:
```bash
docker exec loops-db mysql -u <USER> -p<ENV_PASS> -e "SELECT 1" 2>&1
# If access denied, either update MySQL user password or revert .env to old password
```

### 5. Restart containers

```bash
cd /root/loops-fork  # or target directory
docker compose up -d

# Check health
sleep 15
docker ps --format "table {{.Names}}\t{{.Status}}" | grep loops
curl -s -o /dev/null -w "HTTP %{http_code}\n" http://127.0.0.1:<PORT>/healthcheck
```

### 6. Stop source containers

```bash
ssh -p2222 root@<SOURCE> "cd /root/loops && docker compose down"
```

### 7. Verify Caddy routing

```bash
# Check the route still works through Caddy
curl -s -o /dev/null -w "HTTP %{http_code}\n" https://<DOMAIN>/loops/healthcheck
```

## Cross-Server DB Password Handling

When the source has `DB_PASSWORD=xxx_pass_2026` but target's MySQL was initialized with `xxx_pass` (old .env), the import succeeds but the Loops app can't connect because the PASSWORD in the ENV doesn't match MySQL.

**Fix:** Edit .env to use the password that actually works:
```bash
# Test which password the target MySQL actually accepts
docker exec loops-db mysql -u loops_admin -p<OLD_PASS> -e "SELECT 1" 2>&1
docker exec loops-db mysql -u loops_admin -p<NEW_PASS> -e "SELECT 1" 2>&1
# Use whichever succeeds
```

**Why this happens:** Docker MySQL only creates the user/password on FIRST initialization of the data directory. If the container was restarted (compose up/down) but the volume persisted, the MYSQL_PASSWORD env var is IGNORED — the old user/password from the volume remains.

**To update the MySQL user password to match the new .env:**
```sql
ALTER USER 'loops_admin'@'%' IDENTIFIED BY '<new_password>';
FLUSH PRIVILEGES;
```

## Verification Checklist

- [ ] Source containers stopped
- [ ] Target containers healthy
- [ ] DB data preserved (users, videos, migrations)
- [ ] S3/RustFS accessible from target
- [ ] Caddy route returns 200
- [ ] No 110 IP references in Caddy config
- [ ] Flutter app's Loops tab loads content

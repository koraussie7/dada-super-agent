# Docker Compose Troubleshooting

## Common Failure Patterns (from loops-fork Pixelfed setup)

### 1. Port Already in Use

**Error:** `failed to bind host port 0.0.0.0:8080/tcp: address already in use`

**Check:**
```bash
lsof -i :8080
```

**Fix:** Stop the conflicting service or change the port mapping in docker-compose.yml.

### 2. Container Can't Resolve Other Service Hostname

**Error:** `php_network_getaddresses: getaddrinfo for mysqldb failed: Temporary failure in name resolution`

**Root cause:** Container not attached to the compose network (usually happens after manual `docker network connect` or container recreation).

**Check:**
```bash
docker inspect <container> --format '{{json .NetworkSettings.Networks}}'
```

**Fix:** Recreate the container through compose:
```bash
docker compose up -d <service>
```
This ensures the container joins the correct network and can resolve service hostnames.

### 3. MySQL InnoDB Storage Engine Errors

**Error:** `SQLSTATE[HY000]: General error: 1030 Got error 168 - 'Unknown (generic) error from engine' from storage engine`

**Root cause:** Disk full OR MySQL data directory permission issues.

**Check disk:** `df -h /`
**Check MySQL dir:** `docker compose exec mysqldb df -h /var/lib/mysql`

**Fix (disk full):** 
```bash
docker builder prune -af
docker image prune -af
apt-get clean
```

**Fix (permissions):** The MySQL data directory may need correct ownership:
```bash
chown -R 999:999 mysqldb-9-data
```

### 4. Laravel Storage Permission Denied

**Error:** `The stream or file "/var/www/html/storage/logs/laravel-2026-05-25.log" could not be opened in append mode: Failed to open stream: Permission denied`

**Root cause:** Mounted host directory has wrong permissions for the container user.

**Fix:**
```bash
chmod -R 777 storage bootstrap/cache
chown -R <host-user>:<host-user> storage bootstrap/cache
```

### 5. Container Keeps Restarting

**Pattern:** `Restarting (1) Less than a second ago`

**Diagnose:**
```bash
docker compose logs <service>
```

Common causes:
- Storage permission error → fix with chmod/chown
- Database connection timeout → check DB_HOST/DB_PORT in .env
- Missing `.env` variables → copy from `.env.example`

### 6. Health Check Never Passes

**Pattern:** `health: starting` for >60 seconds

**Check health command in docker-compose.yml** — may need to verify:
- The health check command works inside the container
- Dependencies are actually healthy (`docker compose ps`)

## General Recovery Procedure

When multiple things go wrong, don't patch in place — start fresh:

```bash
# Full teardown
docker compose down -v    # removes volumes too!

# Clean data directories (if applicable)
rm -rf mysqldb-9-data redis-data

# Fresh start
docker compose up -d
```

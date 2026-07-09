# Remote Docker Stack Health Check

Periodically check the health of Docker stacks running on remote servers via SSH — container status, logs, resource usage, and database connectivity.

## When to Use

- Scheduled cron jobs that check remote Docker stacks (e.g., "110서버 Loops 백엔드 점검")
- User reports a remote service is down
- Routine multi-server health monitor

## Basic Container Status

```bash
# All containers with name, status, ports
ssh <SERVER> "docker ps -a --format 'table {{.Names}}\t{{.Status}}\t{{.Ports}}'"

# Live resource usage (first 10)
ssh <SERVER> "docker stats --no-stream 2>&1 | head -10"
```

## Restart Counts

**`docker ps --format` does NOT support `.RestartCount`** — attempting it returns a template execution error. Use `docker inspect` instead:

```bash
# Check restart counts for specific containers
ssh <SERVER> 'for c in <container1> <container2>; do
  echo -n "$c: "
  docker inspect "$c" --format "{{.RestartCount}} restart(s), {{.State.Status}} since {{.State.StartedAt}}"
done'
```

## Container Logs

```bash
# Tail logs for specific containers
ssh <SERVER> 'for c in <container1> <container2>; do
  echo "=== $c logs (tail 20) ==="
  docker logs --tail 20 "$c" 2>&1
  echo
done'

# Filter for errors in logs
ssh <SERVER> 'docker logs <container> 2>&1 | grep -i "error\|fatal\|crash\|exit\|killed\|OOM" | tail -10'
```

## Database Health Checks

### MySQL / MariaDB

```bash
# Ping test (requires password)
ssh <SERVER> 'docker exec <container> mysqladmin ping -u root -p"<PASSWORD>" 2>&1'
# → "mysqld is alive" = healthy
# → "Access denied" = wrong password

# Query test
ssh <SERVER> 'docker exec <container> mysql -u root -p"<PASSWORD>" -e "SHOW DATABASES; SELECT VERSION();" 2>&1'
```

### MySQL Root Password Discovery

When the provided root password fails, discover the actual password from the container's environment variables:

```bash
# From docker-compose .env file (if present)
grep -r "MYSQL_ROOT_PASSWORD\|DB_ROOT_PASSWORD\|MYSQL_PASSWORD" <project_dir>/ --include="*.env" 2>/dev/null

# From running container's env
docker inspect <container> --format '{{json .Config.Env}}' | python3 -m json.tool

# The MYSQL_ROOT_PASSWORD in the container's Config.Env is the actual root password.
# The .env file's DB_ROOT_PASSWORD / MYSQL_ROOT_PASSWORD are the expected source values.
```

> **⚠️ Pitfall:** The user may provide you with a root password that doesn't match the actual container config. Always cross-check with the running container's environment variables rather than assuming the supplied password is correct.

### Redis

```bash
ssh <SERVER> 'docker exec <redis-container> redis-cli -a "<PASSWORD>" PING 2>&1'
# → PONG = healthy
```

## Disk & Storage

```bash
# Overall disk
ssh <SERVER> "df -h /"

# Specific project storage
ssh <SERVER> "du -sh <path> 2>/dev/null || echo 'not found'"
```

## Troubleshooting: Container Shows Unhealthy

1. **Check health check logs**: `docker inspect --format '{{json .State.Health}}' <container>` or check the docker event log
2. **Check container logs** for the specific error: `docker logs --tail 50 <container>`
3. **Check if dependent services are running** (e.g., DB container must be healthy before app container)
4. **Restart single container**: `docker restart <container>`
5. **Restart entire stack**: `docker compose -f <path>/docker-compose.yml restart`

## Report Template

```
## 🔄 점검 리포트 — <SERVER_NAME> (<IP>) — <DATE>

### ✅ 전반 상태: 정상 / ⚠️ 일부 이상 / ❌ 장애

| 컨테이너 | 상태 | 가동시간 | 재시작 |
|---------|------|---------|-------|
| <name> | ✅ Up (healthy) | <uptime> | <N>회 |
| <name> | ❌ Exited | — | <N>회 |

### 발견 & 조치사항
1. **<issue>** — <description>
2. ...
```

## Integration with server-maintenance

This reference complements the `Quick Health Check` section in the main `server-maintenance` skill. Use the main skill's local health check for the primary server, and this reference for remote Docker stacks when running scheduled multi-server checks.

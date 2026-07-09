# Container npm Build OOM Recovery

## Symptom

`docker exec loops-app npm run build` exits with code 137 (SIGKILL) and no
meaningful error output:

```
Output: (empty)
exit code: 137
```

Exit 137 = 128 + 9 (SIGKILL). The kernel killed the process because the
container's memory limit was exceeded. The `serversideup/php:8.4-fpm-nginx`
base image runs nginx + PHP-FPM as parent processes, leaving little headroom
for Vite's Node.js build step.

## Diagnosis

```bash
# Check if it's an OOM kill
docker inspect loops-app --format '{{.State.OOMKilled}}'
# → true means the container was killed for memory

# Check memory limits (may show empty = unlimited host, but still OOM from cgroups)
docker stats loops-app --no-stream
```

## Fix

Build on the host, copy the result into the container:

```bash
cd /root/loops-fork

# 1. Install host deps (only first time, or when package.json changes)
npm install

# 2. Build Vue assets on the host (not in the container)
npm run build

# 3. Copy built assets into the container
docker exec -u 0 loops-app mkdir -p /var/www/html/public/build/assets
docker cp /root/loops-fork/public/build/assets/. loops-app:/var/www/html/public/build/assets/
docker cp /root/loops-fork/public/build/manifest.json loops-app:/var/www/html/public/build/manifest.json
docker exec -u 0 loops-app chown -R www-data:www-data /var/www/html/public/build

# 4. Verify
curl -sI https://loops.privseai.com/build/assets/app-*.js | head -3
```

## Prevention

Add the `public/build` directory as a Docker bind mount in docker-compose.yml
so the container always sees the host's build output:

```yaml
services:
  loops:
    volumes:
      - ./public/build:/var/www/html/public/build
```

Then after `npm run build` on the host, the new assets are live immediately
without any `docker cp` step.

## Root Cause

The Loops project uses Vite (rollup-based) with `laravel-vite-plugin`.
This requires significant memory during the build phase:
- ~47s build time with 1.5MB+ output chunks
- Node.js + Vite spike over the container's cgroup memory limit
- The `serversideup/php` image has no Node.js running normally — only during
  image build (Dockerfile's `npm run build`) or when manually invoked.

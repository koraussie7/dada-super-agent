---
name: laravel-docker-debugging
description: Debug Laravel applications running in Docker containers — diagnose 500 errors, .env misconfiguration, Redis/queue failures, Vue.js bundle issues, and video player autoplay problems.
version: 1.0.0
author: Hermes Agent
tags: [laravel, docker, debugging, php, vue, frontend, video]
---

# Laravel Docker Debugging

## When to Use

- User reports blank page, 500 errors, or API failures on a Docker-deployed Laravel app
- Need to check Laravel logs, nginx logs, or container configuration
- Vue.js/Inertia frontend fails to mount or shows white screen
- Video player or media functionality not working correctly
- Queue workers (Horizon), Redis connectivity, or cache issues

## Diagnostic Flow

### 1. Check Container Health

```bash
docker ps | grep <app-name>
# Verify all containers are healthy/up
```

### 2. Check Web Server Logs (Caddy/Nginx)

- **For Caddy (running on host):**
  ```bash
  systemctl status caddy
  journalctl -u caddy --since "1 hour ago" | grep -i "error|502|refused"
  # Look for "dial tcp ... connection refused" and 502 Bad Gateway errors.
  # If found, inspect Caddyfile (e.g., /etc/caddy/Caddyfile) for reverse_proxy directives.
  ```
- **For Nginx (running in container):**
  ```bash
  docker logs <nginx-container> --tail 100
  # Look for HTTP 500 errors, upstream timeouts, PHP-FPM errors
  ```

### 2.5. Verify Application Container is Running (if Caddy/Nginx reports "connection refused")

If the web server logs show "connection refused" to the backend application, verify that the application's Docker container is actually running.

```bash
docker ps -a --filter name=<app-container-name>
# Example: docker ps -a --filter name=loops-app
```
If the container is not listed as "Up (healthy)", it's likely stopped or not created.

**Fix:** Start the container using docker compose (from the directory of docker-compose.yml):
```bash
cd /path/to/docker-compose && docker compose up -d <service-name>
# Example: cd /root/loops-fork && docker compose up -d loops
# Note: If the tool blocks 'docker compose up -d' due to long-running process detection,
# use background=true and notify_on_complete=true:
# terminal(background=true, command="cd /root/loops-fork && docker compose up -d loops", notify_on_complete=true)
```
After starting the app container, restart Caddy/Nginx if necessary:
```bash
After starting the app container, restart Caddy/Nginx if necessary:\n```bash\nsystemctl restart caddy # For host Caddy\ndocker restart <nginx-container> # For Nginx in Docker\n```\n\n### 2.6. Deep Docker Daemon Troubleshooting & Caddy IPv6 Loopback Fixes\n\n- **Deep Docker Daemon Troubleshooting:**\n  - If `docker compose up` or `docker build` commands consistently fail with errors like \"No such image\" (even after build claims success), `context canceled`, `failed to compute blob`, or `healthcheck failed fatally` in Docker daemon logs, this indicates deeper Docker corruption.\n  - **Check Docker Daemon Logs:** `journalctl -u docker.service` to diagnose.\n  - **Aggressive Pruning:** `docker system prune --all --volumes -f` (WARNING: deletes all images, containers, volumes, networks).\n  - **Explicit Image Pulls:** `docker pull <image_name:tag>` for base images (e.g., `mysql:9`, `redis:8-trixie`).\n  - **Docker Daemon Restart:** `sudo systemctl restart docker`.
  - **Full Docker Reinstallation:** As a last resort, if all else fails, a complete reinstallation of Docker might be necessary (WARNING: highly destructive, deletes all Docker data).\n- **Caddy IPv6 Loopback Issue:**\n  - If Caddy logs show `dial tcp [::1]:<port>: connect: connection refused` (IPv6 loopback), and the application is expected to listen on IPv4, explicitly configure Caddy to use `127.0.0.1` (IPv4 loopback).\n  - **Patch Caddyfile:** Use `sudo sed -i 's/localhost:<port>/127.0.0.1:<port>/g' /etc/caddy/Caddyfile` for system files, as `patch` tool might be restricted.\n  - **Restart Caddy:** `sudo systemctl restart caddy` after modifying Caddyfile.\n\n\n### 3. Check Laravel Application Log


### 3. Check Laravel Application Log

```bash
# Current log
docker exec <app> tail -50 /var/www/html/storage/logs/laravel.log

# Daily logs (rotated)
docker exec <app> ls -la /var/www/html/storage/logs/
docker exec <app> grep "production.ERROR" /var/www/html/storage/logs/laravel-$(date +%Y-%m-%d).log | tail -30

# Filter out noise (Horizon/artisan CLI commands)
grep "production.ERROR" ... | grep -v "Horizon\|Redis\|artisan" | tail -20
```

### 4. Check .env Configuration

```bash
docker exec <app> grep -E "^(APP_KEY|APP_URL|APP_DEBUG|DB_|REDIS_|QUEUE_)" .env
```

**Key env vars table:**

| Variable | Symptom when wrong | Fix |
|----------|-------------------|-----|
| `APP_KEY` | 500 error: "No application encryption key" | `docker exec <app> php artisan key:generate` |
| `APP_URL` | API calls fail from browser → `window.appConfig.app.url` shows wrong URL | Set to real domain (e.g., `https://app.example.com`) |
| `APP_DEBUG` | Stack traces exposed in production | Set `false` |
| `DB_CONNECTION` | MySQL-specific SQL fails with syntax error ("near `INNER JOIN`") | Laravel 11+ defaults to `sqlite` if unset. Must explicitly set `DB_CONNECTION=mysql` |
| `DB_HOST` / `REDIS_HOST` | "Connection refused" errors | Use Docker service name, not `localhost` or `127.0.0.1` |
| `QUEUE_CONNECTION` | Jobs not processing | Check `database` vs `redis` config |

### 5. Verify Frontend Config

In browser console:

```javascript
window.appConfig
// app.url must match the real domain, not localhost
// If wrong: all JS API calls fail (CORS / wrong origin)
```

### 6. Clear Caches (after .env changes)

```bash
docker exec <app> php artisan config:clear
docker exec <app> php artisan cache:clear
docker exec <app> php artisan view:clear

# If app uses cached public settings (e.g., SettingsFileService):
docker exec <app> php artisan tinker --execute="app(App\Services\SettingsFileService::class)->generatePublicConfig();"
```

## Common Issues & Fixes

### Nginx `fastcgi_buffers` Syntax Error (Container Unhealthy)

**Symptom:** Container shows `unhealthy` status. Logs repeat:
```
nginx: [emerg] invalid number of arguments in "fastcgi_buffers" directive in /etc/nginx/site-opts.d/http.conf:45
```

**Root cause:** The nginx config has `fastcgi_buffers 88k;` (missing the second number — nginx expects `fastcgi_buffers <number> <size>`).

**Fix:** Edit the file inside the container and reload nginx:
```bash
# Fix the directive
docker exec -u root <app> sed -i 's/fastcgi_buffers 88k/fastcgi_buffers 8 8k/g' /etc/nginx/site-opts.d/http.conf

# Restart nginx
docker exec -u root <app> nginx -s reload
# or restart the full container
docker restart <app>
```

**Pitfall:** This bug recurs when the Docker image is rebuilt from a Dockerfile that has the stale config. If the Dockerfile contains `RUN sed ...` that only applies during build, the baked-in nginx config still has the bug. Fix the Dockerfile permanently by adding the sed to the build step.

### Deploying PHP/Vue Code Changes Without Volume Mounts

**Problem:** When `docker-compose.yml` only mounts `./storage` and `./bootstrap/cache` (not the full app source), changing PHP controllers, Vue components, routes, config, or models on the host has NO effect on the running container. The container runs code baked into the Docker image.

**Full deploy flow — no volume mounts:**

```bash
# 1. Copy ALL changed files into the container
docker cp app/Http/Controllers/Api/NewController.php <app>:/var/www/html/app/Http/Controllers/Api/NewController.php
docker cp app/Services/NewService.php <app>:/var/www/html/app/Services/NewService.php
docker cp app/Models/NewModel.php <app>:/var/www/html/app/Models/NewModel.php
docker cp routes/api.php <app>:/var/www/html/routes/api.php
docker cp config/services.php <app>:/var/www/html/config/services.php
docker cp .env <app>:/var/www/html/.env
docker cp database/migrations/xxxx_create_table.php <app>:/var/www/html/database/migrations/

# 2. Fix permissions (files copied as root, app runs as www-data)
docker exec -u root <app> chown -R www-data:www-data \
  /var/www/html/app/ \
  /var/www/html/routes/ \
  /var/www/html/config/ \
  /var/www/html/database/migrations/

# 3. Run migrations
docker exec <app> php artisan migrate --force

# 4. Cache routes + config
docker exec <app> php artisan route:cache
docker exec <app> php artisan config:cache

# 5. Build frontend inside container (npm is available)
docker exec -u root <app> npm run build

# 6. Restart container
docker restart <app>
```

**When to choose `docker cp` vs `docker compose up -d`:**

| Situation | Best approach |
|-----------|--------------|
| PHP code changes (controllers, models, services) | `docker cp` + cache rebuild |
| Config/route changes | `docker cp` + cache rebuild |
| Frontend (Vue) changes | `docker cp` Vue files + `npm run build` inside container |
| `.env` changes | `docker cp .env` + `config:cache` (container reads file at runtime, not compose env_file) |
| Composer deps change | Must rebuild image: `docker compose build` then `up -d` |
| New migration files | `docker cp` + `migrate --force` |

**Pitfall:** `docker cp` as root creates files owned by root. Always run `chown www-data:www-data` on copied files. Missing this causes "Permission denied" when nginx tries to serve the app, when `migrate` tries to read migration files, or when `route:cache` writes to bootstrap/cache.

### Installing Composer Dependencies Inside Container

**Problem:** `composer require` inside the container fails with:
```
Cannot create cache directory /composer/cache/... or directory is not writable.
In Filesystem.php line 261: /var/www/html/vendor/<pkg> does not exist and could not be created
```

**Root cause:** The container's `www-data` user cannot write to `/composer/cache/` (owned by root), AND the `vendor/` directory itself is not writable by www-data.

**Fix:**
```bash
# Create writable cache dir + make vendor writable
docker exec -u root <app> mkdir -p /composer/cache
docker exec -u root <app> chmod -R 777 /composer/cache /var/www/html/vendor /var/www/html/composer.lock

# Run composer as www-data
docker exec <app> composer require stripe/stripe-php
```

**Pitfall:** If composer is not available inside the container (`which composer` fails), check for `composer.phar` or install it with `apt-get install composer`. For loops-app specifically, composer is at `/usr/local/bin/composer`.

**Pitfall:** After installing a new PHP package via composer inside the container, the `composer.json` and `composer.lock` on the host WILL NOT be updated automatically (no volume mount for these files). You must either:
- Copy `composer.json` + `composer.lock` back from the container to the host: `docker cp <app>:/var/www/html/composer.json .`
- Or rebuild the Docker image with the updated `composer.json` (if the change should be permanent)

For development iteration, `docker cp` is faster. For production image, commit the updated `composer.json` to git and rebuild.

### APP_KEY Missing (500 Error)

**Log entry:** `production.ERROR: No application encryption key has been specified.`

**Fix:**
```bash
docker exec <app> php artisan key:generate
docker exec <app> grep APP_KEY .env  # verify it's set
```

### APP_URL Wrong (API Calls Fail from Browser)

**Root cause:** `config('app.url')` feeds into the JS `window.appConfig.app.url`. The Vue.js SPA uses this as the Axios `baseURL` for ALL API calls. If it's wrong (e.g., `http://localhost` or a different domain), the browser makes API calls to the wrong host — resulting in a blank white page because the Vue app crashes on the first failed API call.

**Full config injection chain (trace from frontend to env):**

```
Browser JS: axios baseURL = window.appConfig.app.url
   ↑
Blade template: window.appConfig = @json(\App\Services\FrontendService::getAppData())
   ↑
FrontendService::getAppData() → getCache()
   ↑
SettingsFileService::generatePublicConfig(): 'url' => config('app.url')
   ↑
config/app.php: 'url' => env('APP_URL', 'http://localhost')
   ↑
.env: APP_URL=https://loops.privseai.com
```

**Fix:**
1. `docker exec <app> bash -c 'echo "APP_URL=https://yourdomain.com" >> .env'`
2. Clear config + cache caches
3. Regenerate any cached public settings (see step 6)
4. Rebuild frontend if assets are stale (see section below)

**Pitfall: Docker Compose env var lifecycle.** If you change `.env` on the host AND the app uses `env_file: .env` in docker-compose.yml, `docker compose restart` does NOT reload the env vars — it only restarts the process inside the existing container. You MUST use `docker compose up -d <service>` to **recreate** the container with the new env vars:

```bash
# ❌ Does NOT reload .env
docker compose restart loops

# ✅ Recreates container with fresh env
docker compose up -d loops
```

**Pitfall: `docker compose up -d <service>` recreates sibling containers.** When you target a specific service, Docker Compose may also recreate its dependencies if their config changed. This can cause brief downtime for dependent services (DB, Redis). To minimize impact, scale down dependent processes first or schedule during low traffic.

**Pitfall: SettingsFileService cache persists across restarts.** In Loops/Pixelfed-based apps, `SettingsFileService::generatePublicConfig()` is cached via Laravel's `Cache::put()`. Even after changing `.env` and clearing config cache, the old `app.url` persists in this cached settings blob. Force-regenerate it:

```bash
docker exec <app> php artisan cache:clear
docker exec <app> php artisan tinker --execute="app(App\Services\SettingsFileService::class)->generatePublicConfig();"
```

**Verification:** After fixing, verify the frontend config is correct:
```bash
curl -s https://loops.privseai.com/ | grep -o 'app.url.*com'
# → should show the correct domain, e.g., loops.privseai.com
```

### Redis Connection Refused / AOF Corruption

**Symptom:** `"Connection refused"` / `getaddrinfo` errors in logs — OR Redis container keeps restarting.

**Checks:**
- `docker ps | grep redis` — is the Redis container running?
- `.env` `REDIS_HOST` — must match the Docker service name, **not** `localhost` or `127.0.0.1`
- Some tools (Horizon CLI, artisan commands) may reference a different Redis than the web worker does

### Redis AOF Corruption ("Bad file format")

**Symptom:** Redis container keeps restarting. Docker logs show:
```
Bad file format reading the append only file appendonly.aof.4.incr.aof
```

**Root cause:** The append-only file (AOF) became corrupted, often due to disk-space pressure during a Redis background save. Check disk with `df -h /`.

**Fix — clear AOF and restart:**
```bash
# 1. Remove the corrupt container
docker rm -f <redis-container>

# 2. Delete the redis-data directory entirely
rm -rf /path/to/redis-data/*

# 3. Recreate the container (fresh AOF)
cd /path/to/docker-compose && docker compose up -d redis
```

**If root disk space is low (<10% free):**
Redis writes to the overlay filesystem on the root partition. When `/` is >90% full, Redis background save (RDB/AOF) fails with `No space left on device`. Even if the visible redis-data directory is small, the overlay layer expansion can exhaust free space. Free up space first (prune Docker images, remove unused node_modules directories, clear apt cache), then apply the fix above.

### Session/Cache Fallback: Redis → Database

When Redis is unavailable (corruption, connection refused, DNS failure) and the app is non-functional due to Redis-dependent session/cache/queue:

**Quick fix — switch .env to database-backed storage:**
```bash
# In .env, change:
SESSION_DRIVER=database      # was: redis
CACHE_STORE=database         # was: redis
QUEUE_CONNECTION=database    # was: redis
```

**Prerequisite:** The database must already have the required tables:
```sql
sessions, cache, cache_locks, jobs, failed_jobs
```
These are created by `php artisan session:table`, `php artisan cache:table`, and `php artisan queue:table`.

**Container lifecycle:** After changing `.env`, you MUST recreate the container (env_file is read at container start time):
```bash
# ❌ Does NOT reload .env
docker compose restart <app>

# ✅ Recreates container with fresh .env
docker compose up -d <app>
```

**Restore after Redis is fixed:** Reverse the changes (set back to `redis`), recreate containers.

**Performance impact:** Database-backed session/cache is slower than Redis but stable for moderate traffic. Acceptable for recovery.

### Vue.js Bundle Failure (Blank Page)

**Symptom:** HTML shell renders but Vue app never mounts. Browser shows empty white content.

**Diagnosis in browser console:**
```javascript
// Test if the main app module loads
setTimeout(async () => {
  try {
    await import('/build/assets/app-*.js');
    document.title = 'MODULE_OK';
  } catch(e) {
    document.title = 'MODULE_ERR: ' + e.message;
  }
}, 100)
```

**Common error:** `"Class extends value undefined is not a constructor or null"`

**Troubleshooting:**
- Import individual vendor chunks to find the failing one
- Check if `vendor-DNXTMB7U.js` (or equivalent) loads — this is the core Vue/VueRouter/Pinia bundle
- If vendor bundle fails, the build is corrupted or dependencies are missing

**Fix:**
```bash
docker exec -u root <app> npm install    # reinstall deps
docker exec -u root <app> npm run build  # rebuild
```

**Known issue:** `node_modules/.vite-temp/` permission errors → run as `root` user.

## Video Autoplay Debugging

For video-platform Laravel apps (Loops/Pixelfed forks, TikTok clones):

### Architecture Pattern

```
SnapScrollFeed (scroll container)
  └─ calls play() when video scrolls into view
       └─ VideoPlayer component
            ├─ muted=true → play() → unmute if hasInteracted
            └─ autoplay: false in videojs config (play triggered by parent)
```

### Key Checks

1. **Check the SnapScrollFeed** component sends `autoPlay: true` prop
2. **Check VideoPlayer** has `play()` method that handles muted playback
3. **Check `hasInteracted`** state — first user tap unmutes future videos
4. **Check sensitive content** flag — NSFW videos block autoplay until user clicks "Show Content"
5. **Check browser autoplay policy:**
   - `muted: true` → always allowed
   - `playsinline` attribute → required for iOS
   - `preload: "auto"` → gives best chance of immediate playback

### Debugging Code

Look in the bundled JS for:
```javascript
// SnapScrollFeed visible-item handler
if (d.autoPlay && typeof e.play == 'function') {
  // retries play 3 times with backoff
}

// VideoPlayer play function
async te() {
  l.muted(true)
  // wait for readyState >= 2
  await l.play()
  // if hasInteracted, unmute
}
```

## Rebuilding Frontend (Laravel + Vite)

### Approach A — Build on Host + Docker Volume Mount (Recommended for Vite SPAs)

When the Docker image has all PHP dependencies but the Vite-built frontend changes frequently:

```bash
# 1. Build on the host (where node_modules live, much faster than in-container)
cd /root/<project-fork>  # e.g., /root/loops-fork
npm run build
# Output: public/build/assets/* + public/build/manifest.json

# 2. Ensure docker-compose.yml has a volume mount for public/build
# In the service definition:
# volumes:
#   - /root/<project-fork>/public/build:/var/www/html/public/build

# 3. Restart the container (NOT rebuild the image)
cd /path/to/docker-compose && docker compose up -d <service>
```

**Advantages over Approach B:**
- No need to rebuild the Docker image (saves 3-15 min for large images with ffmpeg + PHP extensions)
- Node.js doesn't need to be installed in the image
- Bypasses kernel disk-space issues (overlay fs writes consume root partition)
- Changes deploy instantly (just `docker compose up -d`)

**Prerequisites:** `public/build/` must exist on the host and have contents. Docker will NOT copy from the image if a bind mount exists — it shadows the entire directory.

### Approach B — Inside Container (Legacy)

```bash
# Enter container as root
docker exec -u root -w /var/www/html <app> npm install
docker exec -u root -w /var/www/html <app> npm run build

# If build fails with "Cannot find package 'unimport'":
# node_modules is incomplete — npm install must complete successfully first
```

**Use when:** You need to rebuild the full Docker image anyway (PHP code changes, Composer deps update).

## Enabling Guest Browsing (Modal Auth)

When users want "browse without login, only auth on upload" (universe-style), see:

- **`references/guest-browsing-auth-modal.md`** — full recipe: Vue router changes, auth middleware modal redirect, backend route middleware removal, controller null-safe patterns.

**Quick reference:**
- Vue router: set `meta: { requiresAuth: false }` on browse routes
- Auth middleware: call `authStore.openAuthModal()` instead of `next({ name: 'login' })`
- API routes: remove `auth:web,api` middleware, replace with `throttle:api`
- Controllers: use `$request->user()` with null check → public feed for guests
- The AuthModal's `authRedirect` handles post-login navigation back to the intended page

## Reference Files

- **`references/guest-browsing-auth-modal.md`** — Full recipe: Vue router changes, auth middleware modal redirect, backend route middleware removal, controller null-safe patterns.
- **`references/loops-restore-20260603.md`** — Post-migration recovery steps for a Loops instance: Pixelfed import, redis AOF recovery, storage symlinks.
- **`references/loops-phase3-commerce-deploy.md`** — Stripe payment, Vendor system, AI recommendation deployment for Loops AI Commerce (Phase 3). File inventory, deploy commands, verification steps.
- **`references/loops-phase4-commerce-advanced.md`** — Live Commerce (streaming), Analytics dashboard, Affiliate system, Auto-Store. 53 total routes, git fork+PR workflow, test video deployment.
- **`references/loops-privseai-debugging.md`** — Caddy issues, config cache lock, missing pages errors.

## Scripts

- **`scripts/test-video-create.php`** — Creates a Video record + links to first active Product + dispatches AI detection. Run on loops-app container after copying a test video into storage.
### Docker Compose Build Timeouts

**Symptom:** `docker compose build` commands consistently fail with `[Command timed out after Xs]` even with extended timeouts (e.g., 600s), or the built image is not found. The output may show "exporting layers" or "unpacking" followed by a timeout.

**Root cause:** Docker image build processes (especially those involving `npm install` and `npm run build`) can be resource-intensive and simply exceed the foreground `terminal` tool's maximum timeout, or there are underlying Docker daemon issues preventing the image from being properly saved/registered after a successful build.

**Fix:**
-   **For foreground builds:** Increase the `timeout` parameter for the `terminal` tool to the maximum allowed (e.g., `timeout = 600`).
-   **For very long builds:** Run the `docker compose build` command in the background with a significantly extended timeout (e.g., `timeout = 1800`) using `background=true` and `notify_on_complete=true`. This allows the build to complete without blocking the agent and you'll be notified of its status.

```python
# Example: Long Docker build in background
print(default_api.terminal(background=True, command="cd /path/to/app && docker compose build my-service", notify_on_complete=True, timeout=1800))
```

This ensures the build completes, and the image is properly registered for subsequent container operations.

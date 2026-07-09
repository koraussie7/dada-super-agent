# Loops Server .env & Docker Configuration

## Location
- Path on Machine B: `/root/loops/.env`
- Docker compose: `/root/loops/docker-compose.yml`
- Access: `ssh root@185.55.240.110` (password: `Zu4rtnfsv`)

## .env Key Settings (as of 2026-05-14)

```ini
APP_URL=https://privseai.com
APP_NAME=Privseai Loops
APP_ENV=production
APP_KEY=base64:iIDjdUGR9qX5F8UbJ6YnWpyf7wl19MsoCXthkAnzw/c=
APP_DEBUG=false

# App
LOOPS_ADMIN_DASHBOARD_AUTOUPDATE=true
LOOPS_REG_MIN_YEARS_OLD=16
LOOPS_API_RATE_LIMITS_ENABLED=true

# Database (MySQL 9 — Docker)
DB_CONNECTION=mysql
DB_HOST=mysqldb      # Docker service name
DB_DATABASE=loops_server
DB_USERNAME=loops_admin
DB_PASSWORD=loops_admin_pass_2026
DB_ROOT_PASSWORD=loops_root_pass_2026

# Redis (Docker)
REDIS_CLIENT=phpredis
REDIS_HOST=redis     # Docker service name
REDIS_PASSWORD=loops_redis_pass_2026

# Mail (NOT configured — uses log driver)
MAIL_MAILER=log
MAIL_FROM_ADDRESS=hello@privseai.com

# Storage (local, not S3)
FILESYSTEM_DISK=local
AWS_ACCESS_KEY_ID=       # empty — S3 not configured
AWS_SECRET_ACCESS_KEY=   # empty

# FFmpeg
FFMPEG_BINARIES=/usr/bin/ffmpeg
FFPROBE_BINARIES=/usr/bin/ffprobe

# Session
SESSION_DRIVER=database
SESSION_LIFETIME=86400
SESSION_SECURE_COOKIE=true
```

## Docker Containers

### loops-app (port 8080)
- Builds from Dockerfile in `/root/loops/`
- PHP-FPM with Laravel, runs `php artisan serve --host=0.0.0.0 --port=8080`
- Auto-runs migrations, config cache, route cache, event cache, view cache on startup
- Volumes: `./storage:/var/www/html/storage`, `./bootstrap/cache:/var/www/html/bootstrap/cache`

### loops-horizon
- Runs `php artisan horizon` (Laravel queue worker)
- Same build/image, different command

### loops-scheduler
- Runs `php artisan schedule:work`
- Same build/image, different command

### loops-db (MySQL 9)
- Persistent data: `./mysqldb-9-data:/var/lib/mysql`

### loops-redis (Redis Stack Server 7.4.0)
- AOF persistence enabled
- Data: `./redis-data:/data`

## Network
- Internal Docker network: `loops-network` (bridge)
- Services communicate via Docker service names (`mysqldb`, `redis`)

## Common Admin Operations

```bash
# SSH in
ssh root@185.55.240.110  # password: Zu4rtnfsv

# Enter app container
docker exec -it loops-app bash

# Run artisan commands (non-interactive)
docker exec -i loops-app php artisan <command>

# View Laravel logs
docker exec -i loops-app tail -f /var/www/html/storage/logs/laravel.log

# Restart app container (quick, no downtime for DB)
docker compose -f /root/loops/docker-compose.yml restart loops

# Full recreate (picks up .env changes)
docker compose -f /root/loops/docker-compose.yml up -d --force-recreate loops

# Check container health
docker ps | grep loops

# Check config from host
curl http://localhost:8080/api/v1/config
curl http://localhost:8080/api/web/feed
```

## Config Update Flow
When changing settings in `.env` or `admin_settings` DB:
1. Update `.env` file on host (if applicable)
2. Recreate Docker container: `docker compose up -d --force-recreate loops`
3. Rebuild config cache: `docker exec -i loops-app php artisan config:cache`
4. Flush settings cache: `docker exec -i loops-app php artisan tinker --execute='app(\App\Services\SettingsFileService::class)->flush();'`
5. Verify: `curl http://localhost:8080/api/v1/config`

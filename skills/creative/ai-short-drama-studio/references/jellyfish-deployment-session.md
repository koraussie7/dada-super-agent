# JellyFish Deployment — Session Reference

## Source

- **Repo**: https://github.com/Forget-C/Jellyfish
- **License**: Apache 2.0
- **Stack**: React + Vite (frontend), FastAPI (backend), MySQL 9.0, Redis 7, RustFS (S3), Celery (worker)
- **Conventions**: AGENTS.md at repo root with strict shot lifecycle and page responsibility rules

## Deployment Context

- **Server**: Local (Hermes host)
- **Existing services on port 8000**: DADA-AI (FastAPI, uvicorn PID 348379)
- **Install path**: /opt/Jellyfish/

## Port Resolution

| Service | Container Port | Host Port | Reason |
|---------|---------------|-----------|--------|
| Frontend | 80 | 7788 | Default |
| Backend | 8000 | **8001** | 8000 conflicts with DADA-AI |
| MySQL | 3306 | 3306 | Free |
| Redis | 6379 | 6379 | Free |
| RustFS | 9000 | 9000 | Free |
| RustFS Console | 9001 | 9001 | Free |

## Configuration Changes Made

### .env (deploy/compose/.env)
```diff
- MYSQL_ROOT_PASSWORD=change-me-root
+ MYSQL_ROOT_PASSWORD=jellyfish_root_2026
- MYSQL_PASSWORD=change-me
+ MYSQL_PASSWORD=jellyfish_pass_2026
- BACKEND_URL=http://localhost:8000
+ BACKEND_URL=http://localhost:8001
```

### docker-compose.yml
```diff
# Backend port
- "8000:8000"
+ "8001:8000"

# CORS_ORIGINS (3 occurrences — backend-init-db, backend, celery-worker)
- CORS_ORIGINS: http://localhost:7788,http://127.0.0.1:7788
+ CORS_ORIGINS: http://localhost:7788,http://127.0.0.1:7788,http://localhost:8001
```

## Docker Images Pulled

- mysql:9.0 (~570MB)
- redis:7 (~120MB)
- rustfs/rustfs:latest
- compose-backend (built from backend.Dockerfile — Python 3.12, uv)
- compose-front (built from front.Dockerfile — Node, pnpm, Vite build)
- compose-celery-worker (same base as backend)
- compose-backend-init-db (same base, runs init_db.py then exits)

## Container Names

- compose-front-1
- compose-backend-1
- compose-celery-worker-1
- compose-mysql-1
- compose-redis-1
- compose-rustfs-1
- compose-backend-init-db-1 (ephemeral — exits after DB init)
- compose-mysql-init-sql-1 (ephemeral — runs SQL migrations then exits)

## Frontend Build Output

- Built with pnpm v9.15.9
- Total bundles: index.html (0.60 kB), index CSS (38.72 kB), browser JS (286 kB), main JS (1.78 MB)
- Build time: ~18.5s inside container

## Verification Commands

```bash
# Check all containers
docker ps

# Check backend API
curl http://localhost:8001/docs

# Check frontend
curl -sI http://localhost:7788 | head -5

# Check backend health
curl http://localhost:8001/api/v1/health  # if endpoint exists

# View logs
docker logs compose-backend-1 --tail 50
docker logs compose-celery-worker-1 --tail 50
docker logs compose-front-1 --tail 50
```

## Known Issues from This Session

1. Port 8000 was already in use by DADA-AI (uvicorn). Required changing host port in .env + docker-compose.yml + CORS.
2. CORS update needed in 3 places — easy to miss if only changing .env and port mapping.
3. First `docker compose up --build` downloads large images — took ~5 min total.
4. Frontend build warning: some chunks >500 kB after minification (non-blocking).

---
name: ai-short-drama-studio
description: "Deploy and operate AI-powered short drama/video production studios — full workspace that handles script-to-video workflows (script understanding, storyboard breakdown, character/scene consistency, shot preparation, video generation, and export). Primary example: JellyFish (Forget-C/Jellyfish), Apache 2.0 licensed."
version: 1.0.0
author: Forget-C
license: Apache-2.0
platforms: [linux]
prerequisites:
  commands: [docker, git]
metadata:
  hermes:
    tags: [creative, video, ai-studio, docker-compose, short-drama, jellyfish]
    related_skills: [hyperframes, hyperdirector, comfyui]
    category: creative
    requires_toolsets: [terminal]
---

# AI Short Drama Studio — Deployment & Operations

## Overview

AI Short Drama Studios are end-to-end production workspaces for AI-generated short dramas and videos. Unlike single-purpose tools (e.g., HyperFrames for HTML composition rendering), these are **full-stack applications** with:

- **Frontend** (React/Vite) — project dashboard, storyboard editor, shot workspace, task center
- **Backend** (FastAPI) — script processing, asset management, generation orchestration
- **Database** (MySQL + Redis) — persistence and async task queue
- **File storage** (S3-compatible, e.g., RustFS) — media assets
- **Worker** (Celery) — async text/image/video generation tasks

**Primary example: JellyFish** (`github.com/Forget-C/Jellyfish`)

## When to Use

- User links a GitHub repo for an "AI short drama" or "AI video production" tool
- User asks to set up a self-hosted AI video generation platform
- User wants a complete script-to-video pipeline (not just video rendering)
- Complementary to `hyperframes`: HyperFrames = render HTML to MP4; Studio = manage the pre-production (script, characters, storyboard, shots, consistency)

## Prerequisites

- **Docker** 24+ and **Docker Compose** v2+ (check: `docker --version && docker compose version`)
- **Git** for cloning the repo
- Available ports (see checklist below)
- Disk space for Docker images (~2-5GB total for JellyFish)

## Port Checklist

Before deploying, check which ports are already in use:

```bash
ss -tlnp | grep -E '7788|8000|3306|6379|9000|9001'
```

Common default ports for JellyFish:

| Service | Container Port | Default Host Port | Conflict Risk |
|---------|---------------|-------------------|---------------|
| Frontend (Nginx) | 80 | 7788 | Low |
| Backend (FastAPI) | 8000 | 8000 | **HIGH** |
| MySQL | 3306 | 3306 | Medium |
| Redis | 6379 | 6379 | Low |
| RustFS (S3) | 9000 | 9000 | Low |
| RustFS Console | 9001 | 9001 | Low |

## Deployment Procedure

### 1. Clone the Repository

```bash
git clone https://github.com/<org>/<repo>.git /opt/<project-name>
```

### 2. Configure Environment

Copy the example env file and edit:

```bash
cp deploy/compose/.env.example deploy/compose/.env
```

Required changes:
- **MySQL passwords**: Change defaults (`change-me` to strong passwords)
- **BACKEND_URL**: Set to host-facing backend (e.g., `http://localhost:8001`)
- **OPENAI_API_KEY**: Optional — without it, AI script features are limited
- **Port overrides**: Some ports configurable via env vars

### 3. Resolve Port Conflicts (Most Common Pitfall)

If port 8000 is already in use (e.g., by another FastAPI service like DADA-AI):

**Step A — Change .env:**
```bash
BACKEND_URL=http://localhost:8001   # or any free port
```

**Step B — Change docker-compose.yml backend port mapping:**
```yaml
    ports:
      - "8001:8000"  # host:container — change host port only
```

**Step C — Update CORS_ORIGINS (3 entries):**
The docker-compose.yml has `CORS_ORIGINS` in **3 services**:
1. `backend-init-db`
2. `backend`
3. `celery-worker`

Update ALL three to include the new backend URL:
```yaml
CORS_ORIGINS: http://localhost:7788,http://127.0.0.1:7788,http://localhost:8001
```

Use the patch tool with `replace_all: true` to update all occurrences.

### 4. Build and Start

```bash
cd deploy/compose
docker compose --env-file .env -f docker-compose.yml up --build -d
```

First build takes ~5-10 minutes (pulls MySQL 9.0, Redis 7, RustFS + builds backend and frontend images).

### 5. Verify

```bash
docker ps --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}"
```

Expected: front, backend, celery-worker, mysql, redis, rustfs — all `Up`.

### 6. Access

- **Frontend**: http://localhost:7788
- **API Docs (Swagger)**: http://localhost:<backend-port>/docs
- **RustFS Console**: http://localhost:9001

## Services Architecture

```
Frontend (Nginx → React/Vite) ── port 7788
Backend (FastAPI + Uvicorn) ── port 8000 (internal)
Celery Worker ── async task processing
MySQL 9.0 ── port 3306
Redis 7 ── port 6379
RustFS (S3-compatible) ── port 9000
```

## Pitfalls

- **Port 8000 conflict**: The most common issue. Always check with `ss -tlnp` before deploying. Many FastAPI/uvicorn services default to 8000.
- **CORS in 3 places**: Changing backend host port requires updating CORS_ORIGINS in 3 service definitions in docker-compose.yml. Miss one and the frontend gets CORS errors on API calls.
- **First build is slow**: Docker pulls MySQL 9.0, Redis 7, RustFS and builds Python + Node images. Expect 5-10 minutes.
- **No OPENAI_API_KEY**: Without this, AI script understanding, character extraction, and scene breakdown features won't work. The app runs but AI features are degraded.
- **Docker Compose v1 vs v2**: Use `docker compose` (v2), not `docker-compose` (v1).
- **Disk space**: Docker images + volumes can consume 5-10GB. Monitor with `df -h`.
- **No auto-restart on reboot**: Add `restart: unless-stopped` to services in docker-compose.yml for persistence across reboots.

## Development Conventions (from JellyFish AGENTS.md)

When modifying the JellyFish codebase:

1. **API changes** — run `pnpm run openapi:update` in the frontend directory
2. **Frontend calls backend** — always via OpenAPI generated client (no hand-written services)
3. **Backend separation** — `api` layer (params, auth, response) vs `service` layer (business logic, state flow)
4. **Shot lifecycle** — `shot.status` = information extraction state only (`pending` or `ready`). Not for runtime generation state.
5. **Page responsibility** — Shot-editing page = preparation (assets, dialogue, confirmation). Shot-studio page = generation (keyframes, video params, video generation). Keep these separate.
6. **Documentation** — `guide` (how-to), `architecture` (current state), `plans` (next actions), `reference` (stable). New docs must fit one of these categories.

## Connecting an LLM Provider (Required for AI Features)

JellyFish's AI features (script understanding, character extraction, scene breakdown) won't work without a configured LLM provider. If you don't have an OpenAI API key, **you can use the local Hermes Gateway** as the provider.

### Option A: OpenAI API Key

Set in `.env`:
```bash
OPENAI_API_KEY=sk-your-key-here
```

### Option B: Hermes Gateway (Local)

Hermes Agent runs a local API server that proxies to providers like OpenCode. Use it as an OpenAI-compatible endpoint:

**1. Find the gateway port and key:**
```bash
grep -A 10 "api_server:" ~/.hermes/config.yaml | grep -E "port:|key:"
```
Default: port `8643`, key `hermes-desktop-key`.

**2. Create the provider via REST API:**
```bash
curl -s -X POST http://localhost:<BACKEND_PORT>/api/v1/llm/providers \
  -H "Content-Type: application/json" \
  -d '{
    "id": "hermes-gateway",
    "name": "openai",
    "base_url": "http://127.0.0.1:8643/v1",
    "api_key": "hermes-desktop-key",
    "description": "Hermes Gateway (local proxy)",
    "status": "active"
  }'
```
**Important:** `name` must match a supported provider key (use `"openai"` since the Hermes Gateway is OpenAI-compatible). The custom `id` field is separate.

**3. Add a model:**
```bash
curl -s -X POST http://localhost:<BACKEND_PORT>/api/v1/llm/models \
  -H "Content-Type: application/json" \
  -d '{
    "id": "deepseek-v4-flash",
    "name": "DeepSeek V4 Flash",
    "category": "text",
    "provider_id": "hermes-gateway",
    "description": "via Hermes Gateway"
  }'
```

**4. Set as default:**
```bash
curl -s -X PUT http://localhost:<BACKEND_PORT>/api/v1/llm/model-settings \
  -H "Content-Type: application/json" \
  -d '{
    "default_text_model_id": "deepseek-v4-flash",
    "api_timeout": 120
  }'
```

**5. Update `.env` and docker-compose.yml** to pass `OPENAI_API_KEY` and `OPENAI_BASE_URL` to the containers:
```yaml
# In services: backend, backend-init-db, celery-worker
environment:
  OPENAI_API_KEY: hermes-desktop-key
  OPENAI_BASE_URL: http://host.docker.internal:8643/v1
```

**Note:** If using Docker, services can't reach `127.0.0.1:8643` on the host. Use `host.docker.internal` (Linux: `--add-host host.docker.internal:host-gateway` in docker-compose) or set up the provider directly via the API as shown in steps 2-4 above.

### Pitfall: Provider name must match a supported key

The `name` field in the provider creation request must match one of JellyFish's supported provider keys (`openai`, `aliyun_bailian`, `volcengine`). A custom name like `"My OpenAI Proxy"` will fail with `503 Unsupported provider name`. Use `"openai"` for any OpenAI-compatible endpoint and differentiate with the `id` field instead.

Also set the `OPENAI_BASE_URL` environment variable in the docker-compose.yml for backend-init-db, backend, and celery-worker services (3 places) — the containers need it to reach non-default endpoints. If only `OPENAI_API_KEY` is set without `OPENAI_BASE_URL`, the backend defaults to `https://api.openai.com/v1` and ignores your custom provider URL.

## Related Skills

- **hyperframes** (`creative/hyperframes`) — HTML-based video composition rendering engine. Use when you need to render the final video output. Complementary: JellyFish manages pre-production, HyperFrames renders.
- **hyperdirector** (`creative/hyperdirector`) — Director-layer skill pack on top of HyperFrames for studio-grade video production from a single prompt.
- **comfyui** (`creative/comfyui`) — For image/video generation with ComfyUI node workflows.

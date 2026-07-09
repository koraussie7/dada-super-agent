# DADA-AI Server Endpoint Reference

## Service Management

| Service | PM2 Name | ID | Port | Type |
|---------|----------|----|------|------|
| DADA-AI Backend | `dada-ai-server` | 3 | 8000 | FastAPI/uvicorn |
| OpenClaw Gateway | `openclaw-gateway` | 8 | 18789 | Node.js |
| OpenCode Server | `opencode-server` | 2 | 4096 | Node.js (web UI) |

## AI Provider Chain

```
Flutter App → privseai.com → Caddy (handle /ai/*) → localhost:8000/ai/* → ai_chat.py
```

## Available OpenCode Models (via opencode.ai/zen/go/v1)

| Model | Notes |
|-------|-------|
| deepseek-v4-flash | Default, fast, cheap |
| deepseek-v4-pro | Slower, stronger |
| minimax-m2.7, minimax-m2.5 | MiniMax |
| kimi-k2.6, kimi-k2.5 | Moonshot Kimi |
| glm-5.1, glm-5 | GLM |
| qwen3.6-plus, qwen3.5-plus | Alibaba Qwen |
| mimo-v2-pro, mimo-v2-omni, mimo-v2.5-pro, mimo-v2.5 | Mimo |
| hy3-preview | Preview model |

## Other Providers

| Provider | Models | Backend |
|----------|--------|---------|
| Gemini | gemini-2.5-flash, gemini-2.5-pro | Google AI API |
| Local | gemma-4-e4b-it | Ollama (localhost:11434) |

## API Key Updates

The DADA-AI server reads the OpenCode API key from:
1. `OPENDCODE_API_KEY` environment variable (highest priority)
2. Default value in `ai_chat.py` line 10

```python
OPENDCODE_API_KEY = os.getenv("OPENDCODE_API_KEY", "sk-...default-fallback-key")
OPENDCODE_BASE = "https://opencode.ai/zen/go/v1"
```

After changing the key, restart via PM2: `pm2 restart dada-ai-server`

## Caddy Routes for privseai.com

All routes use `handle` (not `handle_path`) to preserve paths:

```caddyfile
handle /ai/*        { reverse_proxy localhost:8000 }
handle /api/*       { reverse_proxy localhost:8000 }
handle /health      { reverse_proxy localhost:8000 }
handle /leaderboard/* { reverse_proxy localhost:8000 }
```

## muhantube.com Alternative Domain

The Flutter app may call `muhantube.com/ai/*` instead of `privseai.com/ai/*`. When nginx is stopped and Caddy owns port 443, add muhantube.com to the Caddyfile to avoid Cloudflare 525 errors.

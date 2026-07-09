# Caddy API Proxy Update Pattern

When adding new endpoints to the DADA-AI FastAPI server (`/root/liberty-web/server.py`, port 8000), they may not be accessible through the public domain because Caddy only proxies specific path prefixes.

There are **two Caddyfile patterns** in play:

## Pattern 1: Named Route Matcher (muhantube.com)

The `muhantube.com` block uses a named route matcher:

```caddy
@apiRoutes {
    path /ai/* /health /opencode/* /blockchain/* /leaderboard/* /loops/* /minima/* /ws/* /home/* /couple*
}
handle @apiRoutes {
    reverse_proxy localhost:8000
}
```

Any path NOT in the `@apiRoutes` list is **not proxied** to the Python server.

## Pattern 2: Individual handle blocks (privseai.com)

The `privseai.com` block uses individual `handle` blocks:

```caddy
handle /loops* {
    reverse_proxy localhost:8000
}
handle /home/* {
    reverse_proxy localhost:8000
}
handle /api/* {
    reverse_proxy localhost:8000
}
# etc.
```

Each prefix needs its own `handle` block.

## 🚨 Critical: `handle_path` vs `handle` Prefix Stripping

**`handle_path`** strips the matched prefix before proxying; **`handle`** preserves it.

| Directive | Input URL | Upstream receives | Effect |
|-----------|-----------|------------------|--------|
| `handle_path /loops*` | `/loops/feed` | `/feed` | **WRONG** — strips `/loops` |
| `handle /loops*` | `/loops/feed` | `/loops/feed` | **CORRECT** — path preserved |

**Symptom of using `handle_path` for API routes:** The public URL returns `{"detail":"Not Found"}` because the upstream receives a truncated path.

**Fix:** Use `handle` (not `handle_path`) for reverse proxy routes:

```caddy
# ❌ BAD — strips prefix
handle_path /loops* { reverse_proxy localhost:8000 }

# ✅ GOOD — preserves path
handle /loops* { reverse_proxy localhost:8000 }
```

## Fix Steps

1. Edit `/etc/caddy/Caddyfile`
2. For **muhantube.com**: Add new path prefix to the `@apiRoutes` list
3. For **privseai.com**: Add a new `handle /new-path*` block
4. Reload Caddy:
   ```bash
   caddy reload --config /etc/caddy/Caddyfile
   ```

## Verification

```bash
curl -s -o /dev/null -w "%{http_code}\n" https://muhantube.com/new-endpoint
curl -s -o /dev/null -w "%{http_code}\n" https://privseai.com/loops/feed
# Both should return 200, not 404
```

## Current apiRoutes (muhantube.com, as of 2026-05-15)

```
/ai/*           → LocalAI proxy, chat, code assist, orchestration
/health         → Server health check
/opencode/*     → OpenCode bridge
/blockchain/*   → Minima blockchain queries
/leaderboard/*  → Leaderboard stats
/loops/*        → Loops video feed (with local fallback)
/minima/*       → Minima node queries
/ws/*           → WebSocket relay
/home/*         → Home feed (videos, streaming, thumbnails)
/couple*        → Couple challenge web page
```

## Current handle blocks (privseai.com, as of 2026-05-15)

```
/loops*         → localhost:8000
/api/*          → localhost:8000
/upload*        → localhost:8501
/importer*      → localhost:8502
/health         → localhost:8000
/home/*         → localhost:8000
/couple*        → localhost:8000
/ai/*           → localhost:8000
/opencode/*     → localhost:8000
/blockchain/*   → localhost:8000
/minima/*       → localhost:8000
/leaderboard/*  → localhost:8000
/commerce/*     → localhost:8000
/ws/*           → localhost:8000
```

## Pitfall

If you add a path to apiRoutes or handle but the Python server returns 404 for it, Caddy will proxy the 404 response back. Always test locally first:

```bash
curl http://localhost:8000/new-endpoint
# Should return your expected response, not 404
```

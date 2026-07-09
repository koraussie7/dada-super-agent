# Caddy Routing Patterns

## handle vs handle_path

The single most common configuration mistake in this stack.

| Directive | What it does | When to use |
|-----------|-------------|-------------|
| `handle /path/* { ... }` | Matches requests starting with `/path/` and passes the **full original path** to the handler | Backends that expect the full path (FastAPI routers with `prefix="/path"`) |
| `handle_path /path/* { ... }` | Matches requests starting with `/path/` and **strips the matched prefix** before passing to handler | Static file servers where the files are at a subpath root |

### Critical: FastAPI + Caddy

FastAPI routers declare a `prefix`:

```python
router = APIRouter(prefix="/ai", tags=["AI"])
@router.post("/chat")  # → /ai/chat
```

The Caddy block MUST preserve the `/ai` prefix:

```caddyfile
# ✅ CORRECT — preserves /ai prefix
handle /ai/* {
    reverse_proxy localhost:8000
}
# The backend receives /ai/chat → matches FastAPI router

# ❌ WRONG — strips /ai prefix
handle_path /ai/* {
    reverse_proxy localhost:8000
}
# The backend receives /chat → FastAPI router prefix="/ai" doesn't match → 404
```

### Pitfall: `handle_path` with file-extension wildcards

When using `handle_path` with a glob pattern that matches file extensions, the **strip behavior** can silently break serving:

```caddyfile
# ❌ WRONG — handle_path /tg-upload* matches "/tg-upload.mp4"
#    but STRIPS the matched prefix "/tg-upload"
#    leaving ".mp4" as the path to serve
handle_path /tg-upload* {
    root * /var/www/privseai
    file_server
}
# → Caddy looks for /var/www/privseai/.mp4 → 404

# ✅ CORRECT — handle preserves the full path
handle /tg-upload* {
    root * /var/www/privseai
    file_server
}
# → Caddy looks for /var/www/privseai/tg-upload.mp4 → 200
```

**Rule**: `handle_path` is designed for directory prefixes (`/path/*` with trailing slash). Use `handle` when matching file-name patterns where the wildcard part is a file extension, not a subdirectory.

### Decision Tree

```
Is the backend a FastAPI router with a prefix?
  → YES → use handle (preserves path)
  → NO  → Is it serving static files from a subdirectory?
    → YES → use handle_path (strips prefix)
    → NO  → Is the matcher a file-name glob (e.g., /path*)?
      → YES → use handle (handle_path strips too much)
      → NO  → Does the backend expect the full path?
        → YES → use handle
        → NO  → use handle_path (default for most tools)
```

## Flutter SPA Routing with Caddy

### The Problem

A Flutter web app behind Caddy with TWO catch-all `handle` blocks:

```caddyfile
root * /var/www/privseai/build/web

handle {                   # ← catch-all #1
    file_server
}

handle /ai/* {             # ← specific (path match)
    reverse_proxy localhost:8000
}

# ... more handle_path blocks ...

handle {                   # ← catch-all #2 (SPA fallback)
    @not_file {
        not file
    }
    rewrite @not_file /index.html
    file_server
}
```

In Caddy v2, `handle` blocks are evaluated strictly by specificity order — path-matched blocks run before catch-alls. But when there are **two catch-alls** (no path matcher), only the **first one runs**. The second `handle` (SPA fallback) **never executes**.

Result: navigating to `/chat` or any Flutter route returns **404 from `file_server`** because no such file exists.

### The Fix

**Option A: Single catch-all with try_files logic (recommended)**

```caddyfile
root * /var/www/privseai/build/web

handle {
    try_files {path} /index.html
    file_server
}
```

This serves the file if it exists, otherwise falls back to `index.html` — handles both static files and SPA routes in one block.

**Option B: Ensure the first catch-all is the SPA fallback**

Move the SPA fallback before the `file_server` block, but keep in mind that `file_server` itself can serve 404 for missing files. Only one approach works reliably.

For Flutter apps that have no actual static routes (everything is a client-side route), use **Option A** exclusively.

### Verification

```bash
# Test static file serving
curl -sk https://domain.com/main.dart.js
# → 200 (file found)

# Test SPA routing — these should all return index.html content
curl -sk https://domain.com/chat
# → 200 (serves index.html, Flutter handles routing)

curl -sk https://domain.com/settings
# → 200 (index.html)

# Test API routing — these should not return index.html
curl -sk https://domain.com/ai/models
# → 200 (JSON, not HTML)
```

## Named Matcher Pattern (Multiple API Routes)

Instead of many individual `handle` blocks, use a single named matcher:

```caddyfile
@apiRoutes path /ai/* /health /opencode/* /blockchain/* /leaderboard/* /loops/* /minima/* /ws/* /home/* /couple* /commerce/* /api/* /messages/* /auth/* /point/* /isek/* /food/* /taxi/* /massage/* /hyperspace/* /wallet/* /supplier/* /videos/* /uploads/* /app/*
handle @apiRoutes {
    reverse_proxy localhost:8000
}
```

This is cleaner and easier to maintain — add/remove paths from one line instead of adding/removing whole blocks.

### When to use named matchers vs individual handles

| Pattern | When | Trade-off |
|---------|------|-----------|
| Individual `handle /path/*` | Different backends per path (mixed static/API) | Verbose but explicit |
| Named matcher `@apiRoutes` | All paths go to the same backend | Cleaner but all-or-nothing |
| Hybrid | Named matcher for main backend + individual for exceptions | Best of both |

## Multi-Domain Proxy to Single Backend

When multiple domains serve the same backend app:

```caddyfile
privseai.com {
    root * /var/www/privseai/build/web
    handle /ai/* { reverse_proxy localhost:8000 }
    # ... other handles ...
    handle { try_files {path} /index.html; file_server }
}

muhantube.com {
    @apiRoutes path /ai/* /health /home/* /api/* /blockchain/* /leaderboard/* /loops/* /v1/*
    handle @apiRoutes {
        reverse_proxy localhost:8000
    }
    handle {
        respond "muhantube.com"
    }
}
```

Each domain block is independent — route config does NOT carry over between domains.

### Common pitfalls

- **Adding routes to one domain doesn't affect another.** If `privseai.com` has `/ai/*` but `muhantube.com` doesn't, the latter returns 404/fallback for AI requests.
- **muhantube.com behind Cloudflare** often manifests as HTTP 525 (SSL handshake failure) when the domain is missing from Caddy entirely. 525 is Caddy's way of saying "I don't know this domain" — not a backend error.
- **`curl --resolve` is essential for testing**: `curl -sk --resolve muhantube.com:443:127.0.0.1 https://muhantube.com/path` bypasses DNS/Cloudflare and tests Caddy directly.

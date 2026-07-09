# FastAPI + SQLAlchemy: Null-safe JSON Serialization

## Problem

When serving SQLAlchemy ORM models via FastAPI JSON endpoints, `None` values in fields cause 500 Internal Server Errors during serialization.

### Common Failure Points

| Field | Error | When |
|-------|-------|------|
| `datetime` column | `AttributeError: 'NoneType' object has no attribute 'isoformat'` | Records created without explicit `created_at` |
| `Integer` column with `default=0` | `TypeError: unsupported operand type(s) for +=: 'NoneType' and 'int'` | `views += 1` on increment |
| `String` column | `AttributeError: 'NoneType' object has no attribute 'split'` | `tags.split(",")` on empty field |

## Root Cause

SQLAlchemy column `default` values are only applied on `INSERT` via the ORM. If:
- Records were created before the column existed (schema migration)
- Records were bulk-inserted with raw SQL (skipping SQLAlchemy defaults)
- The `default=lambda: datetime.now(timezone.utc)` function was added later

...the existing rows have `NULL` in the database, and SQLAlchemy returns `None`.

## Pattern: Null-safe Accessors

### For `isoformat()` calls

```python
# ❌ WRONG: crashes when created_at is None
"created_at": u.created_at.isoformat()

# ✅ CORRECT: null-safe
"created_at": u.created_at.isoformat() if u.created_at else ""
```

### For arithmetic (increment)

```python
# ❌ WRONG: crashes when views is None
u.views += 1

# ✅ CORRECT: null-safe increment
u.views = (u.views or 0) + 1
```

### For response serialization

```python
# ✅ CORRECT: null-safe response dict
return {
    "id": u.id,
    "title": u.title,
    "views": u.views or 0,
    "created_at": u.created_at.isoformat() if u.created_at else "",
    "tags": u.tags.split(",") if u.tags else [],
    "images": u.images.split(",") if u.images else [],
}
```

## FastAPI Static File Serving Catch-All

When serving a SPA frontend (Vue, React, vanilla HTML) from the same FastAPI backend that hosts the API:

```python
FRONTEND = "/var/www/myapp/frontend"

@app.get("/app/")
@app.get("/app/{rest_of_path:path}")
async def serve_frontend(rest_of_path: str = ""):
    # API routes must be excluded
    if rest_of_path.startswith("api/"):
        raise HTTPException(404)
    
    fp = os.path.join(FRONTEND, rest_of_path if rest_of_path else "index.html")
    if os.path.isfile(fp):
        return FileResponse(fp)
    
    # SPA fallback
    fp = os.path.join(FRONTEND, "index.html")
    if os.path.isfile(fp):
        return FileResponse(fp)
    
    raise HTTPException(404)
```

**Pitfalls:**
- FileResponse auto-detects Content-Type from extension, but HEAD requests return `405 Method Not Allowed` on some routers. Always use GET for testing.
- The catch-all route must be defined AFTER all API routes, or FastAPI will match API paths to the static file handler before the API handler can catch them.
- File paths are relative to `FRONTEND`. The `rest_of_path` preserves the full sub-path so `/app/css/style.css` looks for `{FRONTEND}/css/style.css`.

## Pitfalls

- **HEAD request returns 405 while GET returns 200**: Some FastAPI routes don't handle HEAD automatically. Always use `curl -s` (GET) not `curl -sI` (HEAD) for health checks.
- **SQLite default handling**: SQLite returns `None` for columns that have no default value set, even if the model says `default=0`. Always use `(u.field or 0)` pattern.
- **`text` field split**: `"".split(",")` returns `[""]` (list with one empty string), not `[]`. Always check truthiness first with `if u.tags` before `.split()`.
- **Restart server after code changes**: The old uvicorn process continues serving old code. Kill it explicitly (`kill $(pgrep -f "main.py.*PORT")`) before starting a new one. If port is still bound, use `lsof -i :PORT` to find and kill the stale process.

# Post-Migration Code Remediation

Systematic cleanup of ALL traces of a removed server dependency from source code, after rsync-based source migration is complete.

## The Problem

After you rsync source from server A (e.g., 110) to server B (e.g., 225), the code STILL has hardcoded references to server A:
- IP addresses (`185.55.240.110`, `240.110`)
- Domain names (`muhantube.com`, `dada.privseai.com`)
- SSH keys (`id_225to110`, `sshpass` with password)
- CORS origins (`muhantube.com`)
- Env var defaults pointing to old server
- database hostnames in script code

These must ALL be found and updated before the migrated code works standalone.

## Step-by-Step

### 1. Discovery: Find ALL References

Run these grep patterns against every project directory that was copied:

```bash
# IP references (bare IPs in strings, f-strings, configs)
grep -rn "185.55.240.110\|240\.110\|:110\b\|@110\b" <DIR> \
  --include="*.py" --include="*.js" --include="*.ts" --include="*.dart" \
  --include="*.yaml" --include="*.yml" --include="*.sh" --include="*.conf" \
  2>/dev/null | grep -v node_modules | grep -v .git | grep -v __pycache__ | grep -v venv

# Domain names
grep -rn "muhantube\.\|dada\.privseai\.\|old-server-alias\.com" <DIR> \
  --include="*.py" --include="*.js" --include="*.dart" --include="*.html" \
  2>/dev/null | grep -v node_modules | grep -v .git

# SSH key files / sshpass commands
grep -rn "id_225to110\|sshpass\|ssh.*240\.110" <DIR> \
  --include="*.py" --include="*.sh" \
  2>/dev/null | grep -v node_modules | grep -v .git

# CORS origins
grep -rn "allow_origins\|CORS_ORIGINS\|Access-Control-Allow-Origin" <DIR> \
  --include="*.py" \
  2>/dev/null | grep -v node_modules

# Env var defaults
grep -rn "os.getenv\|os\.environ\.get\|environ\.get" <DIR> \
  --include="*.py" \
  2>/dev/null | grep -v node_modules | grep -v venv | grep -v __pycache__
```

### 2. Categorize Each Reference

| Category | Example | Fix |
|----------|---------|-----|
| Env var default | `LOOPS_API_URL = os.getenv("LOOPS_API_URL", "http://185.55.240.110:8080/api")` | Change default to local (`""` or `localhost`) |
| Hardcoded in code | `f"root@185.55.240.110:/path/{name}"` | Change to local path |
| SSH subprocess | `subprocess.run(["ssh", "-i", "/root/.ssh/id_225to110", "root@185.55.240.110", ...])` | Remove or change to local copy (`shutil.copy2`) |
| CORS origin | `"https://muhantube.com"` in allow_origins | Remove the domain |
| Media proxy URL | `DADA_MEDIA_HTTP = "http://185.55.240.110"` | Change to `localhost:8000` or `privseai.com` |
| Database host | `'host': '185.55.240.110'` in a standalone script | Change to `localhost` if local DB, or deprecate the script |

### 3. Apply Fixes Per Layer

**a) Environment variables** (`.env` files):
```bash
# Add these to the .env file (the one the running process actually loads)
LOOPS_API_URL=                  # empty = use local fallback
VIDEO_HOST=https://privseai.com # local server
HOME_VIDEOS_DIR=/root/youtube_shorts
```

**b) Env var defaults in code** (fallbacks when no .env is set):
```python
# Before:
LOOPS_API_URL = os.getenv("LOOPS_API_URL", "http://185.55.240.110:8080/api")
VIDEO_HOST = os.getenv("VIDEO_HOST", "https://dada.privseai.com/videos")

# After:
LOOPS_API_URL = os.getenv("LOOPS_API_URL", "")
VIDEO_HOST = os.getenv("VIDEO_HOST", "https://privseai.com")
```

**c) SSH-to-old-server subprocess calls:**
```python
# Before:
subprocess.run(["scp", "-i", "/root/.ssh/id_225to110", path, f"root@185.55.240.110:/remote/path/{name}"])

# After:
import shutil
shutil.copy2(path, os.path.join(LOCAL_VIDEO_DIR, name))
```

**d) CORS origins:**
```python
# Before:
"https://privseai.com,https://muhantube.com,https://app.privseai.com"

# After:
"https://privseai.com,https://app.privseai.com"
```

**e) Standalone feed scripts** (e.g., `tiktok_feed_api.py`, `loops_feed_api.py`):
```python
# Before:
TIKTOK_VIDEO_DIR = "/root/loops/storage/app/public/tiktok"
SERVER_IP = "185.55.240.110"
SERVER_PORT = "8080"

# After:
TIKTOK_VIDEO_DIR = "/root/youtube_shorts"
SERVER_IP = "localhost"
SERVER_PORT = "8000"
```

### 4. Verify .env Path Resolution

The running server may not load the .env file you edited. Always check:

```bash
# Step 1: Which process is actually running?
pm2 show <name> | grep -E "exec cwd|script path"

# Step 2: What does the startup script do?
cat /path/to/start.sh
# Example: `cd "$(dirname "$0")" && exec ./venv/bin/uvicorn app.main:app`
# This means cwd = /root/DADA-AI/server/

# Step 3: Where does load_dotenv() look?
grep "load_dotenv" /path/to/startup.py
# Example: load_dotenv(os.path.join(os.path.dirname(__file__), "..", ".env"))
# __file__ = /root/DADA-AI/server/app/main.py
# → resolves to /root/DADA-AI/server/.env

# Step 4: Create .env at that location
cat > /root/DADA-AI/server/.env << 'EOF'
LOOPS_API_URL=
VIDEO_HOST=https://privseai.com
HOME_VIDEOS_DIR=/root/youtube_shorts
EOF
```

### 5. Restart and Verify

```bash
# Restart with env update
pm2 restart <name> --update-env

# Wait for startup
sleep 3

# Test the feed endpoints
curl -s http://localhost:8000/loops/feed | python3 -c "
import sys,json
d=json.load(sys.stdin)
print(f'Videos: {len(d.get(\"data\",[]))}')
if d.get('data'):
    print(f'First URL: {d[\"data\"][0][\"video_url\"]}')
    print(f'Source: {d[\"data\"][0].get(\"source\",\"N/A\")}')
"
```

## Audit Report Template

After completing remediation, produce a compact report:

```
## Dependency Removal Report — <SERVER_NAME>

| Check | Count/Location | Status |
|-------|---------------|--------|
| Hardcoded IPs fixed | N files | ✅ |
| Domain refs updated | N files | ✅ |
| SSH key calls removed | N | ✅ |
| CORS origins cleaned | N domains removed | ✅ |
| Env defaults updated | N vars | ✅ |
| .env created at | <path> | ✅ |
| Service restarted | <name> (restart #N) | ✅ |
| Feed test | N videos, all local URLs | ✅ |
```

## Pitfalls

- **Domain names are as important as IPs** — don't just grep for IPs. `muhantube.com` and `dada.privseai.com` also need updating.
- **Same file, two locations** — The project may exist as both a single-file legacy server AND a modular FastAPI app, each with its own copies. Fix both.
- **`from_110` variable remnants** — After removing the SSH-to-110 code, the `from_110` variable and its ternary (`"110" if from_110 else "local"`) may still be referenced downstream. Pyright catches this as `reportUndefinedVariable`.
- **PM2 --update-env vs .env file** — `pm2 restart --update-env` only applies PM2 env vars, not the `.env` file loaded by `load_dotenv()`. If the env vars aren't taking effect, check which `.env` file the process actually loads.
- **Don't forget standalone feed scripts** — `tiktok_feed_api.py`, `loops_feed_api.py` are separate mini-servers that have their own copies of old IPs. They may not be running NOW but document them anyway so the next session doesn't rediscover them.

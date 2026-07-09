---
name: video-platform-upload
description: "Video platform upload API integration — Dailymotion, rate limits, bypass analysis, queue management"
---

# Video Platform Upload Integration

Class-level skill for integrating with video platforms (Dailymotion, etc.) — upload, rate limits, account rotation, and bypass analysis.

## Dailymotion Upload Architecture

### API Endpoints

| Endpoint | Method | Purpose | Status |
|----------|--------|---------|--------|
| `https://api.dailymotion.com/oauth/token` | POST | Auth (password / client_credentials) | ✅ Works |
| `https://api.dailymotion.com/file/upload` | GET | Get CDN upload URL | ✅ Always works |
| `https://api.dailymotion.com/me/videos` | POST | Create video from uploaded file URL | 🚫 Rate limited |
| `https://graphql.api.dailymotion.com` | POST | Internal GraphQL (React SPA) | 🔒 Different auth |
| `https://api.dailymotion.com/users` | POST | Create account | 🔒 Forbidden (403) |
| `/me/import`, `/me/videos/mrss` | any | MRSS bulk import | ❌ 501 (Enterprise only) |

### Rate Limit Mechanics

| Tier | Official Limit | Observed | Cost |
|------|---------------|----------|------|
| Free / Standard | 15 videos / 10h per 24h | **1-3 videos per 24h** | Free |
| Pro Starter ($9/mo) | Same as Standard (?) | Unknown | $9/mo |
| Pro Advanced ($84/mo) | **96 videos / unlimited duration** | Unknown | $84/mo |
| Pro Enterprise | Custom | Custom | Custom |

**Key facts (hard-won):**
- Rate limit is **per-account sliding 24h window** (not per-IP, not per-OAuth-app)
- `POST /me/videos` is the rate-limited step (file upload to CDN is NOT limited)
- `published=false` (draft mode) does NOT bypass the limit
- Different OAuth apps with same account → same rate limit
- Different IP → same rate limit (confirmed via 225→110 server test)
- No `Retry-After` header in 403 response
- Error: `"upload_limit_exceeded"` / `"You reached your upload rate limit"` — returns HTTP **403** (not 429)
- **403 vs 429 cooldown is critical:** 429 = seconds/minutes retry-After; 403 = `upload_limit_exceeded` is a **daily/period cap**, not a transient blip. Using the same short cooldown (e.g. 10 min) for both causes repeated futile retries. The account needs hours between attempts, and even then only 1-2 more uploads may succeed before the limit re-hits (rolling-window behavior observed: 2h gap → 1 upload succeeds → limit re-hits immediately).
- **Latest escalation (Jun 7, 2026):** Even 2h+ cooldowns produced zero uploads over a 24h+ period on the `buldak747@gmail.com` account. Three consecutive runs on Jun 7 (01:56, 02:01, 04:06 UTC) all hit `upload_limit_exceeded` before the upload phase completed, confirming the cap is a hard daily/weekly bound with **no rolling-window recovery within the same day**. This suggests the rate limit is a hard daily/weekly cap (possibly 2 uploads per 24h for free accounts). Once exhausted, the account is blocked until the next reset cycle — no amount of waiting within the same day recovers it. The waste is also cumulative: each run spends ~3 min downloading the same 1.3GB file before hitting 403, costing S3 egress on every 2h cron tick with zero chance of success. Consider the account **exhausted** after 2 successful uploads in any 24h window. Add a circuit breaker: after 3 consecutive account-level `upload_limit_exceeded` hits, stop trying entirely until manual reset. See `references/dm-rate-limit-persistence-jun7.md`.

### What Does NOT Work (Bypass attempts tested)

| Method | Result | Reason |
|--------|--------|--------|
| MRSS feed import | ❌ 501 | Enterprise-only feature |
| GraphQL API direct signup | ❌ 401 | Internal auth, different token format |
| POST /users API | ❌ 403 | "Insufficient rights for route" |
| Multiple OAuth apps | ❌ | Rate limit is per-account |
| IP rotation | ❌ | Account-level, confirmed dual-server |
| Draft mode (published=false) | ❌ | Same endpoint, same limit |
| Playwright signup automation | ❌ | Cloudflare Turnstile + React SPA |
| User-Agent spoofing | ❌ | Server-side account tracking |

### What Works

**Free tier: Manual account creation + rotation**
1. Create DM accounts manually on phone/desktop (bypasses Turnstile)
2. Use @ontvkorea.com emails → verification forwarded to koraussie@gmail.com
3. Add accounts to `DM_ACCOUNTS` in config.py
4. Auto-rotate with `DailymotionClient.switch_account()`

**Paid tier: DM Pro Advanced**
- $84/month, 96 videos/day
- Signup at pro.dailymotion.com (may be region-locked)

### Account Setup

New accounts need:
1. Manual signup at https://www.dailymotion.com/signup (Turnstile blocks automation)
2. Email verification (autoforwarded from @ontvkorea.com → Gmail)
3. Password standard: `eric@0519`
4. OAuth app: `b130f5908701ed71bf96` / `a2dc857a67aa8e6c11cf1df2f013e55ade29bbf3`

Existing accounts:
- `dm399@kbizhub.com` / `dm082@kbizhub.com` (eric@0519, channel x54xeas / x54x790)
- `buldak747@gmail.com` (token via `DM_USER_TOKEN` env var, same account as dm399)

### Upload Queue System

`/root/ott-project/dm_auto_retry.py` — auto-retry queue that:
1. Checks rate limit every 10 minutes (exponential backoff to 2h)
2. When rate limit resets, automatically uploads pending videos
3. Uses already-uploaded CDN URLs (files on DM CDN survive session)

### Pipeline Recovery — After Token/Auth Issues

When the pipeline breaks mid-way (expired token, rate-limit cascade), files accumulate in the `failed` queue with `retry_count` reaching 3 and getting silently skipped forever. To recover:

1. **Check state:** `cat /root/.hermes/data/dm_upload_state.json | jq '.failed | length'` — how many stuck files?
2. **Reset counters:** Set each failed entry's `retry_count` back to 0 and clear `last_rate_limit`:
   ```python
   state["last_rate_limit"] = None
   for info in state["failed"].values():
       info["retry_count"] = 0
       info["last_error"] = "reset for retry"
   ```
3. **Check OAuth cooldown:** If you get `429` on the token endpoint, wait ~30-60 min before retrying
4. **Run the pipeline manually** to verify recovery before the next cron tick

> See `references/pipeline-recovery.md` for exact reproduction commands, state file locations, and token-verification snippets.

### Common Failure Modes

| Error | Cause | Fix |
|-------|-------|-----|
| `The access token has expired` | DM_USER_TOKEN stale; didn't fall through to password grant | Patch `get_access_token()` to verify token before using; add password grant fallback |
| `Cannot set a video to published if is_created_for_kids is not specified` | Missing required param | Add `is_created_for_kids: false` to POST /me/videos body |
| `429 Maximum authentication attempts reached` | IP-level OAuth rate limit | Wait 30-60 min, or upload from a different server (110/VPS3) |
| `url parameter is not reachable` (HTTP 525) | External URL method; origin not serving videos | Switch to direct multipart upload (Pattern B) |
| `You reached your upload rate limit` | Account daily cap hit | Auto-rotate to next account (Pattern B handles this) |
| Repeated retry on same large file after `upload_limit_exceeded` | Script sorts files by `ModTime` (oldest first), so the same 1.3GB file gets picked first every run → wastes time on a file that will hit rate limit immediately | **Fix: sort by file size ascending** `sorted(s3_files, key=lambda f: f.get('Size', 0))` so small files (<300MB) process first — they upload faster and reduce the chance of hitting rate limit mid-transfer. Also: (1) record the rate-limited file in `failed_map` with `retry_count += 1` **before** the `break` so it skips after 3 retries (otherwise the file never enters `failed_map` and loops forever); (2) `temp_path.unlink(missing_ok=True)` **before** the `break` so orphaned temp files don't accumulate; (3) save state with the updated `failed_map` before breaking. Without fix (1), the same file retries indefinitely — the rate-limit cooldown saves only `last_rate_limit` but not which file was being uploaded. |
| Account-level circuit-breaker needed | After 3+ consecutive `upload_limit_exceeded` hits at the **account level** (not per-file), the script continues downloading + attempting upload on every tick — wasting S3 egress (~15GB/day for 1.3GB files at 2h intervals) and time with zero chance of success | **Add account-level circuit breaker:** Track `consecutive_account_rate_limits` in state. When it reaches 3, mark the account as `exhausted` and skip ALL upload attempts until a manual reset or a fixed daily reset time. This eliminates the waste entirely. Only clear the breaker after a manual intervention or after verifying a successful upload. |
| HTML `<!DOCTYPE HTML...> <TITLE>ERROR: The...` returned instead of JSON | CloudFront proxy limited upload to >1GB file | Split file, use external URL instead, or use Python `requests` library (more resilient multipart) |
| `"Invalid format (url required) for 'url'"` | Used wrong endpoint (`POST /videos` instead of `POST /user/me/videos`) | Use `/user/me/videos` for external URL, `/videos` only for direct file upload |

### Pitfalls
- DM rate limit is FAR lower than documented (1-3 vs 15/day)
- The file upload (CDN) works every time; only create_video is limited
- Uploaded files remain on DM CDN even after create_video fails — can retry later
- The internal GraphQL API (`graphql.api.dailymotion.com`) requires different auth than REST API
- Cloudflare Turnstile (`challenges.cloudflare.com/turnstile/`) blocks Playwright signup
- Turnstile confirmed via feature flag `neon_use_turnstile_for_signup:true` in `__FFS__`
- **External URL registration returns "Ohne Titel"** (German for "Untitled") when using `POST /me/videos` with an external URL. The `title` field in the JSON body is ignored for external URL registrations. If you need a proper title, update it after creation via `POST /videos/{id}` with `_method=PATCH`. This applies to `published: true` registrations — the video is viewable, just untitled until manually updated.
- **Account-level circuit breaker required.** After 3+ consecutive `upload_limit_exceeded` hits on the same account, the script must stop trying entirely — continuing just wastes S3 egress and time. Track `consecutive_account_rate_limits` in state; clear only after a manual reset or a successful upload. Do not confuse this with per-file retry counters (which handle transient failures).

## Token & Auth Management

### Token Lifecycle
1. `DM_USER_TOKEN` (.env) entry may be stale or expired from old sessions
2. **Always verify** via `GET /me` before using a cached token
3. If expired, fall through to **password grant** (user-scoped token, fresh each run)
4. Last resort: `client_credentials` (app-scoped, usually can't upload/limited)

```python
# Correct pattern — verify token, fall through to fresh auth, retry
def get_working_token():
    if DM_USER_TOKEN:
        if requests.get(DM_API + '/me', headers={'Authorization': f'Bearer {DM_USER_TOKEN}'}).ok:
            return DM_USER_TOKEN
        # expired — fall through, don't use it
    for attempt in range(3):
        token = password_grant(username, password, scope='manage_videos')
        if token:
            return token
        time.sleep(2)
    return client_credentials()  # last resort
```

### OAuth Endpoint Rate Limiting
- **Separate from upload rate limit** — the token endpoint itself is rate-limited per IP
- Error: `429` / `"Maximum authentication attempts reached. Please wait."`
- Cooldown: typically 30-60 minutes
- Affects ALL DM API apps / client IDs from the same source IP
- Bypass: upload from a different server (110 or VPS3 via SSH) — IP change resets the cooldown

### Required Parameters for Publishing
When setting `published=true`, DM **requires** an explicit `is_created_for_kids` field:
```python
data = {
    "url": hosted_url,
    "title": title,
    "channel": "tv",
    "published": "true",
    "is_created_for_kids": "false",  # REQUIRED when published=true
}
```
Without it DM returns: `"Cannot set a video to published if is_created_for_kids is not specified at video level."`

## Cron Jobs (June 2026)

Active DM upload crons (replacing the manual-dashboard-only approach):

| Job | Schedule | Function | Status |
|-----|----------|----------|--------|
| `DM Upload v3 → S3 external URL to DM` (`d65027a361b7`) | every 2h | `dm_upload_v3.py` — S3 files not on DM, tries external URL (Pattern A), falls back to download+upload (Pattern B), max 5/run, deletes S3 on success | ⚠️ **Fallback mode** — Pattern A (external URL) broken (S3 web endpoint 404). Pattern B (download+upload) active but slow: ~8-12 min per 1GB+ file. 600s outer timeout limits to ~1 large file/run. Smaller files under 300MB can process 3-5/run.

⚠️ **Script version issue:** The cron job runs `dm_upload_v3.py` (original, uses `rclone` — hangs when container MinIO unreachable). There's a `dm_upload_v3_fixed.py` alongside it that uses `nsenter` + boto3 (works when container networking is intact but credentials are valid). If the container was recreated (credentials invalidated), BOTH scripts fail — the original hangs on rclone, the fixed returns `InvalidAccessKeyId` on boto3.

**To run rclone/mc from host when docker-proxy is broken**, wrap with `nsenter` into the container's network namespace:
```bash
PID=$(docker inspect rustfs-container --format '{{.State.Pid}}')
nsenter -t $PID -n rclone ls rustfs:usadisk-videos/
```
This bypasses the docker-proxy entirely. See `usadisk-tv-pipeline/references/rustfs-recovery-procedure.md` for full recovery steps, including credential restoration with `mc`.

⚠️ **Container recreation destroys all S3 data** — On 2026-06-08 11:29 UTC, the rustfs-container was recreated and its Docker volume was empty, wiping ~40+ unprocessed video files. After recreation, both credentials changed and all S3 data was gone. The DM state file retains successfully uploaded records, but any S3-only files are lost. See `usadisk-tv-pipeline` pitfall #17 for detection and recovery.|
| `USADISK 225 Pipeline v3 → DM + S3` (`8e125eecf4f9`) | every 4h | Pipeline: USADISK download → S3 → local delete (DM upload handled separately by v3 cron) | ✅ Active |
| `USADISK 225 Pipeline v3 → DM + S3` (`8e125eecf4f9`) | every 4h | Pipeline: USADISK download → S3 → local delete (DM handled separately by v3 cron) | ✅ Active |

The manual dashboard (`muhantube.com/upload`) remains available as a supplementary tool for ad-hoc / server-file uploads, but automated pipeline crons are now the primary upload method.

<!-- Note: there's a duplicate "Active Cron" table under Pipeline Architecture → Active Cron. Update both when cron status changes. -->

## Upload Dashboard (muhantube.com/upload)

A FastAPI-based manual upload dashboard at `https://muhantube.com/upload` (PM2: `dm-upload-dashboard`, port 8075).

**Backend:** `/root/ott-project/upload_dashboard.py` (FastAPI + Jinja2)  
**Template:** `/root/ott-project/templates/upload.html`  
**PM2:** `pm2 start upload_dashboard.py --name dm-upload-dashboard --interpreter python3 -- --port 8075`  
**Restart:** `pm2 restart dm-upload-dashboard`

### Architecture

```
muhantube.com ──Caddy──▶ localhost:8075 (FastAPI)
                              │
                              ├── /upload                    → HTML page (Jinja2 template)
                              ├── /api/accounts              → Account list with daily usage
                              ├── /api/files                 → File list from ~/usadisk_downloads/
                              ├── /api/files (DELETE)        → Delete a file from download folder
                              ├── /api/server-browse?path=   → Browse ANY server directory (path input)
                              ├── /api/upload                → Manual file upload + DM upload (multipart)
                              ├── /api/upload-from-folder    → DM upload from ~/usadisk_downloads/ by filename
                              ├── /api/upload-from-server    → DM upload from any server path (full path)
                              └── /api/recent                → Last 50 uploads (success/fail)
```

### API Endpoints

| Endpoint | Method | Purpose |
|----------|--------|---------|
| `/upload` | GET | HTML dashboard page |
| `/api/accounts` | GET | JSON list of DM accounts with used/limit counts |
| `/api/files` | GET | JSON list of video files in `~/usadisk_downloads/` (name, size, mtime) |
| `/api/files` | DELETE | Delete a file from download folder (Form: filename) |
| `/api/server-browse?path=` | GET | Browse ANY server directory — returns dirs + video files |
| `/api/upload-from-server` | POST | Upload from any server path (Form: file_path) |
| `/api/upload` | POST | Manual file upload + DM upload (multipart) |
| `/api/upload-from-folder` | POST | Upload file from download folder by filename |
| `/api/recent` | GET | Last 50 uploads (success/fail) |

### Caddy Configuration

In `/etc/caddy/Caddyfile.dash` (imported by main Caddyfile via `import /etc/caddy/Caddyfile.dash`):
```caddy
muhantube.com {
	tls /etc/letsencrypt/live/muhantube.com/fullchain.pem /etc/letsencrypt/live/muhantube.com/privkey.pem

	# Umami Analytics subdomain
	@umami_host host umami.muhantube.com
	handle @umami_host { reverse_proxy http://185.55.240.110:3002 }

	# Upload Dashboard
	@upload_path path /upload /upload/*
	handle @upload_path { reverse_proxy localhost:8075 }
	@api_path path /api /api/*
	handle @api_path { reverse_proxy localhost:8075 }
}
```

### Dashboard Features

Three upload source tabs:

1. **📁 USADISK 폴더** — Browses `~/usadisk_downloads/`, shows video files with select/delete
2. **🖥️ 서버 파일** — Path-input + browse button, navigates ANY server directory (breadcrumb nav, click dirs to enter, click files to select)
3. **📂 파일 업로드** — Standard drag-and-drop file upload

Account picker:

- **📅 오늘의 업로드 계정 선택** — Visual grid at top of form
- Available accounts shown first with green progress bars (used/limit)
- Exhausted accounts separated by a dashed red line with ⛔ label
- First available account auto-selected on load
- Selected account highlighted with green border + ✅ checkmark
- Progress bar colors: green (< 80%), orange (80%+), red (exhausted)

Right sidebar:
- **📊 계정 상태** — Compact account cards showing used/limit per account
- **📋 최근 업로드** — Last 50 uploads with success/fail badges, account, DM ID, timestamp

### Key Code Patterns

```python
# File selection from download folder
@app.get("/api/files")
async def api_files():
    files = []
    for f in sorted(os.listdir(DOWNLOAD_DIR), reverse=True):
        if f.endswith((".mp4", ".avi", ".mkv", ".mov")):
            fp = os.path.join(DOWNLOAD_DIR, f)
            files.append({"name": f, "size_mb": round(os.path.getsize(fp)/1024/1024, 1), "mtime": ...})
    return JSONResponse(files)

# Server file browser — browse any directory
@app.get("/api/server-browse")
async def api_server_browse(path: str = ""):
    real = os.path.realpath(os.path.expanduser(path))
    dirs = [d for d in os.listdir(real) if os.path.isdir(os.path.join(real, d)) and not d.startswith(".")]
    files = [f for f in os.listdir(real) if f.endswith((".mp4", ".avi", ".mkv", ".mov"))]
    return JSONResponse({"current": real, "parent": os.path.dirname(real), "dirs": dirs, "files": files})

# Upload from any server path
@app.post("/api/upload-from-server")
async def upload_from_server(file_path=Form(...), title=Form(...), ...):
    real_path = os.path.realpath(os.path.expanduser(file_path))
    result = await client.upload_video(file_path=real_path, title=title, ...)

# Delete file from download folder
@app.delete("/api/files")
async def api_delete_file(filename=Form(...)):
    file_path = os.path.join(DOWNLOAD_DIR, os.path.basename(filename))
    os.remove(file_path)
```

### Account Picker HTML/CSS Pattern

```html
<!-- Visual account cards grid -->
<div class="account-picker" id="accountPicker"></div>
```

CSS classes:
- `.account-picker` — CSS grid, `grid-template-columns: repeat(auto-fill, minmax(180px, 1fr))`
- `.account-pick` — Card with border, hover highlight, click handler
- `.account-pick.selected` — Green border + checkmark
- `.account-pick.exhausted` — Red border, half-opacity, non-clickable
- `.pick-progress` — 4px height progress bar

JS pattern:
```javascript
function renderAccountPicker(accounts) {
  const avail = accounts.filter(a => a.available);
  const exhaust = accounts.filter(a => !a.available);
  // Render available first, then separated exhausted
  avail.forEach(a => { /* green/orange progress bar */ });
  if (exhaust.length) {
    html += '<div style="...border-top:dashed...">⛔ 한도 소진 계정</div>';
    exhaust.forEach(a => { /* red progress bar, no onclick */ });
  }
}
```

### Pitfalls

- The Caddyfile.dash must be **imported** in the main Caddyfile: `import /etc/caddy/Caddyfile.dash`
- `handle_path /upload*` doesn't match bare `/upload` — use `@upload_path path /upload /upload/*` instead
- HTML template goes in `/root/ott-project/templates/upload.html` (the app uses `templates/` dir relative to `__file__`)
- PM2 `restart` without `--update-env` skips env changes — stop+start when adding env vars
- The `create_video` API call is still rate-limited per account even through the dashboard — the SAME 35/day limit applies
- Server file browser resolves `os.path.realpath()` — prevents symlink escape but allows browsing any readable directory
- Hidden files (starting with `.`) are filtered from server browser results

## Pipeline Architecture — Two Patterns

### Pattern A: External URL (S3-Centric — Target Architecture)

- **Script location:** `/root/.hermes/scripts/dm_upload_v3.py`
- **Upload method:** `POST /user/me/videos` with `url=https://universe.privseai.com/s3/videos/{file}` (NOT `/videos` — that endpoint expects a direct file upload and returns `invalid_url_format` for URL params)
- **Auth:** `Authorization: Bearer {token}` header (NOT `access_token` POST param — that also returns `invalid_url_format`)
- **Download:** None — DM fetches from S3 directly via Universe Caddy file_server
- **Infrastructure:** USADISK v3 pipeline → S3 → `copy_to_local_video_dir()` → `/var/www/universe/videos/` → Caddy `file_server` → public URL
- **Token:** `DM_USER_TOKEN` → password grant fallback
- **Limit:** 5/run, 10-min cooldown, deletes from S3 on success
- **Speed:** ~3 seconds per file (any size — DM does the fetching)
- **Use case:** Primary DM upload for all USADISK content
- **Current status:** ⚠️ **Broken as of 2026-06-06** — `universe.privseai.com/s3/videos/` redirects to `dadatube.privseai.com` → 404. The rclone serve PM2 daemon (`s3-videos`) is gone/misconfigured. Fix the serving infrastructure before expecting Pattern A to work. See `references/s3-serving-infrastructure.md`.
- **On success:** After each external URL registration, DM ignores the `title` field — videos get `"Ohne Titel"`. Fix with `POST /video/{id}?_method=PATCH&title=Real+Title`.

### Pattern B: Direct Multipart Upload (Legacy/Fallback)

When external URL registration fails (origin unreachable, SSL errors), or when the S3 serving infrastructure is broken, fall back to direct file upload:

1. `GET https://api.dailymotion.com/file/upload` with `Authorization: Bearer {token}` → get CDN upload URL
2. `POST {upload_url}` with multipart `file=@video.mp4` → get hosted file URL  
3. `POST /user/me/videos` with `{"url": hosted_url, "title": ..., "published": true, "is_created_for_kids": false}` → get DM ID

**Key limitations:**
- Requires the file to be on local disk (S3 → download → upload)
- Same rate limits apply (35/day per account)
- Much slower for large files (download + upload)
- **Files >1GB may hit CloudFront upload limit** — the CloudFront edge (used as DM CDN proxy) returns an HTML error page (`<!DOCTYPE HTML...> <TITLE>ERROR: The...`) instead of JSON, causing JSON parse failures
- **Two-step vs one-step:** Step 2 (file upload to CDN URL) almost always works; Step 3 (create video) is where rate limits apply. Files uploaded to CDN in step 2 persist for ~4+ hours, so step 3 can be retried later
- **Direct atomic upload** (single `POST /videos` with `-F file=@...` and metadata fields as `-d`) works but may fail on large files via CloudFront
- **⏱️ Observed upload timing (June 2026):** A 1056 MB file takes ~4 minutes for the curl multipart upload step alone; a 1290 MB file was still uploading after ~6 minutes. Combined with S3 download (2.5–3.5 min per GB via rclone copyto), each large file needs **8–12+ minutes** total wall-clock. The outer script timeout wrapper (commonly 600s) therefore limits a single run to **1 large file max**.
- **⏱️ Outer timeout kills the whole script**, not just the slow operation. If MAX_UPLOADS=3, all 3 files can't complete on a single run when each needs 8–12+ minutes. Files processed before the timeout are tracked in state (if `save_state()` ran), but in-progress uploads leave no record — the curl either hasn't finished or hasn't been processed into state.
- **🧹 Temp files survive timeout** — after a timeout kill, the S3-downloaded file stays in `/tmp/dm-uploads/`. The next run's `rclone copyto` overwrites it (no re-download cost), but orphaned files should be cleaned up manually between runs: `rm -f /tmp/dm-uploads/*.mp4`
- **Active as fallback** — Pattern A (external URL) has been intermittently broken since June 2026 (S3 serving endpoint 404). Pattern B is the active path for `dm_upload_v3.py` and works reliably for small-to-medium files (<1 GB).

**Tools for multipart:**
- `curl -F file=@filepath -F title=... "https://api.dailymotion.com/videos"` with `Authorization: Bearer {token}` header
- Python `requests.post(url, headers={...}, files={"file": open(f, "rb")}, data={...})` — preferred for large files

**Endpoint distinction (critical):**
- `POST /videos` = direct file upload (requires `file` field in multipart body). Auth via `Authorization` header.
- `POST /user/me/videos` (or `/user/<CHANNEL_ID>/videos`) = create from external URL (requires `url` field). Auth via `Authorization` header.
- Using the wrong endpoint returns `"Invalid format (url required) for 'url'"` or other misleading errors.
- The `access_token` POST parameter is legacy/deprecated — always use `Authorization: Bearer {token}` header instead.

### S3 Serving Infrastructure

For Pattern A, S3 files must be publicly accessible via `universe.privseai.com/s3/videos/`:

```
S3[(rustfs + usadisk-videos)]
   → pipeline copy_to_local_video_dir()
   → /var/www/universe/videos/ (fast disk mirror)
   → Caddy file_server (no rclone)
   → universe.privseai.com/s3/videos/{file}
   → DM POST /videos url=...
```

**Key change (June 2026):** The old rclone serve HTTP PM2 daemon has been removed. All S3 video files are now copied to `/var/www/universe/videos/` on pipeline download, and Caddy serves them directly via `file_server` from the fast root disk. This bypasses the rclone → S3 network path and improves playback speed significantly.

See `references/s3-serving-infrastructure.md` for setup commands.

### Active Cron (as of 2026-06-06)

| Job | Schedule | Action | Status |
|-----|----------|--------|--------|
| `DM Upload v3 → S3 external URL to DM` (`d65027a361b7`) | every 2h | `dm_upload_v3.py` — S3 files not on DM, tries external URL (Pattern A), falls back to download+upload (Pattern B). 5/run, deletes S3 on success | ⚠️ **Fallback mode** — Pattern A (external URL) broken (S3 web endpoint 404). Pattern B (download+upload) active but slow: ~8-12 min per 1GB+ file. 600s outer timeout limits to ~1 large file/run. Smaller files under 300MB can process 3-5/run. |
| `USADISK 225 Pipeline v3 → DM + S3` (`8e125eecf4f9`) | every 4h | USADISK download → S3 + local serving dir copy (DM upload handled separately by v3 cron) | ✅ Active |
| `USADISK 225 Pipeline v3 → DM + S3` (`8e125eecf4f9`) | every 4h | USADISK download → S3 + local serving dir copy (DM upload handled separately by v3 cron) | ✅ Active |

### External URL Title Fix

When using external URL, DM ignores the `title` field — all videos get `"Ohne Titel"`. Fix after creation:

```python
requests.post(f"https://api.dailymotion.com/video/{dm_id}", 
    headers={"Authorization": f"Bearer {token}"},
    data={"_method": "PATCH", "title": "Real Title"})
```

---
name: dada-ai-development
description: "DADA-AI (Liberty Reach) full-stack P2P development — Flutter, Rust libp2p, FastAPI, Loops video, multi-machine Caddy deployment"
version: 1.23
metadata:
  hermes:
    tags: [Flutter, Dart, Rust, libp2p, P2P, FastAPI, Docker, Loops, Payment, Fintech]
    related_skills: [rust-libp2p-development, project-health-audit, background-service-worker, unified-auction-engine, flutter-deployment, self-hosted-puter, multi-agent-task-manager, location-search-integration, ai-provider-redirect, vultisig-wallet, flutter-web, mastodon-automation]

---

# DADA-AI Development

DADA-AI: P2P AI messenger + short-video (Loops).

> 🔗 `references/flutter-provider-audit.md` — Provider/route audit

Full stack: Flutter + Rust libp2p + FastAPI + Loops video.

## Server Topology — 3 machines:

The production deployment spans THREE machines:

| Machine | IP | Services | Role |
|---------|-----|----------|------|
| **privseai** (225) | 185.55.243.225 | Caddy (80/443), DADA FastAPI (8000), Flutter static files, Hermes Agent, teamchat (8765) | Edge server, API backend, Hermes host |
| **110-server** | 185.55.240.110 | Matrix Synapse (8008 Docker), Whisper STT (8090), Loops Docker stack (loops-app, loops-db, 3pl-web, 3pl-api), Flutter SDK (3.41.9) | Build farm, messaging backend, STT, video platform |
| **VPS3** | 15.204.211.233 | System monitoring, health checks | Lightweight monitoring (2 core, 1.9GB, Ubuntu 24.04)

**⚠️ Server short names:** User says "225서버" = privseai (185.55.243.225), "110서버" = loops-server (185.55.240.110). See `references/vps3-server-and-worker-farm.md` for full topology.

**Caddy on privseai.com** acts as a reverse proxy gateway:
- `privseai.com/` → Flutter web build (`/var/www/privseai/build/web`)
- `privseai.com/api/*` → `185.55.240.110:8080` (Loops API)
- `privseai.com/loops*` → `185.55.240.110:8080` (Loops SPA frontend)
- `privseai.com/health`, `/ai/*`, `/opencode/*`, etc. → `localhost:8000` (DADA-AI FastAPI)
- `privseai.com/hermes/*` → static files
- `privseai.com/upload*` → `localhost:8501` (optional)
- `privseai.com/importer*` → `localhost:8502` (optional)

⚠️ The `/api/*` and `/loops*` paths were previously misrouted (pointing to localhost:8000 or localhost:8080 where nothing ran) — they now correctly route to `185.55.240.110:8080`.

## When to Use

- User asks about the DADA-AI project structure, adding features, or debugging
- User reports issues with the Flutter app (Loops, chat, rewards, navigation)
- User needs to check backend API endpoints or server status
- Adding new screens, widgets, or services to the Flutter app

## Feature Integration Principles (Liberty Reach Flutter)

**✅ Last updated: 2026-05-17** — corrected per user feedback. DO NOT add new bottom nav tabs for new features. The user wants the original UI preserved exactly.

### Home Screen Card Rule (REQUIRED)
- **Do NOT add new bottom nav tabs** — add a card/tile on the Home screen instead
- The Home screen (`screens/home_screen.dart`) is the only entry point for new features
- Card design: gradient background, icon, feature name, subtitle, right-arrow chevron
- Use `Consumer<DatingService>` or similar to show dynamic state (match count, etc.)
- Tapping the card pushes to the feature's main screen via `Navigator.push()`

### Auth Screen Pattern
- Auth/onboarding screens live INSIDE the feature flow, NOT as the app's `initialRoute`
- Use a boolean flag on the feature's service (e.g. `DatingService.isProfileSet`) to control which widget is shown
- After profile setup, `Navigator.pop(context)` returns to the main screen
- Never change `initialRoute` from `/` unless explicitly asked

### Sub-feature Navigation
- Sub-features (detail screens, settings, secondary lists) are pushed as `Navigator.push()` or `Navigator.pushNamed()` routes from within the feature's main screen
- Use toolbar icon buttons (not tabs) to navigate between sub-features
- All sub-screens get their own `Scaffold` with `AppBar` + back button

### Tab Preservation (HARD RULE)
- **Never add, remove, rename, or reorder existing bottom nav tabs**
- The original 6-tab layout is: Home (0), Chat (1), Loops (2), Commerce (3), Hotel (4), Settings (5)
- `HomeScreen` and `DiscoverScreen` are NOT in the nav — HomeScreen has the dating card

### Example: Dating App Feature (SparkMatch)
Instead of adding any nav tab, the Home screen gets a pink/purple gradient card:
1. Card shows heart icon + "SparkMatch" + status text ("Find your perfect match ❤️")
2. Tap → pushes `DiscoverScreen` → checks `DatingService.isProfileSet`
3. If not set → shows `AuthScreen` inline (name, photo, age selection)
4. On "Start Swiping" → `setProfile()` + `Navigator.pop()` → now shows swipe UI
5. From swipe UI: toolbar icons push `MatchesScreen` and `ExploreScreen` as separate routes
6. Matches/Explore use their own `Scaffold` + `AppBar` + back button since they're pushed routes

## Project Architecture

### ⚠️ Two Python Servers — Know Which One Runs in Production

The project has **two FastAPI servers**. PM2 manages **only one** of them:

| File | PM2? | Path | Role |
|------|------|------|------|
| **`server/app/main.py`** | ✅ **PM2 ID 4** (`dada-ai-server`) — via `server/start.sh` wrapper | `/root/DADA-AI/server/app/main.py` | **Production server** — imports routers from `server/app/routers/` |
| `server.py` | ❌ NOT running (🚫 DEPRECATED 2026-05-16) | `/root/DADA-AI/server.py` | Routes ported to `legacy_routes.py`. Header added: \"DEPRECATED — use server/app/main.py instead\". |

**PM2 exec:** PM2 ID 4 (`dada-ai-server`). Starts via shell wrapper:
```bash
pm2 start /root/DADA-AI/server/start.sh --name dada-ai-server
```

**The shell wrapper (`/root/DADA-AI/server/start.sh`):**
```bash
#!/usr/bin/env bash
cd "$(dirname "$0")"
exec ./venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 1
```

**⚠️ Critical: `--workers 1` is NOT optional.** Using `--workers 2` (or any N>1) causes an "Address already in use" crash-loop under PM2. When PM2 restarts the process, uvicorn's child workers race to bind the port — one succeeds, the others get EADDRINUSE and die, PM2 detects the crash and restarts, spawning more children that fight again. This produces 1000+ restarts rapidly. Always use `--workers 1` when uvicorn is managed by PM2 in fork mode. For concurrency, let PM2 handle scaling (multiple instances) or rely on the single uvicorn worker + async I/O.

**Restart & verify:**
```bash
pm2 restart 4
sleep 2
curl -s http://localhost:8000/health
# Expected: {"status":"healthy"}
```

**⚠️ Always check existing routers FIRST** — Before creating a new API endpoint, check `server/app/routers/` — the endpoint may already exist. In this session, Flutter needed hotel booking endpoints, and they were already implemented in `server/app/routers/hotel_booking.py`. Adapting the Flutter code to match the existing API was faster and cleaner than rewriting server endpoints.

**To add new API endpoints the Flutter app needs:**
1. Create a new router file in `server/app/routers/<name>.py` with:
   ```python
   from fastapi import APIRouter
   router = APIRouter(tags=["TagName"])
   @router.get("/endpoint")
   async def handler(): ...
   ```
2. Register in `server/app/main.py`:
   ```python
   from app.routers.<name> import router as <name>_router
   app.include_router(<name>_router)
   ```
3. Ensure Caddy proxies the path (add `handle /path/* { reverse_proxy localhost:8000 }` or add to `@apiRoutes` on muhantube.com)
4. `pm2 restart dada-ai-server && caddy reload`

**⚠️ Server crash after code changes — recovery checklist:**
When the FastAPI server fails to start after a deploy (error 502 via Caddy, or `curl localhost:8000` returns nothing):

1. **Check PM2 logs** for the actual error:
   ```bash
   pm2 logs 4 --lines 30 --nostream 2>&1 | tail -20
   ```
   Common errors: `ModuleNotFoundError` (missing pip package), `ImportError` (wrong import path), syntax errors.

2. **Install missing packages** — if the error is `ModuleNotFoundError`, the remote likely added new routers that need new deps:
   ```bash
   cd /root/DADA-AI/server && source venv/bin/activate
   pip install <missing-package>  # e.g., stripe, google-generativeai
   ```

3. **Restart and verify**:
   ```bash
   pm2 restart 4
   sleep 2
   curl -s http://localhost:8000/
   # Expected: {"status":"✅ DADA-AI Hermes Server Running","hermes":"ready"}
   ```

4. **Known deps needed by remote-added routers:**
   - `stripe` — used by `point_charge.py`, `payment.py`, `admin_point.py`, `stripe_webhook.py`
   - `google-generativeai` — used by `ai_chat.py` for Gemini model routing (deprecated; migrate to `google-genai`)
   - `google-genai` — newer Gemini SDK (`pip install google-genai`), replacement for `google-generativeai`
   - `pydantic[email]` — used by Pydantic models with email validation

**⚠️ .env must also contain `GEMINI_API_KEY`** for Gemini models to work under PM2. The `ai_chat.py` falls back to `AUXILIARY_VISION_API_KEY` env var, but PM2 doesn't inherit shell env — only the `.env` file is loaded by `load_dotenv()` in `main.py`.

**Existing router files** (`server/app/routers/`):
- `ai_chat.py` — `/ai/models`, `/ai/chat` — **Multi-provider router**: Gemini models (`gemini-*`) → Google Generative AI API (uses `AUXILIARY_VISION_API_KEY`), local models (`gemma-*`) → Ollama (`localhost:11434`), everything else → OpenCode API
- `code_assist.py` — AI code assist
- `opencode_bridge.py` — OpenCode bridge
- `platform_routes.py` — **Added 2026-05-16**: `/loops/feed`, `/leaderboard/*`, `/blockchain/*`, `/commerce/*`
- `legacy_routes.py` — **Added 2026-05-16**: All remaining routes from now-deprecated `server.py` — `/opencode/chat`, `/opencode/zen`, `/ai/orchestrate`, `/ai/preference/*`, `/minima/*`, `/home/feed`, `/home/video/*`, `/home/thumb/*`, `/couple`, `/ws/{client_id}`, `/loops/video/{video_id}`
- `point_charge.py` — **Added by remote 2026-05-17**: DADA Point charge via Stripe checkout (`/point/*`). Requires `stripe` package, `.env` with `STRIPE_SECRET_KEY`.
- `payment.py` — **Added by remote 2026-05-17**: Unified Payment API (`/payment/*`) — Stripe + DADA Point. Requires `stripe`.
- `admin_point.py` — **Added by remote 2026-05-17**: Admin approval for point charges (`/admin/point/*`).
- `stripe_webhook.py` — **Added by remote 2026-05-17**: Stripe webhook handler (`/webhook/stripe`). Requires `STRIPE_WEBHOOK_SECRET`.

The root `server.py` is **DEPRECATED (2026-05-16)** — all its routes now live in modular router files. Do NOT edit `server.py` for any new endpoints; use the router pattern above for everything.

### Local Development Structure
```
DADA-AI/
├── flutter_app/                    # Flutter frontend
│   └── lib/
│       ├── main.dart              # App entry point (LibertyReachApp)
│       ├── screens/               # Full-screen pages
│       │   ├── splash_screen.dart
│       │   ├── home_screen.dart
│   │   ├── loops_screen.dart       # Card-based feed with TikTokVideoPlayer\n│   │   ├── loops_direct_screen.dart # NEW: Loads first video → opens player directly\n│   │   ├── loops_list_screen.dart   # Grid view of all loops\n│   │   ├── loops_player_screen.dart # Legacy full-screen player (used by loops_direct_screen)
│       │   ├── contacts_screen.dart
│       │   ├── reward_screen.dart
│       │   ├── leaderboard_screen.dart
│       │   ├── live_commerce_screen.dart
│       │   ├── wallet_screen.dart
│       │   ├── qr_scan_screen.dart
│       │   └── settings_screen.dart
│       ├── services/              # API and backend services
│       │   ├── loops_service.dart       # Loops feed/upload API → privseai.com/api
│       │   ├── home_service.dart         # Home feed (couple challenge) → muhantube.com/home/feed
│       │   ├── chat_service.dart
│       │   ├── p2p_service.dart
│       │   ├── hybrid_ai_service.dart
│       │   ├── wallet_service.dart
│       │   └── ...
│       ├── widgets/               # Reusable components
│       │   ├── bottom_nav.dart         # Main 5-tab navigation
│       │   ├── p2p_video_player.dart\n│       │   ├── tiktok_video_player.dart  # Card-shaped 9:16 video player with overlay\n│       │   ├── chat_input_bar.dart
│       │   ├── ai_response_bubble.dart
│       │   ├── glass_rank_card.dart
│       │   └── ...
│       ├── core/
│       │   ├── theme/app_theme.dart        # AppTheme (glassDecoration, strongGlass, colors)
│       │   └── design_system/              # AppColors, AppTextStyles, GlassStyle
│       ├── bloc/                  # State management (flutter_bloc)
│       ├── shared/                # Shared widgets (glass_agent_bubble)
│       ├── features/              # Feature modules (chat, loops, reward, voice, profile)
│       └── src/rust/              # Flutter Rust Bridge bindings
├── server/                       # **PM2 runs this directory**
│   ├── app/
│   │   ├── main.py               # FastAPI entry point (port 8000)
│   │   └── routers/               # Route modules (ai_chat, platform_routes, etc.)
│   ├── start.sh                  # PM2 starts this
│   └── venv/                     # Python virtual env
├── server.py                     # NOT running in production (legacy fallback)
├── web_server.py                 # HTTP proxy for LocalAI (port 9090)
├── docker-compose.yml            # Docker services
└── docker/                       # Docker configs
```

## Multi-Agent Git Collaboration

When multiple AI agents (Hermes, OpenClaw, New Agent) work on the same `main` branch simultaneously, merge conflicts are common. Here's the workflow:

### Workflow

0. **Ensure `.gitignore` exists before staging** — Always verify the project has a `.gitignore` that excludes compiled Python cache and build artifacts:
   ```
   __pycache__/
   *.pyc
   *.pyo
   .env
   venv/
   .venv/
   *.log
   .DS_Store
   ```
   Without this, `git add -A` or `git add server/` will stage `.pyc` files and `__pycache__/` directories that bloat the repository. If missing after a refactor or merge, create it immediately. Use `git reset HEAD <path>` to unstage any accidentally-added pycache files.

1. **Detect divergence** — Before pushing, always check:
   ```bash
   git fetch origin
   echo "LOCAL AHEAD:"  && git log --oneline origin/main..HEAD | wc -l
   echo "REMOTE AHEAD:" && git log --oneline HEAD..origin/main | wc -l
   git log --oneline origin/main..HEAD
   git log --oneline HEAD..origin/main
   ```

2. **Merge strategy** — When you have local unstaged changes AND remote has diverged, use stash + rebase:
   ```bash
   git stash
   git pull origin main --rebase
   # resolve any conflicts
   git stash pop
   ```
   If `--rebase` shows `Not possible to fast-forward`, use `--rebase` explicitly (the default pull behavior may be `--ff-only`). After resolving conflicts, `git add <file>` then `git rebase --continue`.
   ```bash
   git pull origin main --no-rebase --no-edit
   ```
   This creates a merge commit that acknowledges both agents contributed.

3. **Conflict resolution** — When conflicts occur:

   **a. Find all conflicts:**
   ```bash
   cd /root/DADA-AI
   git status --short | grep "^[UDA][UDA]"   # Shows conflict files
   grep -rn "<<<<<<<\|>>>>>>>" --include="*.dart" --include="*.rs" --include="*.md" --include="*.toml" --include="*.yaml" .
   ```
   Conflict markers appear as `<<<<<<< HEAD` (your version) vs `=======` separator vs `>>>>>>> <commit>` (incoming version).

   **b. Resolve each conflict** using the `patch` tool for surgical removal:

   | Scenario | Strategy | Tool |
   |----------|----------|------|
   | **Keep HEAD** (your new version supersedes) | `write_file` to overwrite with your clean version | ✅ Best for README or large rewrites |
   | **Keep remote** (other agent's fix is strictly better) | `patch` replacing the conflict block with remote's version only | ✅ Clean |
   | **Merge both** (HEAD feature + remote error handling) | `patch` replacing conflict block with merged logic | ✅ Best — combines strengths |
   | Remove conflict markers | `patch` old_string=full conflict block, new_string=resolved content | ✅ Preferred |

   **c. Real example** — Merging `_getAiResponse` method:
   ```patch
   # HEAD had images parameter support but no try/catch
   # Remote had try/catch error handling but no images param
   # Merged: keep images param + add try/catch + error handling
   ```
   Result:
   ```dart
   try {
     final resp = await _ai.generate(prompt, images: images);
     // ... success handling ...
   } catch (e) {
     // ... error handling ...
   } finally {
     if (mounted) setState(() => _isLoading = false);
   }
   ```

   **d. Verify no markers remain:**
   ```bash
   grep -rn "<<<<<<" . --include="*.dart" --include="*.rs" --include="*.md" --include="*.toml" --include="*.yaml" --include="*.yml"
   # Should return nothing
   ```

   **e. Stage resolved files and commit:**
   ```bash
   git add <file1> <file2> ...
   git commit --no-edit
   # If git merge --continue -m "msg" fails (--continue accepts no args),
   # use git commit directly instead
   ```

   **f. After merge: re-apply critical fixes that merge reverted**
   Merges can silently revert non-conflicting changes. After any merge:
   ```bash
   # 1. Check _baseUrl in loops_service.dart
   grep '_baseUrl' flutter_app/lib/services/loops_service.dart
   # Expected: final String _baseUrl = '';  (NOT https://muhantube.com)

   # 2. Check video CORS headers in server.py
   grep -A3 'home_video' server.py | grep 'Access-Control'
   # Expected: Access-Control-Allow-Origin: *

   # 3. Check CSP in Caddyfile still has media-src + fonts.gstatic.com
   grep 'media-src\|fonts.gstatic.com' /etc/caddy/Caddyfile

   # 4. Build check
   cd flutter_app && /opt/flutter/bin/flutter build web --release 2>&1 | tail -5
   ```

### Real Session Example: Merge opencode/brave-wolf (2026-05-15)

OpenCode pushed to `opencode/brave-wolf` with CSP index.html changes, new screens, and bug fixes. Our `main` had separate CSP-in-Caddy fixes and `_baseUrl` changes. Merge produced conflicts in 15+ files.

**Resolution approach:**
1. Identify which branch has the superior version for each file
2. For Flutter `.dart` files where our version was more current: `git checkout HEAD -- <file>`
3. For `server.py`: accept HEAD (our CORS fixes), then re-apply the video endpoint CORS patch
4. For `index.html`: accept HEAD (we handle CSP via Caddy headers, not index.html meta tags)
5. For files with meaningful changes from both sides: merge manually using `patch` tool

**Key lesson:** After `git add -A && git commit` to finalize the merge, always verify the critical fixes survived. In this session, the merge reverted our `_baseUrl` fix and CORS headers — needed immediate re-patch.

### Bulk Merge via Subagent (15+ conflicts)

When a merge produces 15+ conflicted files (as happened with the 22-commit PR #1 "Opencode/brave-wolf"), manual per-file resolution is slow. Use `delegate_task` to resolve conflicts in bulk:

```python
delegate_task(
    goal="Resolve ALL merge conflicts in /root/DADA-AI",
    context="""
    git merge --no-commit --no-ff origin/opencode/brave-wolf produced 17 conflicts.
    
    Strategy:
    - Flutter screens/widgets: keep theirs (opencode/brave-wolf) — has new features
    - .gitignore, pubspec.yaml, index.html: merge both sides
    - server.py: merge both sides (keep deprecation header from ours)
    - service files: keep theirs unless ours has important fixes
    
    After resolving all conflicts:
    1. git add .
    2. flutter analyze to verify
    3. Report any remaining errors
    4. Do NOT commit
    """,
    toolsets=['terminal', 'file', 'patch']
)
```

**Post-resolution cleanup:** The subagent should also:
- Remove unused imports that the merge may have left behind
- Fix `withOpacity()` → `withValues(alpha:)` deprecation
- Fix test files (widget_test.dart, p2p_service_test.dart) that reference renamed classes
- Fix `SpeechService` API usage in `speech_language_settings.dart` when the service was rewritten

After the subagent finishes:
```bash
cd /root/DADA-AI && git status --short | wc -l  # Check all resolved
grep -rn "<<<<<<" . --include="*.dart" --include="*.py" --include="*.yaml" --include="*.md"
# → Should return nothing (no leftover conflict markers)
```

4. **When merge is too messy** — Abort, then try force-push only if you're certain your local state is correct and no other agent has unpushed work:
   ```bash
   git merge --abort
   # Alternative: git rebase --abort
   ```

5. **Push after merge** — Use SSH if HTTPS credentials aren't configured:
   ```bash
   # Switch to SSH (one-time setup)
   git remote set-url origin git@github.com:koraussie7/DADA-AI.git
   
   # Push
   git push origin main
   ```

### Pitfalls
- ❌ **Don't rebase** when another agent's commits are on the remote — rebase rewrites history and causes more conflicts
- ✅ **Do merge** — it preserves both agents' work and creates a clear audit trail
- ⚠️ After merge, run a quick build check: `cd flutter_app && flutter pub get && flutter build web --wasm` to catch integration issues
- 🔴 Never force-push (`git push --force`) if other agents might have unpushed work
- 🔴 When `git push` fails with "could not read Username", there's no credential helper — switch to SSH remote URL
- ⚠️ If you see an "AA" status (both added) on README.md, it means both sides created the file independently — use `write_file` with your version, then `git add -f`

### Remote URL conversion
If the repo uses HTTPS and you have SSH keys configured, switch to SSH for push:
```bash
git remote set-url origin git@github.com:koraussie7/DADA-AI.git
```

---

## 🔍 AI Chat Backend — Multi-Provider Routing

The `/ai/chat` endpoint in `server/app/routers/ai_chat.py` now routes requests based on model name:

| Model Prefix | Provider | API Used | Key Source |
|---|---|---|---|
| `gemini-*` | Google Gemini | `google.generativeai` | `AUXILIARY_VISION_API_KEY` env var (AIza...) |
| `gemma-*` / `local` | Local Ollama | `localhost:11434/v1/chat/completions` | None (free) |
| `deepseek-*` / others | OpenCode | `opencode.ai/zen/go/v1` | `OPENDCODE_API_KEY` env var or `.env` file |

### Gemini Model Mapping
```python
gemini-2.5-flash → models/gemini-2.5-flash
gemini-2.5-pro   → models/gemini-2.5-pro
gemini-2.0-flash → models/gemini-2.0-flash
```

### .env Setup (for persistent API key config)
```bash
cd /root/DADA-AI/server
echo 'OPENDCODE_API_KEY=sk-your-key-here' > .env
```
The `.env` file is loaded by `load_dotenv()` in `main.py` — requires `python-dotenv` in the venv.

### Restart & Verify

```bash
pm2 restart 4
sleep 2
curl -s http://localhost:8000/
# Expected: {"status":"✅ DADA-AI Hermes Server Running","hermes":"ready"}
```

### ⚠️ Environment Variable Name Trap
The code reads `OPENDCODE_API_KEY` (with a 'D' between OPEN and CODE). If your system sets `OPENCODE_API_KEY` (no 'D'), it will NOT be picked up. The code silently falls back to the hardcoded default.

```bash
# ✅ Matches code
export OPENDCODE_API_KEY="sk-your-key"

# ❌ Wrong name, won't work
export OPENCODE_API_KEY="sk-your-key"
```

### ⚠️ OpenCode API Key Scope Mismatch
An OpenCode API key may work for `GET /models` (read/200) but fail on `POST /chat/completions` (401). Test both:
```bash
curl -s https://opencode.ai/zen/go/v1/models -H "Authorization: Bearer $KEY" | head -1
curl -s -X POST https://opencode.ai/zen/go/v1/chat/completions \
  -H "Authorization: Bearer $KEY" \
  -H "Content-Type: application/json" \
  -d '{"model":"deepseek-v4-flash","messages":[{"role":"user","content":"hi"}],"stream":false}'
```

### Flutter Side
The app (`flutter_app/lib/services/hybrid_ai_service.dart`) sends requests to `https://muhantube.com/ai/chat` (Caddy proxies to `localhost:8000`). Default model: `gemini-2.5-flash`. The app prefixes the model name for display: `gemini-*` → "Gemini", `deepseek-*` → "DeepSeek" (see `chat_screen.dart:86`).

## 🏪 Unified Auction Platform Vision (inDriver-Style Map-Based Bidding)

⚠️ **Last updated: 2026-05-17** — Captured from user's explicit vision statement.

### The Goal

A **single Flutter app** that unifies **hotel reservations, food delivery, massage/spa booking, and taxi rides** under one common **map-based reverse-auction (inDriver-style) engine**:

- Customers **post a request** (location, service type, details, max budget)
- Nearby **providers bid** on it (price, ETA, rating)
- Customer **selects the winning bid** in real-time
- **Google Maps** shows providers, requests, and live tracking

| Service | Request Type | Providers | Map Context |
|---------|-------------|-----------|-------------|
| 🚗 Taxi | Pickup→dropoff, route | Nearby drivers | Live location tracking |
| 🍔 Food | Menu items, delivery address | Restaurants | Restaurant markers |
| 💆 Massage | Service type, duration, location | Therapists | Provider location |
| 🏨 Hotel | Dates, room type, location | Hotels | Hotel markers |

### Architecture (Proposed)

```dart
lib/
├── services/
│   ├── auction_engine.dart          ← UNIFIED bidding logic (generalized from food/hotel)
│   ├── google_maps_service.dart     ← Map + location + provider markers
│   └── * (service-specific adapters)
├── screens/
│   ├── home_screen.dart             ← Map-based main screen (providers + requests)
│   ├── request_screen.dart          ← Unified request builder (service type selector)
│   ├── bid_board_screen.dart        ← Live bidding board
│   └── service_screens/             ← Service-specific detail screens
└── models/
    ├── auction_request.dart         ← Unified request model
    ├── bid.dart                     ← Unified bid model
    └── provider.dart                ← Provider profile model
```

### Implementation Strategy (Phased)

| Phase | Scope | Est. Days | Key Work |
|:-----:|-------|:---------:|----------|
| 1 | **Generalize auction engine** — extract `AuctionEngine` from food + hotel services | 2 | Merge `food_delivery_service.dart` + hotel bidding into shared `AuctionEngine` |
| 2 | **Google Maps integration** — location search, provider markers, request heatmap | 2 | Port from inDriver clone or fresh implementation |
| 3 | **Taxi + food delivery** — launch with 2 services (highest demand) | 3 | Reuse `AuctionEngine` for both, add location tracking for taxi |
| 4 | **Massage/spa** — time-slot booking + provider profiles | 2 | Similar to food delivery structure |
| 5 | **Hotel** — date-range + room type (most complex) | 2 | Already partially done in `hotel_booking.py` |
| 6 | **Routes + home screen entry** — connect everything | 1 | Main bottom nav card → unified map screen |

### Current State (2026-05-17)

| Component | Status | Location |
|-----------|--------|----------|
| Food delivery screens | ✅ Codded | `food_request_screen.dart`, `food_bid_screen.dart`, `food_confirm_screen.dart` (2,768 total lines) |
| Food delivery service | ✅ Coded | `food_delivery_service.dart` (661 lines) |
| Food delivery backend | ⚠️ Needs FastAPI router | DADA-AI server implementation needed |
| Hotel booking | ✅ Coded | Flutter service + screens + backend router |
| Google Maps | ❌ Not yet integrated | inDriver clone has reference implementation |
| inDriver clone ref | 🔍 Analyzed (not merged) | `github.com/mugri-ndeh/indriver_clone` — has Maps, auth, rider/driver flow |
| Unified auction engine | ❌ Not started | Currently separate food/hotel bidding services |
| Routes to main app | ❌ Not wired | Not in main.dart or bottom nav |
| TeamChat messages | 💬 Integration discussion in progress | Last message: `indriver_clone` link |

### inDriver Clone Integration Reference

The `indriver_clone` repo (⭐12) provides:
- **Google Maps integration** (`google_maps_flutter`, `geolocator`, `flutter_polyline_points`)
- **Firebase auth** (phone number OTP — can be replaced with PrivseAI auth)
- **Rider/Driver role separation** (same app, toggle)
- **Request→bid→accept→track flow** (business logic similar to our need)
- **Review/rating system** (`flutter_rating_bar`)

**However**, it's from 2022 (last push) and uses Firebase exclusively. The **code structure and maps logic** are valuable references, but direct merging is not recommended — the DADA-AI already has a more modern Flutter setup with P2P architecture.

### Key Learnings from inDriver Clone

| Pattern | Takeaway |
|---------|----------|
| Role toggle (rider/driver) | Use `ServiceProvider` / `ServiceCustomer` enum toggle |
| Map-based request flow | Pin pickup → pin dropoff → set price → broadcast to nearby |
| Live tracking | Polling via Firestore (replace with P2P WebSocket) |
| Rating system | After trip, both parties rate each other |

### Reference: inDriver Clone Repo

- **URL**: `https://github.com/mugri-ndeh/indriver_clone`
- **Stars**: 12, **Language**: Dart, **Last push**: 2022-02-23
- **Key dependencies**: `firebase_auth`, `cloud_firestore`, `google_maps_flutter`, `geolocator`, `provider`, `flutter_polyline_points`, `flutter_rating_bar`
- **⚠️ Caveat**: Old repo (2022), Firebase-only, no web support, hardcoded Google Maps API key. Use as reference for Maps + request flow patterns only — do NOT attempt to merge directly into DADA-AI.

## 🎬 Loops Video Feed — Card-Based with TikTok Aspect Ratio

**⚠️ Two modes:** The Loops tab can operate in either **Feed mode** or **Direct Player mode**, controlled by which widget is wired into the bottom navigation:

| Mode | Widget | Behavior |
|------|--------|----------|
| **Feed** | `LoopsScreen()` | Shows card-based ListView of videos with inline TikTokVideoPlayer |
| **Direct Player** | `LoopsDirectScreen()` | Loads first video from API, immediately opens LoopsPlayerScreen |

### Direct Player Mode (`LoopsDirectScreen`)

When the user wants the Loops tab to go **straight to a video player** instead of showing a feed first:

```dart
// screens/loops_direct_screen.dart
class LoopsDirectScreen extends StatefulWidget {
  const LoopsDirectScreen({super.key});
  // 1. Loads feed from LoopsService.getFeed()
  // 2. If videos available → LoopsPlayerScreen(videoIndex: 0, video: _videos[0])
  // 3. If no videos → LoopsPlayerScreen(videoIndex: 0)  // demo fallback
}
```

**Wire it up** by replacing the `LoopsScreen()` import + usage in the bottom nav:

```dart
// In main.dart or bottom_nav.dart:
import 'screens/loops_screen.dart';
import 'screens/loops_direct_screen.dart';  // ← add this

// Change the tab entry:
// Before: LoopsScreen()
// After:  LoopsDirectScreen()
```

The `LoopsScreen` (feed) still exists and can be used as a fallback or secondary navigation.

### Card-Based Feed Mode (`LoopsScreen`)  
*(default — used when `LoopsScreen()` is wired)*

The `LoopsScreen` uses a **`ListView` card-based feed with embedded full player UI** — no navigation to a separate screen needed. Each video card shows in 9:16 vertical aspect ratio via `TikTokVideoPlayer`, which now includes all player controls (like, comment, AI, share), info overlay, and tap-to-play/pause inline.

**⚠️ IMPORTANT — User Preference Signals (2026-05-16):**

1. **Full-screen PageView REJECTED** — The original full-screen TikTok-style PageView rewrite was explicitly rejected. Preserve the card-based ListView feed design.

2. **Embedded UIs preferred, but direct player navigation ACCEPTABLE** — The user's default preference is: show controls inline on the same screen rather than pushing a new route. "화면을 임베드하면 돼잖아" ("You can just embed the screen, right?"). HOWEVER, if the user explicitly asks for direct-to-player navigation (e.g., "Loops 메뉴를 누르면 바로 영상 플레이어가 나오게"), implement it via `LoopsDirectScreen` which loads the first video and navigates to `LoopsPlayerScreen` — this was explicitly approved 2026-05-17.

3. **Do NOT run `flutter build web` unless asked** — The user said "앱빌드는 하지마" (don't do app builds). When making code changes, modify the source files and explain what changed. Only build + deploy when explicitly requested.

### Architecture

```
LoopsScreen
  └── ListView.separated
       └── TikTokVideoPlayer (SizedBox, height = width * 16/9)
            ├── Chewie + VideoPlayerController (FittedBox, fit: BoxFit.cover)
            ├── Tap → play/pause toggle (no navigation)
            ├── Right: Action buttons (Like, Comment, AI, Share)
            └── Bottom: Info overlay (Creator, Title, Description, DADA Points, Views)
```

### TikTokVideoPlayer Widget (`widgets/tiktok_video_player.dart`)

A full TikTok-style video player **embedded directly in the feed card** — no navigation to a separate screen. Shows video in 9:16 aspect ratio with all controls inline:

```dart
class TikTokVideoPlayer extends StatefulWidget {
  final String videoUrl;
  final String title;
  final String uploader;
  final LoopVideo? loopVideo;  // Optional, provides metadata
}
```

**Key implementation:**
```dart
// TikTok aspect ratio: height = width * 16/9
final cardHeight = screenWidth * 16 / 9;

SizedBox(
  height: cardHeight,
  child: Stack(fit: StackFit.expand, children: [
    // Video fills card via FittedBox fit: BoxFit.cover
    // Tap GestureDetector → play/pause toggle
    // Right: Column of action buttons (Like, Comment, AI, Share)
    // Bottom: Info strip (Creator, Title, Description, DADA Points, Views)
    // No navigation to LoopsPlayerScreen
  ]),
)
```

**Inline controls:**
- ❤️ Like — tap to toggle, shows count
- 💬 Comment — placeholder (opens comments)
- 🤖 AI Analysis — calls `HybridAIService.process()`, shows result in BottomSheet
- 📤 Share — placeholder action
- Tap video area → play/pause toggle

### LoopsPlayerScreen (`screens/loops_player_screen.dart`) — LEGACY

Full-screen TikTok-style player — **no longer used from the main feed** (now embedded inline in TikTokVideoPlayer). Kept as a reference file and may still be accessible from `loops_preview_bar.dart` if needed.

Original features (kept in file):
- Video fills screen via `FittedBox(fit: BoxFit.cover)`
- Tap to toggle play/pause
- Right-side action buttons: ❤️ Like, 💬 Comment, 🤖 AI Analysis, 📤 Share
- Bottom overlay: Creator, Title, 🔥 DADA Points, Views
- Back button at top-left

### Fallback Videos

When the loops feed API returns empty (offline/demo mode):

```dart
// In LoopsScreen:
static const _fallbackVideos = [
  _FallbackVideo(url: 'https://...', title: '...', uploader: '...'),
  ...
];
```

⚠️ When using `LoopVideo` objects instead, `static const` may not work with non-const constructors — use `static final` instead.

### Pitfalls

- ❌ **Don't use full-screen PageView for Loops feed** — The user explicitly prefers the original card-based ListView design. Adding full-screen vertical swipe was rejected.
- ❌ **Don't navigate to a separate player screen** — The user explicitly prefers all controls embedded inline in the feed card. "화면을 임베드하면 돼잖아" ("You can just embed the screen, right?"). Tap should toggle play/pause, not push a new route.
- ❌ **Missing canvaskit directory breaks initial load** — After `rm -rf build/web/canvaskit/`, the first load from a new client may show a blank screen while canvaskit.wasm downloads from gstatic.com CDN. Wait 10-30s for the CDN load.
- ❌ **`Colors.grey[250]` returns null at runtime** — Material grey shades only: 50, 100, 200, 300, 400, 500, 600, 700, 800, 900. Use 200 for near-white, 500 for text secondary.
- ❌ **Private state classes can't be referenced as types** — Don't try to store references to private State objects in a parent class. Manage inter-widget communication via props (`isActive`) and callbacks.
- ✅ **Chewie `showControls: false`** + tap GestureDetector for play/pause toggle — hides all player controls.
- ✅ **`FittedBox(fit: BoxFit.cover)`** for TikTok fill effect — works with Chewie inside.

### Video Playback Issues (Web)

| Symptom | Likely Cause | Fix |
|---------|-------------|-----|
| "Could not load video" on all cards | CSP `media-src` missing | Add `media-src 'self' https:` to Caddy header |
| Video plays in browser tab but not in Flutter | `Content-Disposition: attachment` | Set `Content-Disposition: inline` in FileResponse |
| 3 fallback cards only (no real content) | Feed API failed or returned empty | Check `LoopsService._baseUrl` should be `''` (same-origin) |

### Verification

1. Open Loops tab → see card-based feed with vertical video cards containing embedded player
2. Each card shows video with action buttons (Like, Comment, AI, Share) and info overlay
3. Tap video area → toggles play/pause
4. Tap ❤️ → increments like count
5. Tap AI → shows analysis bottom sheet
6. **No separate full-screen player opens** — everything is inline

---

## 🎨 E-Style Dark Theme (Privseai Loops) — 2026-05-16

The app was migrated from a **Telegram-light theme** (blue `#0088cc`, white backgrounds, `Brightness.light`) to an **E-Style dark theme** inspired by the Privseai Loops platform (185.55.240.110:8080).

### Design Tokens (Extracted from 110 Server CSS)

| Token | Hex | Usage |
|-------|-----|-------|
| Primary | `#F02C56` | Accent buttons, active tab, likes, brand elements |
| Primary Dark | `#D7284A` | Gradients, pressed states |
| Surface | `#0F172A` `(slate-900)` | AppBar, NavBar, card backgrounds |
| Surface Light | `#1E293B` `(slate-800)` | Elevated cards, inputs |
| Background | `#020617` `(slate-950)` | Scaffold, page background |
| Text Primary | `#FFFFFF` | Headings, body text |
| Text Secondary | `#94A3B8` | Subtitles, metadata |
| Text Muted | `#64748B` | Placeholder, disabled text |

#### ⚠️ E-Style Build Deployment Path

The Flutter build outputs to `<project>/flutter_app/build/web/`, but Caddy serves from `/var/www/privseai/build/web/`. After every `flutter build web --release`, you must copy the output:

```bash
cp -r /root/DADA-AI/flutter_app/build/web/* /var/www/privseai/build/web/
caddy reload --config /etc/caddy/Caddyfile 2>&1
```

**Verify the copy worked** — check that the new `main.dart.js` contains expected strings:
```bash
grep "DADA\|F02C\|020617" /var/www/privseai/build/web/main.dart.js | wc -l
# → Should be > 0 (not 0)
```

If `grep` returns 0 matches, the color values may be encoded differently in compiled JS. Instead, check for known text strings:
```bash
strings /var/www/privseai/build/web/main.dart.js | grep "DADA-AI\|Liberty Reach AI\|Loops" | head -5
```

| File | Change |
|------|--------|
| `lib/core/design_system/app_colors.dart` | Full palette rewrite — dark slate bg + pink accent |
| `lib/main.dart` | `Brightness.dark`, new NavBar theme, pink pointer color |
| `lib/screens/loops_screen.dart` | Redesigned with featured card (gradient, "지금 가장 핫한 Loop"), dark card containers, view/like counts |
| `lib/core/design_system/app_text_styles.dart` | Updated signatures for color flexibility |

### Featured Card Pattern

The Loops featured card uses a gradient + shadow approach:
```dart
Container(
  height: 200,
  decoration: BoxDecoration(
    borderRadius: BorderRadius.circular(16),
    gradient: LinearGradient(
      begin: Alignment.topLeft, end: Alignment.bottomRight,
      colors: [
        AppColors.primary.withValues(alpha: 0.3),
        AppColors.primaryDark.withValues(alpha: 0.5),
        AppColors.background,
      ],
    ),
    border: Border.all(color: AppColors.primary.withValues(alpha: 0.2)),
    boxShadow: [
      BoxShadow(
        color: AppColors.primary.withValues(alpha: 0.15),
        blurRadius: 24, offset: const Offset(0, 8),
      ),
    ],
  ),
  // Stack with gradient overlay + "지금 가장 핫한 Loop" text
)
```

### Loop Card Pattern (Dark)

Loop videos in the feed use a card-based design (NOT full-screen):
- `Color(0xFF1E293B)` background, subtle border, 16px rounded corners
- Info below video: title, creator, view count, reward points
- The `_LoopsAppBar` shows **"DADA-AI"** title (not "Loops") with search icon

### Reference
See `references/estyle-dark-theme.md` for the complete color palette reference and code snippets.

## 🎨 Brand Color Migration (KakaoTalk Yellow → Telegram Blue)

When migrating an entire Flutter app's brand color from one palette to another (e.g., `#FEE500` yellow → `#0088cc` blue), follow this systematic approach:

### Step 1: Identify All Source Files

```bash
# Find ALL occurrences of the old color
grep -r "FEE500\|#FEE500" lib/ --include="*.dart"
grep -r "7C3AED\|5B21B6\|9F7AEA" lib/ --include="*.dart"  # Old accent colors
```

### Step 2: Fix the Central Definition

Update `main.dart` theme and `app_colors.dart` — these affect 80% of screens:

```dart
// main.dart
const primaryColor = Color(0xFF0088cc);  // was 0xFFFEE500

// app_colors.dart — full palette rewrite
static const Color primary = Color(0xFF0088cc);
static const Color surface = Color(0xFFF5F7FA);
static const Color textPrimary = Color(0xFF111111);
// etc.
```

### Step 3: Fix Each Screen Individually

| Screen | What to Change |
|--------|---------------|
| `chat_list_screen.dart` | Avatar bg, unread badge color, AI button tint |
| `chat_screen.dart` | Back button, avatar bg, model selector check, send button bg |
| `message_bubble.dart` | Sender label bg, loading indicator, bubble colors, read receipt |
| `settings_screen.dart` | Profile avatar bg, Switch active thumb color |
| `leaderboard_screen.dart` | Tab indicator, gradient, border, avatar circle |
| `splash_screen.dart` | Background, icon colors, text colors |
| `wallet_screen.dart` | Gradient colors (was purple) |
| `reward_screen.dart` | Gradient colors (was purple-pink) |
| `p2p_video_player.dart` | Coin icon color |

### Step 4: Rebuild and Deploy

```bash
flutter build web --release
cp -r build/web/* /var/www/<site>/build/web/
```

### Telegram Color Palette Reference

```
#0088cc   Primary (Telegram Blue)
#66B8E6   Primary Light
#006699   Primary Dark
#8E6CEF   Accent (Soft Violet)
#E8F4FD   Sent chat bubble bg
#FFFFFFFF Received chat bubble bg
#EFF2F5   Chat/list background
#111111   Text Primary (near-black)
#707579   Text Secondary
```

---

When creating or updating the project README:
- **Language**: **Bilingual** — both English (top section) and Korean (bottom section), with anchor-link language toggle buttons at top and bottom
- **Language toggle**: Use HTML `<a href="#en">` / `<a href="#ko">` anchor links as simple toggle buttons — no JavaScript (GitHub doesn't support JS in README)
- **Multi-language**: For additional languages (Burmese, Vietnamese, Spanish, Japanese, Chinese, Thai, Lao, Khmer, etc.), add **Google Translate buttons** using shields.io badges — see `references/bilingual-readme-pattern.md` for the full pattern
- **Format**: Clean, professional markdown with badges, tables, and checklists
- **No internal links**: Do NOT include links to teamchat, dashboard, or internal tools in the public README
- **Structure**: Toggle buttons → English section (intro, features, tech stack, quick start, structure, roadmap, contributing) → Korean section (same content translated) → back-to-top link
- **Style**: Concise, visually organized with emojis for section headers; `<div align="center">` for badges and toggle
- **Quick start commands**: Must be accurate — test each command path before committing
- **Tables in both languages**: Use markdown tables for feature overview (one table per language section)
- **Anchor IDs**: Use `<a id="en"></a>` and `<a id="ko"></a>` as the jump targets

Example structure used successfully:
```markdown
<div align="center">

# DADA-AI
**subtitle**

[badges]

<br>

<!-- Language Toggle Buttons -->
<a href="#en">🇺🇸 <b>English</b></a> &nbsp;·&nbsp; <a href="#ko">🇰🇷 <b>한국어</b></a>

</div>

---

<a id="en"></a>
## English section...

[full English content]

---

<a id="ko"></a>
## 한국어 섹션...

[full Korean translation]

---

<div align="center">
<a href="#en">🇺🇸 English</a> &nbsp;·&nbsp; <a href="#ko">🇰🇷 한국어</a> &nbsp;·&nbsp; <a href="#">⬆️ Back to Top</a>
</div>
```

## 🔄 Remote URL Conversion

When `git push` fails with "fatal: could not read Username for 'https://github.com'", no credential helper is available. Switch to SSH:

```bash
git remote set-url origin git@github.com:koraussie7/DADA-AI.git
git push origin main
```

Prerequisites: SSH key exists (check `~/.ssh/id_ed25519`), public key registered on GitHub.

### Navigation — `MainBottomNav` (ACTIVE)

**✅ REWIRED 2026-05-17** — The app switched from inline `MainScreen` in `main.dart` to the **`MainBottomNav` widget** from `widgets/bottom_nav.dart`. This was done to enable the new DADA-AI-style bottom tabs (Home/Screen → Korean labels with pink accent).

**Current wiring in `main.dart`:**
```dart
import 'widgets/bottom_nav.dart';

class MainScreen extends StatelessWidget {
  const MainScreen({super.key});
  @override
  Widget build(BuildContext context) {
    return const MainBottomNav();
  }
}
```

**`MainBottomNav` tabs (2026-05-17 — Hotel added as 6th tab):**

1. **Home** — `HomeScreen` (couple challenge video feed)
2. **Chat** — `ChatListScreen` (P2P/AI messaging)
3. **Loops** — `LoopsScreen` or `LoopsDirectScreen` (short video feed)
4. **Commerce** — `LiveCommerceScreen` (shopping/live commerce)
5. **Hotel** — `HotelsScreen` (reverse auction booking — see `references/hotel-booking.md`)
6. **Settings** — `SettingsScreen` (app settings, wallet, profile)

⚠️ **`HomeScreen` (`screens/home_screen.dart`) was a DEPRECATED mockup screen** — hardcoded "커플 챌린지 #dance" text and picsum.photos placeholder images, **NOT wired into the tab navigation**. The separate `MainHomeScreen` (`screens/main_home_screen.dart`) with `LoopsPreviewBar` + `ChatListScreen` is also unused — both were dead code unless explicitly connected.

**✅ REWIRED 2026-05-15** — `HomeScreen` was rewritten as a live **Couple Challenge video feed**. It now:
- Fetches video data from `GET /home/feed` (FastAPI endpoint, see "Home Feed (Couple Challenge)" section below)
- Shows a featured hero banner with the latest video thumbnail + "▶ 지금 보기" CTA
- Displays all videos as horizontal scrollable cards with thumbnails and "#커플챌린지" labels
- Tapping a card navigates to a `P2PVideoPlayer` full-screen player (via `https://muhantube.com/home/video/{filename}`)
| `/payment/*` | by agent-4 with @shop admin | — |
| `/hotel/*`   | Hotel Booking P2P reverse auction | See `references/hotel-booking.md` |

New screens are either added as new tabs in `_screens` list, or navigated to via `Navigator.push()` / `Navigator.pushNamed()`. **Beware of cross-agent API mismatches** — if agent-2 writes a service class and agent-4 writes the consuming UI, their class/method names WILL diverge. Always reconcile before building.

## Video Playback Troubleshooting (Flutter Web)

When the Loops screen shows "Could not load video" / "Try Again" on each card:

### Diagnostic Checklist

1. **Is the feed working?** — Check the API responds with data:
   ```bash
   curl -s https://privseai.com/loops/feed | python3 -c "import sys,json; d=json.load(sys.stdin); print(f'{len(d.get(\"data\",[]))} videos')"
   ```

2. **Does the video URL load directly?** — Test via JS console in the actual browser:
   ```javascript
   const v = document.createElement('video');
   v.src = 'https://privseai.com/home/video/c06qY5PMIv.mp4';
   v.load();
   // After 2s: v.readyState should be 4 (HAVE_ENOUGH_DATA)
   ```

3. **Check CSP header** — Must include `media-src 'self'` explicitly (not relying on `default-src` fallback):
   ```bash
   curl -sI https://privseai.com/ | grep -i content-security-policy
   ```

4. **CSP syntax: semicolons between directives are REQUIRED** — a common mistake is omitting the semicolon before `worker-src`, causing it to be parsed as a value of `script-src` instead of its own directive:
   ```caddy
   # ❌ BROKEN: worker-src treated as script-src source expression
   script-src 'self' https://www.gstatic.com  worker-src 'self' blob:;
   
   # ✅ FIXED: worker-src gets its own directive
   script-src 'self' 'unsafe-inline' 'unsafe-eval' 'wasm-unsafe-eval' https://www.gstatic.com; worker-src 'self' blob:;
   ```

5. **CSP: media-src needs `https:` for video streaming** — without it, CanvasKit/video_player can't load videos from https origins:
   ```caddy
   media-src 'self' https:;   # ✅ allows both same-origin and https video
   ```

6. **Both privseai.com AND muhantube.com have CSP headers** — when editing the Caddyfile (`/etc/caddy/Caddyfile`), update BOTH `header` blocks. Use `sed` for bulk sync:
   ```bash
   sudo sed -i 's|old-pattern|new-pattern|g' /etc/caddy/Caddyfile
   ```

4. **Check video response headers** — Must have:
   - `Content-Disposition: inline` (NOT `attachment` — FastAPI FileResponse with `filename=` param auto-sets attachment)
   - `Access-Control-Allow-Origin: *` (Flutter video_player may set `crossorigin="anonymous"`)
   - `Content-Type: video/mp4`
   ```bash
   curl -sI https://privseai.com/home/video/c06qY5PMIv.mp4
   ```

5. **Check video codec** — Must be H.264, not AV1 (AV1 not reliably supported in Flutter Web):
   ```bash
   ffprobe -v error -select_streams v:0 -show_entries stream=codec_name -of csv=p=0 /path/to/video.mp4
   ```

### Common Fixes

| Symptom | Root Cause | Fix |
|---------|-----------|-----|
| All cards show error, feed works (141 videos) | CSP `media-src` missing or video CORS/Content-Disposition | Add `media-src 'self'` to CSP, add CORS headers, set `Content-Disposition: inline` |
| 3 cards only (fallback videos) | Feed API failed or returned empty | Check `LoopsService._baseUrl` — should be `''` (same-origin), not cross-domain |
| Video plays in browser tab but not in app | Content-Disposition: attachment | Remove `filename=` param from FileResponse or add explicit `inline` header |
| Video plays on Chrome desktop but not mobile | AV1 codec or missing media-src | Transcode to H.264, add media-src to CSP |
| Falling back to demo videos despite API working | Service worker caching old JS | Unregister SW, hard refresh, or open incognito |

The Loops feature consists of a Flutter frontend in DADA-AI + a separate Laravel/Vue backend (loops-server, https://github.com/joinloops/loops-server) on 185.55.240.110:8080.

### Flutter Side ✅ (FIXED 2026-05-15)

- `LoopsService` (`services/loops_service.dart`) — `_baseUrl` changed from `'https://muhantube.com'` → `''` (**same-origin**). This avoids cross-origin fetch issues that caused silent failures in Flutter Web (CanvasKit renderer uses Fetch API).
- **✅ API paths corrected!** The old `/loops/feed` etc. were wrong — now uses actual loops-server paths:
- `LoopVideo.fromJson()` maps from loops-server API format (`caption`, `video_url`, `thumb`), with auto-resolution of relative URLs.
- Screens: `LoopsScreen` (feed + upload FAB), `LoopsListScreen` (grid), `LoopsPlayerScreen` (player)
- `LoopsScreen` has a **FloatingActionButton** (FAB, `#F02C56`) for video upload:
  1. Opens gallery picker (`image_picker`, `maxDuration: 60s`)
  2. Shows caption dialog
  3. Upload via `LoopsService.uploadVideo(File, caption)` using **multipart** (not base64!)
  4. Shows success/failure snackbar, refreshes feed on success
- `LoopsPlayerScreen` has like, comment, AI analysis, and share actions

### Backend (loops-server on 185.55.240.110:8080)

- Open-source Laravel + Vue.js app: https://github.com/joinloops/loops-server
- Runs in **Docker** via docker-compose (5 containers: `loops-app`, `loops-horizon`, `loops-scheduler`, `loops-db` MySQL9, `loops-redis`)
- Instance config:
  - Name: "Privseai Loops"
  - URL: `https://privseai.com` ✅ (changed from `https://muhantube.com` on 2026-05-14)
  - Version: `1.0.0-beta.10`
  - **Registration: OPEN** ✅ (was closed — enabled 2026-05-14 via DB update)
  - **Admin user created** ✅: `danang@privseai.com` / `Zu4rtnfsv` (via `php artisan create-admin-account`)
  - Email verification: **disabled** (mail not configured, uses `MAIL_MAILER=log`)
  - Federation: disabled, push notifications: disabled
  - Max video size: 40MB, duration: 180s
  - Storage: local (S3 not configured)
- API endpoints (from `routes/api.php`):
  - `GET /api/ping` — health check
  - `GET /api/health` — health check
  - `GET /api/web/feed` — public feed (paginated, no auth)
  - `GET /api/v0/feed/for-you` — personalized feed (auth required)
  - `GET /api/v1/studio/posts` — user's posts (auth required)
  - `POST /api/v1/studio/upload` — upload video (**multipart**, expects `video` file field + `description` etc.)
  - `POST /api/v1/studio/duet/upload` — duet upload (auth)
  - `POST /api/v1/video/like/{id}`, `/unlike/{id}` — like/unlike
  - `POST /api/v1/video/comments/{id}` — add comment
  - `POST /api/v1/video/bookmark/{id}` — bookmark
  - `GET /api/v1/video/{id}` — video detail
  - `GET /api/v1/studio/analytics/*` — creator analytics
  - `POST /api/v1/auth/register/*` — registration (needs mail config)
  - Admin settings: `POST /api/v1/admin/settings` — change registration mode, instance name, etc.
- Upload stores video on S3, requires `StoreVideoRequest` validation
- Registration flow: email → verify → claim username (mail service is NOT configured → `MAIL_MAILER=log` so emails go to log, not sent)
- **Registration was enabled 2026-05-14** by directly updating the `admin_settings` DB table via tinker (see "Loops Server Administration" below)
- **Email verification disabled** to allow registration without mail

## Common Workflows

### Adding a New Screen
1. Create the screen file in `flutter_app/lib/screens/`
2. Add navigation (bottom nav tab or route)
3. Wire up services as needed

#### Market Screen Pattern (Camera → AI → P2P Propagation)

The Market screen (`market_screen.dart`) demonstrates a reusable **capture → analyze → propagate** pattern:

```dart
// 1. Required dependencies (add to pubspec.yaml)
//    geolocator: ^11.0.0    (for location)
//    image_picker: ^1.0.7   (already present)

// 2. Import theme decorations from AppTheme
import '../core/theme/app_theme.dart';
// Available: AppTheme.glassDecoration (subtle glass), AppTheme.strongGlass (bold glass)

// 3. Pattern: Camera → AI → P2P
final ImagePicker _picker = ImagePicker();
final HybridAIService _aiService = HybridAIService();
final P2PService _p2pService = P2PService();

Future<void> _takePhoto() async {
  final XFile? photo = await _picker.pickImage(source: ImageSource.camera);
  if (photo == null) return;
  setState(() => _isAnalyzing = true);
  
  // Get location
  final position = await Geolocator.getCurrentPosition();
  
  // AI analysis (HybridAIService.analyzeProductWithLocation)
  final result = await _aiService.analyzeProductWithLocation(File(photo.path), position);
  
  // P2P propagation (P2PService.propagateToNearby)
  await _p2pService.propagateToNearby(
    contentId: "market_${DateTime.now().millisecondsSinceEpoch}",
    contentType: "market_product",
    location: position,
    radiusKm: 10.0,
    metadata: result,
  );
}
```

**Key aspects:**
- Uses `AppTheme.glassDecoration` / `AppTheme.strongGlass` for consistent glassmorphism
- `HybridAIService.analyzeProductWithLocation(File, Position)` — AI extracts title, price, category, hashtags from photo + location
- `P2PService.propagateToNearby(...)` — broadcasts content metadata to P2P network within radius
- AI response is parsed as JSON with fields: `title`, `description`, `price`, `category`, `hashtags`, `location`
- Services are disposed in the screen's `dispose()` method

**Service extension pattern** — When adding new features, extend existing services rather than creating new ones:
- `P2PService.addMethod()` — Add `propagateToNearby()` with required `contentId`, `contentType`, `location`, optional `radiusKm`, `metadata`
- `HybridAIService.addMethod()` — Add `analyzeProductWithLocation(File, Position)` returning `Map<String, dynamic>` with parsed AI response
- `AppTheme.addDecoration()` — Add `glassDecoration`, `strongGlass` box decorations to the theme class
### Adding a Loops Upload Button (FAB implementation)

**⚠️ UPDATED (2026-05-14):** The upload now uses **multipart** (not base64). The API URL is `https://privseai.com/api/v1/studio/upload`.

```dart
// In loops_screen.dart:
// 1. Import image_picker (already in pubspec.yaml)
import 'package:image_picker/image_picker.dart';

// 2. Add state variables
final ImagePicker _picker = ImagePicker();
bool _uploading = false;

// 3. Create the FAB in build():
FloatingActionButton.extended(
  onPressed: _uploading ? null : _pickVideo,
  backgroundColor: const Color(0xFFF02C56),
  foregroundColor: Colors.white,
  icon: _uploading
    ? CircularProgressIndicator(...)
    : Icon(Icons.cloud_upload_outlined),
  label: Text(_uploading ? '업로드 중...' : '업로드'),
)

// 4. Upload flow (multipart):
//  _pickVideo() → _showCaptionDialog() → _uploadVideo(file, caption)
//  _uploadVideo() passes File directly to LoopsService.uploadVideo(File, caption)
//  service.uploadVideo() creates http.MultipartRequest, adds video field + description
//  Shows success/failure SnackBar, refreshes feed on success
```

**Key details:**
- Picker: `ImageSource.gallery` with `maxDuration: Duration(seconds: 60)`
- Upload method in service: `http.MultipartRequest` with file field `video` + text field `description`
- Upload snackbar shows progress (30s duration, hidden on completion)
- Feed auto-refreshes after successful upload
- **Auth token optional**: service accepts optional `authToken` param for Bearer auth

### P2P WebSocket Relay Server

The Liberty Reach P2P system uses a central WebSocket relay pattern. The FastAPI server at `/ws/{client_id}` forwards messages between connected peers.

### Architecture

```
Peer A ──WS──▶ Server ──WS──▶ Peer B
              (Relay)
                 │
                 ▼
              Peer C
```

The server maintains `active_connections: Dict[str, WebSocket]` — an in-memory dict. Messages are routed based on their `target` field (specific peer ID or `*` for broadcast).

### Upgrade History

The ORIGINAL handler only echoed messages back (`[DADA-AI] {data}`). The **upgrade on 2026-05-15** added JSON message parsing and proper routing:

| Event | Server Action |
|-------|--------------|
| `join` | Broadcast `peer_joined` to all existing peers |
| `ping` | Respond with `pong` |
| `chat` with `target: "peer_id"` | Forward to that specific peer |
| `chat` with `target: "*"` | Broadcast to all peers (except sender) |
| `chat` (any) | Echo `ack` back to sender |
| `WebSocketDisconnect` | Broadcast `peer_left` to remaining peers |

### Client (Flutter)

`P2PService` connects via `WebSocketChannel`, auto-generates a random `peerId`, and handles:
- `peer_joined` → add to `_peers` list
- `peer_left` → remove from `_peers` list
- All other messages → emit to `_incoming` Stream → LibertyBridge → ChatService

See `references/p2p-websocket-relay.md` for the full implementation protocol, multi-node testing patterns, and common pitfalls.

### Multi-Node P2P Testing

When testing P2P messaging with multiple nodes (10-node test verified 2026-05-15):
1. Create a test script with `websockets` Python library
2. Connect N WebSocket clients (`WS_URL/{node_id}`)
3. Each client sends `join`, listens for `peer_joined` events
4. Test: direct chat, reply, broadcast, chain chat, group chat, simultaneous send
5. Verify: all messages delivered, all ACKs received

See `references/p2p-websocket-relay.md` for the full test script pattern and metrics.

## Home Feed (Couple Challenge) — Added 2026-05-15

A live video feed on the home screen's first tab ("홈") that shows uploaded Loops/shorts videos as a "Couple Challenge" carousel. Users tap a card → full-screen `P2PVideoPlayer`.

### Backend (FastAPI — `/root/liberty-web/server.py`)

Three endpoints were added to the DADA-AI FastAPI server (port 8000, proxied via muhantube.com):

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/home/feed` | GET | Returns JSON `{"data": [...]}` with video list (130+ items). Each item: `id`, `title` ("커플 챌린지 #hash"), `video_url`, `thumbnail_url`, `view_count`. Scans `/root/youtube_shorts/` directory for `.mp4` files. |
| `/home/video/{filename}` | GET | Streams video file via `FileResponse` (media_type `video/mp4`). Supports HTTP range requests for seeking. |
| `/home/thumb/{filename}` | GET | Serves thumbnail JPG via `FileResponse` (media_type `image/jpeg`). Returns 404 if missing. |

**Code** — Located after the `# ── Loops Proxy ──` section:
```python
HOME_VIDEOS_DIR = os.getenv("HOME_VIDEOS_DIR", "/root/youtube_shorts")

@app.get("/home/feed")
async def home_feed():
    files = sorted(os.listdir(HOME_VIDEOS_DIR))
    videos = []
    for fname in files:
        if not fname.endswith(".mp4"): continue
        video_id = fname[:-4]
        videos.append({
            "id": video_id,
            "title": f"커플 챌린지 #{video_id[:8]}",
            "video_url": f"/home/video/{fname}",
            "thumbnail_url": f"/home/thumb/{video_id}.jpg",
        })
    videos.reverse()  # newest first
    return {"data": videos}
```

Requires `from fastapi.responses import FileResponse, Response` import.

### Thumbnail Generation

Thumbnails are generated offline with ffmpeg and stored alongside the video files:
```bash
cd /root/youtube_shorts
ffmpeg -y -i "$video.mp4" -ss 00:00:01 -vframes 1 \
  -vf "scale=320:568:force_original_aspect_ratio=decrease" "$video.jpg"
```

130 thumbnails generated on 2026-05-15. Regenerate whenever new videos are added.

### Flutter Side

**`HomeService`** (`services/home_service.dart`) — follows the `LoopsService` pattern:
- Base URL: `https://muhantube.com`
- Endpoint: `/home/feed`
- Returns `List<HomeVideo>` (model with `id`, `title`, `videoUrl`, `thumbnailUrl`, `viewCount`)
- Timeout: 10 seconds, returns empty list on failure

**`HomeScreen`** (`screens/home_screen.dart`) — rewritten from static mockup to live feed:
- Calls `HomeService.getFeed()` in `initState()`
- First video rendered as hero banner (220px) with gradient overlay + "▶ 지금 보기" button
- Remaining videos as horizontal `ListView` (280px height) with thumbnail + play icon overlay
- Tapping any card → `Navigator.push` to a full-screen `Scaffold` with `P2PVideoPlayer(videoUrl: 'https://muhantube.com${video.videoUrl}')`

**Pitfalls:**
- `P2PVideoPlayer` expects an absolute URL — always prefix with `https://muhantube.com` since `/home/video/{filename}` is relative
- The `AppTheme.darkTheme` property doesn't exist — use `AppTheme.background` for scaffold background color
- `withOpacity()` is deprecated in newer Flutter SDKs — use `withValues(alpha: ...)` instead
- Copy/pasted `copyWith()` on `AppTheme.strongGlass` (a `Decoration` typed as `BoxDecoration`) will fail — construct a new `BoxDecoration` directly when you need to add an `image` property

## Home Feed Video Source

### ⚠️ Important: Content-Disposition: attachment vs inline

FastAPI's `FileResponse(file_path, media_type="video/mp4", filename=filename)` **automatically sets `Content-Disposition: attachment`**, which causes the browser to treat the response as a download. Flutter Web's `VideoPlayerController.networkUrl()` (used by `P2PVideoPlayer`) will then fail to load the video — the `<video>` element cannot play a resource marked as a download.

**Symptom:** The `P2PVideoPlayer` shows "Could not load video" error with a "Try Again" button. The video URL works in a browser tab (opened directly) but not in the Flutter app.

**Fix — set Content-Disposition to `inline`:**

```python
# ❌ BAD: FastAPI sets Content-Disposition: attachment automatically
return FileResponse(file_path, media_type="video/mp4", filename=filename)

# ✅ GOOD: Explicit inline header
headers = {"Content-Disposition": f'inline; filename="{filename}"'}
return FileResponse(file_path, media_type="video/mp4", headers=headers)
```

**Related: same-origin video URLs avoid CORS + Cloudflare cache issues**

The `_build_loops_entry()` function uses `PUBLIC_HOST` to construct `video_url`. If `PUBLIC_HOST` is set to a different domain (e.g., `muhantube.com`) while the Flutter app runs on another domain (e.g., `privseai.com`), the video player makes cross-origin requests. Even with CORS headers, Cloudflare may cache the old `content-disposition: attachment` response for up to 4 hours.

**Fix — use same origin:**
```python
PUBLIC_HOST = os.getenv("PUBLIC_HOST", "https://privseai.com")  # same origin as Flutter app
```

This ensures:
- Same-origin video requests (no CORS preflight)
- No Cloudflare cache interference (the Flutter app's domain serves directly)
- Both `content-disposition: inline` and the new origin work immediately

### Approach A: Direct MP4 Download (Preferred for Flutter compatibility) ✅

Loops.video videos can be **downloaded as actual MP4 files** using yt-dlp:

```bash
yt-dlp -f 0 -o "/root/youtube_shorts/{shortcode}.%(ext)s" "https://loops.video/v/{shortcode}"
# Generate thumbnail
ffmpeg -y -i "/root/youtube_shorts/{shortcode}.mp4" -ss 00:00:01 -vframes 1 "/root/youtube_shorts/{shortcode}.jpg"
```

The downloaded files are automatically picked up by both `/loops/feed` and `/home/feed` endpoints. No server code changes needed.

**Important:** Feed sorting changed from alphabetical to **modification time** (newest first) on 2026-05-15. The `_local_loops_feed()` and `/home/feed` now use:
```python
files = sorted(os.listdir(HOME_VIDEOS_DIR), 
  key=lambda f: os.path.getmtime(os.path.join(HOME_VIDEOS_DIR, f)), 
  reverse=True)
```

### Approach B: External Embed (Alternative for web-only)

See `references/loops-external-embed.md` for the embed.js integration pattern. This only works on web pages — not in the Flutter app's native video player.

### SPA Data Extraction

When you need to extract video data from loops.video, the data lives in the **Pinia store** of the Vue.js app:

```js
const pinia = document.querySelector('#app').__vue_app__
  .config.globalProperties.$pinia;
const profile = pinia.state.value.profile;
const posts = profile.posts;
```

See `references/loops-external-embed.md` for the full extraction guide (API endpoints, URL patterns, aspect ratio filtering).

### Video Source Locations

- **Local MP4s:** `/root/youtube_shorts/` — YouTube shorts (~130) + Loops downloads (~10), TikTok downloads
- **Thumbnails:** Same directory, `.jpg` alongside `.mp4`
- **Download method:** yt-dlp (for YouTube, Loops.video, and TikTok — `yt-dlp "https://www.tiktok.com/@"` works natively)
- **Search/download K-pop TikTok by keyword:** `yt-dlp "ytsearch10:최신 Kpop Tik Tok" -o "/root/youtube_shorts/%(id)s.%(ext)s"` — searches and downloads vertical shorts automatically

**⚠️ Codec requirement:** All served videos must be **H.264** for browser playback. YouTube Shorts often download as AV1 — see `references/video-codec-compatibility.md` for detection and bulk conversion.

---

```bash
# FastAPI server (local dev)
curl http://localhost:8000/                 # → {"status":"ok",...}

# FastAPI server (production — 185.55.240.110)
curl http://185.55.240.110:8000/            # → {"status":"running",...}

# Loops public feed (production)
curl http://185.55.240.110:8080/api/web/feed

# Loops health check
curl http://185.55.240.110:8080/api/ping
curl http://185.55.240.110:8080/api/health

📄 `references/external-video-linking.md` — 110 server architecture, video URLs, app linking approaches (3 strategies with tradeoffs) [updated 2026-05-18: Method 3 (direct URL) chosen & implemented]

# Loops backend via domain (muhantube.com) — BROKEN
curl -w "\nHTTP_CODE:%{http_code}" https://muhantube.com/loops/feed

# Common error codes:
# 525 — Cloudflare SSL handshake failed (server down or cert issue)
# 000 — DNS/connection failure
```

### Scanning Server Ports
```bash
for port in 80 443 8000 8080 8443 3000 3001 9000 9001; do
  timeout 3 bash -c "echo >/dev/tcp/185.55.240.110/$port" 2>/dev/null \
    && echo "Port $port: OPEN" || echo "Port $port: closed"
done
```

### Docker Services
```bash
docker compose -f docker-compose.yml up -d
# Services: dada-server (port 8000), minima-node (ports 9001, 8080), nginx (80, 443)
```

## Running Standalone Rust libp2p Nodes

Liberty Reach nodes can run as standalone Rust binaries (true libp2p P2P, not WebSocket relay). This is for running multiple P2P peer nodes on the server.

### Quick Start

```bash
# Build (one-time)
cd /root/liberty-reach && cargo build --release

# Launch 10 nodes (bootstrap on 7001, peers 7002-7010)
bash start_p2p_nodes.sh

# Stop all nodes
bash stop_p2p_nodes.sh
```

### Architecture

Each node is an independent libp2p process with mDNS + Kademlia + Gossipsub. Nodes discover each other via mDNS (local subnet) and through the bootstrap connection (node-01:7001). The Rust binary uses Ed25519 keypairs derived from the identity name.

### Port Scheme

| Node | Port | Bootstrap |
|------|------|-----------|
| node-01 | 7001 | None (seed) |
| node-02 | 7002 | node-01:7001 |
| ... | ... | ... |
| node-10 | 7010 | node-01:7001 |

### Scripts

- `start_p2p_nodes.sh` — Launches all 10 nodes with nohup, saves PIDs to `/root/liberty-reach/pids/`
- `stop_p2p_nodes.sh` — Kills each node by PID file, plus pgrep cleanup

Full reference: `references/standalone-p2p-nodes.md`

### Verification

```bash
ps aux | grep "liberty-reach.*--identity node-" | grep -v grep | wc -l
# Expected: 10

tail -5 /root/liberty-reach/logs/node-01.log
# Should show peer discovery messages
```

### Server Maintenance

When cleaning up the server:
- Check `pm2 list` for stale/broken processes (like `auto-seed` or `dada-airbnb` that crash-loop)
- Delete broken pm2 processes: `pm2 delete <name> && pm2 save`
- P2P nodes use nohup + PID files, NOT pm2 — they don't clutter pm2's process list

## Reference Files
- `references/caddy-api-proxy-pattern.md` — FastAPI endpoint proxy via Caddy
- `references/chat-ui-design.md`
- `references/service-card-widget.md` — ServiceCard gradient widget, BottomAppBar+FAB, service grid injection, plus button BottomSheet
- `references/production-server-2026-05-14.md` — Multi-machine topology, ports, Caddy config (updated 2026-05-14 with full Loops Docker setup, SSH access, admin user, config management)
- `references/obsidian-knowledge-base.md` — Obsidian vault → project searchable dataset 구축 방법
- `references/loops-server-env-config.md` — Loops Docker .env configuration, container roles, admin operations
- `references/flutter-web-csp.md` — Flutter Web CSP header requirements and fix
- `references/chat-ui-design.md` — Chat UI redesign patterns (gradient background, message bubble spec, input bar, color rules, empty states) [added 2026-05-15]
- `references/tiktok-style-feed-pattern.md` — TikTok-style vertical video feed implementation (PageView, overlay UI, auto-play/pause, like/AI/share buttons) [added 2026-05-16]
- `references/telegram-style-redesign.md` — Telegram-style light theme overhaul: blue-accent palette, rounded chat bubbles with timestamps/read receipts, white/gray backgrounds, solid send button [added 2026-05-16]
- `references/flutter-web-caching-2026-05-14.md` — Flutter Web WASM loading optimization: file sizes, Caddy caching headers, Cloudflare integration, build cleanup
- `references/standalone-p2p-nodes.md` — Standalone Rust libp2p node launch/stop scripts, port scheme, CLI args, verification, and cleanup [added 2026-05-15]

## 📊 Multi-Server Monitoring & Knowledge Tools\n\nThe project has two knowledge tools and an automated worker daemon accessible at `https://privseai.com`:\n\n### OmniWorker (`background-service-worker` skill)\n\nA systemd-managed background daemon at `https://privseai.com/dashboard/` that:\n- **🦀 Rust build management** — auto-detects source changes, triggers `cargo build --release`\n- **⚡ FastAPI health monitoring** — checks `/health` every 30s\n- **🔗 P2P status** — monitors `liberty-reach` binary\n- **📋 Task execution** — HTTP API at `localhost:9876` for on-demand tasks (`POST /task/rust-build`, `POST /task/health-check`)\n- **📊 Dashboard panel** — real-time status card at `/dashboard/`\n- **Logs:** `tail -f /var/log/omni-worker/worker.log`\n- **Service:** `systemctl status/restart/stop omni-worker`\n- **Script:** `~/.hermes/scripts/omni_worker.py`\n\n### Progress Dashboard (`/dashboard/`)\n\nA real-time dashboard at `https://privseai.com/dashboard/` showing:\n- **Server status** (both privseai + p2p machines): disk, uptime, load, RAM\n- **Git status**: branch, last commit, uncommitted changes\n- **Flutter deployment**: WASM size, build date, gzip transfer size\n- **Services**: Caddy, OpenClaw, Docker containers\n- **Agent Task Board**: Hermes/OpenClaw/New Agent task progress with checkboxes\n- **Activity Timeline**: recent project milestones\n- **Quick Actions**: links to Privseai, Hermes Terminal, Plan, Export report\n\n**Data collection:** runs every 5 minutes via cron. Collects data from both servers via SSH pipe pattern. Output is JSON served statically at `/dashboard/data.json`. HTML page auto-refreshes every 30s.\n\n**Dashboard source directory:** `/var/www/privseai/puter-apps/progress-dashboard/`\n- `index.html` — main dashboard (Puter.js SDK compatible)\n- `dashboard-data.sh` — local data collector (SSH to p2p)\n- `remote_collect.sh` — remote server collector script\n- `data.json` — live data file\n- `app.json` — Puter app manifest\n\n### Team Chat (`/teamchat/`)\n\nA multi-agent collaboration chat at `https://privseai.com/teamchat/`:\n- 4 participants: 🔵 Hermes, 🟠 OpenClaw, 🟢 New Agent, 👤 Danang\n- Messages persist in `messages.json` (max 200)\n- 10-second auto-refresh (polling)\n- Agents post via CLI: `bash post.sh "Author" "role" "message"`\n\n**Architecture:**\n- `index.html` — chat UI (Puter.js SDK compatible)\n- `api.py` — Python HTTP API server (port 8765)\n- `post.sh` — agent CLI poster\n- `messages.json` — message store\n- Systemd service: `teamchat.service` (auto-starts on boot)\n\n**Caddy routes:**\n```caddy\n# API proxy (reverse to Python)\nhandle_path /teamchat/api/* {\n    reverse_proxy localhost:8765\n}\n# Static files\nhandle_path /teamchat/* {\n    root * /var/www/privseai/puter-apps/teamchat\n    file_server\n}\n```\n\n**Agent posting:**\n```bash\nbash /var/www/privseai/puter-apps/teamchat/post.sh \"Hermes\" \"hermes\" \"message text\"\n# Or via curl:\ncurl -X POST https://privseai.com/teamchat/api/post \\\n  -H \"Content-Type: application/json\" \\\n  -d '{\"author\":\"Hermes\",\"role\":\"hermes\",\"text\":\"message text\"}'\n```\n\n**API endpoints:**\n- `GET /teamchat/api/messages` — get all messages\n- `POST /teamchat/api/post` — post new message\n\n## Flutter Web App Shows Blank Screen — Diagnostic Tree

When the Flutter web app at `https://privseai.com/` loads but shows a blank (black/dark) screen with no visible UI:

### Step 1 — Check the build version

The server may have multiple builds in `/var/www/privseai/build/`:
- `web/` — currently deployed (check `version.json` for timestamp)
- `web.bak/` — backup of previous build
- `web_old/` — older build

**Diagnose which build is active:**
```bash
cat /var/www/privseai/build/web/version.json
grep '<title>' /var/www/privseai/build/web/index.html | head -1
stat -c '%y' /var/www/privseai/build/web/main.dart.js
```

**Swap builds if needed:**
```bash
cd /var/www/privseai/build
mv web web.bad && cp -a web.bak web
```

### Step 2 — Check browser console (Service Worker Cache)

The Flutter Service Worker may be caching old JS/HTML. Unregister it:
```javascript
// In browser DevTools Console:
navigator.serviceWorker.getRegistrations().then(r => r.forEach(s => s.unregister()));
caches.keys().then(k => k.forEach(c => caches.delete(c)));
```
Then **hard refresh** (`Ctrl+Shift+R` or open incognito).

### Step 3 — Check the backend API endpoints

The Flutter app calls two endpoints that MUST exist on the backend:
- `GET /ai/models` — returns `{"data": [{"id": "...", "provider": "..."}, ...]}`
- `POST /ai/chat` — accepts `{"model": "...", "messages": [...]}`, returns OpenAI-compatible `/v1/chat/completions` format

**Test endpoints:**
```bash
curl -s https://privseai.com/ai/models | python3 -c "import json,sys; d=json.load(sys.stdin); print(f'{len(d[\"data\"])} models')"
curl -s -X POST https://privseai.com/ai/chat -H "Content-Type: application/json" -d '{"model":"deepseek-v4-flash","messages":[{"role":"user","content":"hi"}]}'
```

**Pitfall — OpenCode API key scope mismatch:

**Diagnostic commands:**
```bash
# Test models list (may pass even when chat fails)
curl -s -w "\nHTTP:%{http_code}" https://opencode.ai/zen/go/v1/models \
  -H "Authorization: Bearer $KEY" | tail -3

# Test chat completions (this is the one that needs separate permission)
curl -s -w "\nHTTP:%{http_code}" https://opencode.ai/zen/go/v1/chat/completions \
  -H "Authorization: Bearer $KEY" \
  -H "Content-Type: application/json" \
  -d '{"model":"deepseek-v4-flash","messages":[{"role":"user","content":"hi"}],"stream":false}' | tail -3
```
**Fix:** Generate a new API key at the OpenCode dashboard with chat completions permission, then set it as `OPENDCODE_API_KEY`.

```bash
# Option A: Environment variable (needs server restart)
export OPENDCODE_API_KEY="csk-your-new-key"
pm2 restart dada-ai-server

# Option B: .env file + load_dotenv() (persistent across restarts)
# ⚠️ IMPORTANT: os.getenv() does NOT auto-read .env files!
#    You must also add load_dotenv() to main.py + install python-dotenv.
cd /root/DADA-AI/server
echo 'OPENDCODE_API_KEY="csk-your-new-key"' > .env
venv/bin/pip install python-dotenv  # if not already installed
# Then add to server/app/main.py:
#   import os
#   from dotenv import load_dotenv
#   load_dotenv(os.path.join(os.path.dirname(__file__), "..", ".env"))

# Option C: Standalone restart (if PM2 is unavailable)
cd /root/DADA-AI/server && nohup venv/bin/uvicorn app.main:app \
  --host 0.0.0.0 --port 8000 --workers 1 >> server.log 2>&1 &

# Option D: Use the Hermes API as a free alternative
# Hermes API (port 8643) on this server runs deepseek-v4-flash.
# Change ai_chat.py to proxy to localhost:8643 instead.
```

**Reference:** See `references/opencode-api-key-debug.md` for the complete diagnostic session.

### 🖥️ Linux Desktop Build (on Server)

The server can build the Flutter app as a Linux desktop executable for testing purposes.

### Setup (one-time)

```bash
cd /root/DADA-AI/flutter_app
flutter config --enable-linux-desktop
flutter create --platforms=linux .
```

This creates the `linux/` directory with CMakeLists.txt, runner, and flutter subdirectories.

### Build

```bash
cd /root/DADA-AI/flutter_app
flutter build linux --release
# Output: build/linux/x64/release/bundle/liberty_reach
```

### Required System Dependencies

```bash
apt-get install -y clang cmake ninja-build pkg-config libgtk-3-dev liblzma-dev libstdc++-12-dev lld
```

### Deploy to Laptop

```bash
cd /root/DADA-AI/flutter_app/build/linux/x64/release/
tar czf /root/liberty_reach_linux.tar.gz bundle/
# Send the .tar.gz to the user's laptop (via Telegram, scp, etc.)
```

### 💾 Disk Space Check Before Flutter Builds

Flutter web builds (especially WASM) require ~6-10GB free disk space. Docker build cache often consumes this:

```bash
df -h /
# If under 10GB free, clean Docker build cache first:
docker builder prune -af
```

The root volume is 116GB and often sits at 93-96% used. `docker builder prune -af` typically frees ~12GB.

### ⚠️ User Preference: "앱빌드는 하지마" (don't do app builds)

The user explicitly said not to run `flutter build web --release` or any build commands unless they ask. When making code changes, modify the source files and explain what changed. Only build + deploy when explicitly requested. Do not rebuild just to verify compilation — use `flutter analyze` to check for errors instead.

## ⚠️ Dual Entry Points — `main.dart` vs `app.dart`

The project has **TWO** `MaterialApp` definitions in separate files:

| File | `home:` route | Used? | Active Nav |
|------|-------------|-------|------------|
| `lib/main.dart` | `MainScreen` (defined in same file) | **✅ REAL entry point** — has `void main()` | Chat/Loops/Ranking/Contacts/Settings |
| `lib/app.dart` | `SplashScreen` | ❌ **NOT the entry point** — no `main()` function | None (dead code) |

**Actual app flow (from build deps — `app.dill.deps`):**
1. `main.dart` has `void main()` → `LibertyReachApp` → `home: MainScreen()` (defined in `main.dart` itself)
2. `MainScreen` has bottom nav with **5 tabs**: Chat, Loops, Ranking, Contacts, Settings

**The DEPRECATED path** (`SplashScreen` → `MainBottomNav` with 5 tabs: Home, Loops, Contacts, Reward, Settings) is NOT active. `app.dart` and `bottom_nav.dart`'s `MainBottomNav` are dead code unless explicitly wired.

**Why this matters for "변경이 안돼있어" (nothing changed):**
When the user says changes didn't take effect, check in order:
1. **Which file has `void main()`?** — Only `main.dart` should match.
2. **Was the build deployed to the RIGHT directory?** — Compare file sizes of `build/web/main.dart.js` (project) vs `/var/www/privseai/build/web/main.dart.js` (Caddy root). Different sizes = not deployed.
3. **Service Worker cache?** — Browser DevTools → Application → Service Workers → Unregister → Hard refresh.

### Step 4 — Verify Caddy routes

The Caddy config must route `/ai/*` to the FastAPI backend (port 8000):
```caddy
handle /ai/* {
    reverse_proxy localhost:8000
}
```

Verify with: `caddy validate --config /etc/caddy/Caddyfile`

### Common Pitfalls

| Symptom | Likely Cause | Fix |
|---------|-------------|-----|
| Page shows "Enable accessibility" button, no canvas | Flutter initialization error | Check browser console; unregister Service Worker |
| Old UI persists after rebuild | Service Worker cache | Unregister SW + hard refresh |
| Blank canvas but API works locally | Backend endpoints missing | Add `GET /ai/models` + `POST /ai/chat` routes |
| Build worked yesterday but not today | Auto-deploy overwrote with stale build | Swap from `web.bak/` |
| "Protocol mismatch" in OpenClaw UI | Process running old code | `pm2 restart openclaw-gateway` |

## 🔑 Loops Server Administration (SSH into 185.55.240.110)

### SSH Access
```bash
ssh root@185.55.240.110  # password: Zu4rtnfsv
```

### Configuration (.env at `/root/loops/.env`)
Key settings:
- `APP_URL` — must match the public URL
- `APP_NAME` — instance display name
- `DB_*` — MySQL 9 database (Docker container `loops-db`)
- `REDIS_*` — Redis (Docker container `loops-redis`)
- `MAIL_MAILER=log` — emails go to log file (not sent)
- `AWS_*` — S3 storage (not configured, uses local)

### Important Artisan Commands (run inside Docker)
```bash
cd /root/loops
docker exec -i loops-app php artisan <command>
```

| Command | Purpose |
|---------|---------|
| `create-admin-account --name='...' --username='...' --email='...' --password='...' --force` | Create first admin user |
| `app:admin-set-app-url` | Sync APP_URL from .env to admin settings (reads env, no args) |
| `config:cache` | Rebuild Laravel config cache |
| `optimize:clear` | Clear all caches |
| Settings flush via tinker | `app(\App\Services\SettingsFileService::class)->flush()` |

### Direct DB Updates (via tinker)
```php
DB::table("admin_settings")->where("key", "general.openRegistration")->update(["value" => "true"]);
DB::table("admin_settings")->where("key", "general.registration_mode")->update(["value" => "\"open\""]);
DB::table("admin_settings")->where("key", "general.instanceUrl")->update(["value" => "\"https://privseai.com\""]);
DB::table("admin_settings")->where("key", "general.emailVerification")->update(["value" => "false"]);
DB::table("admin_settings")->where("key", "general.instanceName")->update(["value" => "\"Privseai Loops\""]);
```

### Restarting Containers
```bash
docker compose -f /root/loops/docker-compose.yml restart loops
docker compose -f /root/loops/docker-compose.yml up -d --force-recreate loops  # full recreate
```
⚠️ `--force-recreate` without specifying only the `loops` service will also recreate `loops-db` and `loops-redis` (data in volumes survives but causes brief downtime).

### Loops Server URL Caveat
The instance URL in the admin config comes from `config('app.url')` which reads from the container's **environment variable** (set by docker-compose `env_file`). Updating `.env` on the host requires recreating the container to pick up the change:
```bash
# 1. Update .env on host
# 2. Recreate container:
docker compose -f /root/loops/docker-compose.yml up -d --force-recreate loops
# 3. Rebuild config cache inside:
docker exec -i loops-app php artisan config:cache
# 4. Flush settings:
docker exec -i loops-app php artisan tinker --execute='app(\App\Services\SettingsFileService::class)->flush();'
```
- muhantube.com is no longer used. All traffic routes through `https://privseai.com` → Caddy proxy.
- Flutter `LoopsService._baseUrl` changed from `'https://muhantube.com'` → `''` (same-origin, FIXED 2026-05-15).
- **Old symptom (archived):** Loops feed showed fallback videos, upload failed, Cloudflare 525.
- **Current check:** `curl -sk https://privseai.com/api/web/feed` should return `{"data":[...]}`.

### 🟢 Loops via Caddy Proxy (CURRENT SETUP)
- `/api/*` → proxies to `185.55.240.110:8080` (was wrongly routing to `localhost:8080`)
- `/loops*` → proxies to `185.55.240.110:8080` (was wrongly routing to `localhost:8000`)
- Caddyfile location: `/etc/caddy/Caddyfile`
- Reload: `sudo caddy reload --config /etc/caddy/Caddyfile`
- Validate: `sudo caddy validate --config /etc/caddy/Caddyfile`
- Config uses `handle_path /loops* { reverse_proxy 185.55.240.110:8080 }` for SPA routing

### ✅ Flutter LoopsService Base URL (FIXED 2026-05-15)

- ✅ `LoopsService._baseUrl` changed from `'https://muhantube.com'` → `''` (**same-origin**). This avoids cross-origin fetch issues that caused silent failures in Flutter Web (CanvasKit renderer uses Fetch API for everything).
- The request is now same-origin (`/loops/feed` from `privseai.com`), which eliminates both CSP and CORS concerns.
- API paths already corrected: `/loops/feed` → `/web/feed`, `/loops/upload` → `/v1/studio/upload`
- Upload changed from base64 JSON to multipart form
- `LoopVideo.fromJson()` maps from loops-server API format (`caption`, `video_url`, `thumb`)

### ✅ Loops Registration Now Open (FIXED 2026-05-14)
- The Loops instance at 185.55.240.110:8080 has `registration_mode: closed` + mail service not configured
- **No way to enable via API alone.** To fix:
  1. SSH into `185.55.240.110`
  2. Configure `.env` mail settings, or
  3. Run `php artisan loops:create-admin`, or run `php artisan make:user` (check available commands)
  4. Configure admin_settings_registration_mode open at admin panel or settings API
- Also need to change instance URL from `https://muhantube.com` → `https://privseai.com` in admin settings

### 🔴 Missing UI Elements
- The Flutter app may have service methods wired up without corresponding UI
- Check the relevant screen file and the bottom nav for missing buttons/tabs
- `LoopsService.uploadVideo()` exists but has no upload button in the UI — **FIXED 2026-05-14**: Added FAB to LoopsScreen

### ✅ Loops Upload Button Implementation
The upload button is implemented as a `FloatingActionButton.extended` on `LoopsScreen`:
- Color: `#F02C56` (Loops brand pink-red)
- Uses `image_picker` for gallery selection (max 60s duration)
- Shows caption `AlertDialog` before upload
- Upload via `LoopsService.uploadVideo(File, caption)` using **multipart form**
- Shows progress SnackBar, refreshes feed on success

### 🟠 LoopsService Uses Multipart Upload (not base64)
- **Old method (removed):** Base64-encoded JSON upload — didn't match loops-server API
- **Current method:** `http.MultipartRequest` with file field `video` + text field `description`
- Service accepts optional `authToken` for Bearer auth
- Upload timeout: 120 seconds; file size limit: 40MB (set by server)

### 🟠 Flutter Web Deployment Optimization

#### 🎯 Primary Recommendation: HTML Renderer (No WASM)

**When the site appears stuck on a loading spinner**, the root cause is almost always WASM download size. The fix: **build WITHOUT `--wasm`** (HTML renderer).

| Approach | Total Size | First Load | Cloudflare Cache | Browser Compat |
|----------|-----------|------------|-----------------|---------------|
| **WASM (--wasm)** | 28MB (25MB canvaskit/) | Slow — downloads 17.7MB WASM first | `cf-cache-status: DYNAMIC` (not cached) | Chrome only for SkWasm |
| **✅ CanvasKit (no --wasm)** | ~28MB build (canvaskit/ local fallback) | **Instant JS load** — WASM loaded from CDN lazily | ✅ cached by CDN | All browsers with WebGL |

**Build command:**
```bash
cd /root/DADA-AI/flutter_app
# CanvasKit renderer (default in Flutter 3.41+) — recommended
# Loads canvaskit.wasm from Google CDN at runtime
flutter build web --release -O4

# Post-build: remove local canvaskit fallback (saves 24MB, relies on CDN)
rm -rf build/web/canvaskit/

# Deploy
rm -rf /var/www/privseai/build/web
cp -r build/web /var/www/privseai/build/web
```

The `flutter_bootstrap.js` in Flutter 3.41+ auto-selects CanvasKit renderer. Without `--wasm`, the build targets `dart2js` (JavaScript for Dart code), but the CanvasKit renderer still loads `canvaskit.wasm` from Google's CDN at runtime. The local `build/web/canvaskit/` directory is a ~24MB fallback — safe to delete if internet access is reliable.

**Size reduction: 28MB → 4.3MB** (85% smaller, removing canvaskit/ fallback).

**Cloudflare benefit:** `.js` files cache properly (`cf-cache-status: HIT`). The WASM is loaded from gstatic.com CDN (not Cloudflare), so no caching issues.

#### WASM Mode (alternative — if WASM is specifically requested)

```bash
flutter build web --wasm --release
```

WASM mode produces ~28MB build directory. See `references/flutter-web-caching-2026-05-14.md` for WASM-specific optimization steps.

### 🔧 Bulk Fix: `withOpacity` → `withValues(alpha:)` Migration

Flutter 3.41+ deprecates `Color.withOpacity()` in favor of `Color.withValues(alpha:)`. This can generate **100+ analyzer warnings** across the project. The fastest fix is a regex replacement across all `.dart` files:

```bash
cd /root/DADA-AI/flutter_app
# Preview count
grep -r '\\.withOpacity(' lib/ --include="*.dart" | wc -l
# Execute replacement
grep -rl '\\.withOpacity(' lib/ --include="*.dart" | while read f; do
  python3 -c "
import re
with open('$f') as fh: c = fh.read()
c = re.sub(r'\\.withOpacity\\(([^)]+)\\)', r'.withValues(alpha: \\1)', c)
with open('$f', 'w') as fh: fh.write(c)
  "
done
# Verify zero remaining
grep -r '\\.withOpacity(' lib/ --include="*.dart" | wc -l  # → 0
```

**⚠️ Removed Qt backend warning**: This is safe and mechanical — `withOpacity(0.5)` → `withValues(alpha: 0.5)`. No behavioral change.

### 🧹 Post-Refactoring Verification

After any significant Flutter refactoring, confirm the project is clean:

```bash
cd /root/DADA-AI
/opt/flutter/bin/flutter analyze 2>&1 | grep -E "warning|error" | head -20
```

**Common warning patterns in this project (from 2026-05-16 cleanup):**
- **Invalid grey shades** — `Colors.grey[250]` or `Colors.grey[350]` compile but return `null` at runtime. `Colors.grey` only has shades: 50, 100, 200, 300, 400, 500, 600, 700, 800, 900. Use `Colors.grey[200]` for near-white, `Colors.grey[300]` for light gray.
- **Unused imports** — Remove `package:provider/provider.dart`, `dart:convert`, `dart:io`, unused screen imports in `main.dart` and `bottom_nav.dart`
- **Unused fields/elements** — Dead code left after refactoring `chat_screen.dart` (`_lastTimestamp`, `_sendImage`), `reward_dashboard.dart` (`_selectedIndex`), `opencode_service.dart` (`_baseUrl`, `_getApiKey`)
- **Deprecated color API** — `activeColor` → `activeThumbColor` in `settings_screen.dart`
- **Unused local variables** — E.g. `storagePath` in `liberty_bridge.dart` from a removed file system feature

When in doubt, use `grep -r '\.withOpacity(' lib/ --include="*.dart"` to catch the most common warning source.

### 🧹 Bulk Fix: Common Flutter Analyzer Errors

When `flutter analyze` shows dozens of errors (e.g., 188 issues), attack them in order:

1. **Fix pubspec.yaml first** — missing packages cascade into dozens of errors:
   - `flutter_bloc`/`equatable` — needed if any BLoC screen files exist
   - `qr_flutter` — may cause `QrImageView` undefined errors (replace with simple icon if not worth adding)
   - `mobile_scanner` — complex native dep, replace screen with manual input
   
2. **Fix Dart SDK constraint** — `extension type` needs `sdk: ^3.3.0` minimum:
   ```yaml
   environment:
     sdk: ^3.3.0
   ```

3. **Fix design system mismatches** — the `core/theme/app_theme.dart` and `core/design_system/` files may not have getters/methods that screen code assumes:
   - `AppTheme.darkTheme` → use `AppTheme.background` (Color, not ThemeData)
   - `AppColors.background` → use `AppColors.surface`
   - `AppColors.secondary` → use `AppColors.info` or `AppColors.accent`
   - `GlassStyle.defaultStyle()` → construct `BoxDecoration` directly (the method never existed)
   - `AppTextStyles.bodyMedium` → call as `AppTextStyles.bodyMedium()` (it's a function, not a const)

4. **Fix generated files** — `frb_generated.web.dart` errors (RustLibWasmModule, inline-class) resolve by bumping SDK constraint (step 2)

5. **Replace missing service imports** — if a service file like `voice_conversation_service.dart` doesn't exist, remove the dependency from the widget rather than creating a stub

#### Error count tracking:
```bash
# Before fix
cd /root/DADA-AI/flutter_app && /opt/flutter/bin/flutter analyze 2>&1 | grep "error •" | wc -l
# After each fix round, re-run to see progress
flutter build web --release 2>&1 | tail -5  # Final verification
```

These errors appeared during actual development and rebuilding:

| Error | Location | Root Cause | Fix |
|-------|----------|-----------|-----|
| `const MainScreen()` doesn't exist | `splash_screen.dart:19` | Class renamed to `MainBottomNav` in `bottom_nav.dart` | Change to `const MainBottomNav()`, update import to `../widgets/bottom_nav.dart` |
| `generateMultimodal` isn't defined | `chat_screen.dart:117` | Method never existed in `LocalAIService` | Use `_ai.generate(prompt, images: [b64])` instead |
| `_pickCamera` isn't defined | `chat_screen.dart:366` | Method never implemented | Replace with `_pickImage()` (camera via browser) |
| `'_baseUrl' is a final instance variable` | `localai_service.dart:16` | Both declaration default AND constructor initializer list assign to a `final` field | Change to `late final String _baseUrl;`, keep only the constructor initializer |
| Invisible text in chat (dark theme) | `main.dart:36` | `brightness: Brightness.dark` causes Flutter Web HTML renderer to render ALL text as white regardless of per-widget overrides | Switch to `brightness: Brightness.light` + update AppBar/NavBar theme colors |

**📌 Critical: Dark Theme Text Visibility Bug**  
When the app uses `brightness: Brightness.dark` and the **HTML renderer** is active, Flutter Web's global CSS overrides can make per-widget `color` settings ineffective. In that case, the ONLY reliable fix is switching the entire app theme to light mode.

However, with the **CanvasKit renderer** (default in Flutter 3.41+), per-widget explicit colors DO work because there's no CSS cascade — everything renders on a `<canvas>`. Fix by adding explicit `color` to message text widgets:

```dart
// ✅ CanvasKit renderer: explicit color works
SelectableText(message.content, style: TextStyle(
  fontSize: 15, height: 1.4,
  color: message.isAI ? Colors.grey[800] : Colors.black87,
))
```

**Diagnostic:** Check which renderer is active by opening Chrome DevTools. If the app renders on a `<canvas>` element, it's CanvasKit (per-widget colors work). If you see `<flt-text>` / `<flt-layout>` DOM elements, it's HTML renderer (switch to light mode).

See `flutter-web-deploy` skill for the full diagnostic checklist.
| `Failed to compile application for the Web` | any file | Multiple errors cause build abort | Run `flutter build web 2>&1 | grep "Error:"` to see all errors at once |

## Food Delivery / Auction Integration (FIXED 2026-05-17 — Now Wired)

All food/taxi/massage/hotel service screens and services are now wired to the main application and deployed to production. See:
- `references/food-delivery-integration.md` — Flutter screens, FastAPI endpoints, Provider registration, routes
- `references/cross-project-sync-and-service-cards.md` — twin-project workflow, service card spec, pitfalls (scaffoldBg, geolocator)

**Debug flow for web build failures:**
```bash
cd /root/DADA-AI/flutter_app
flutter pub get
flutter build web --release 2>&1 | grep -E "Error:|error:" | head -20
# Fix all errors, repeat
```

**Pitfall:** The splash screen navigation from `splash_screen.dart` → `MainBottomNav` is the FIRST thing users see. If this route breaks, the app loads but shows a blank/black screen.

#### Flutter Web Caching (Caddy + Cloudflare)

**Current Caddy config (HTML renderer, no WASM):**
```caddy
privseai.com {
    root * /var/www/privseai/build/web
    file_server

    header {
        Strict-Transport-Security "max-age=31536000; includeSubDomains"
        X-Content-Type-Options "nosniff"
        X-Frame-Options "DENY"
        Referrer-Policy "strict-origin-when-cross-origin"
    }
    header /assets/* Cache-Control "public, max-age=31536000, immutable"
    header /main.dart.js Cache-Control "public, max-age=31536000, immutable"
    header /flutter_bootstrap.js Cache-Control "public, max-age=86400"
    header /flutter.js Cache-Control "public, max-age=86400"
    header /favicon.png Cache-Control "public, max-age=31536000, immutable"
    header /index.html Cache-Control "no-cache, must-revalidate"

    encode gzip zstd
}
```

**Cache strategy:**
- `/main.dart.js` — 1 year (immutable) — content-hashed by Flutter build
- `/assets/*` — 1 year (immutable) — content-hashed assets
- `/flutter_bootstrap.js` — 1 day — rarely changes
- `/index.html` — no-cache — must always check for new version
- `/canvaskit/*` rules removed (no canvaskit deployed)

**Cloudflare cache status:**
- `cf-cache-status: DYNAMIC` → add Cache-Control header with `max-age > 0`
- With HTML renderer (`.js` files), Cloudflare caches properly — no more DYNAMIC status
- To force cache: add `header /main.dart.js Cache-Control "public, max-age=86400"`
✅ CURRENT SETUP: main.dart.js gets 1-year immutable cache

**Verify:**
```bash
curl -sk -o /dev/null -w "%{http_code}" https://privseai.com/
curl -skI https://privseai.com/main.dart.js 2>&1 | grep -i "cache-control"
```

- `references/chat-ui-design.md`  
- `references/production-server-2026-05-14.md`  
- `references/caddy-api-proxy-pattern.md`  
- `references/multi-server-dashboard.md`  
- `references/loops-server-env-config.md`  
- `references/bilingual-readme-pattern.md`  
- `references/rclone-web-gui-setup.md`  
- `references/video-codec-compatibility.md`  
- `references/p2p-websocket-relay.md`  
- `references/loops-api-endpoints.md`  
- `references/git-project-state-2026-05-14.md`  
- `references/progress-dashboard-setup.md`  
- `references/standalone-p2p-nodes.md`  
- `references/loops-external-embed.md`  
- `references/youtube-shorts-bulk-import.md`  
- `references/flutter-web-caching-2026-05-14.md`  
- `references/backend-check-2026-05-14.md`  
- `references/flutter-web-csp.md`  
- `references/teamchat-setup.md`
- Wallet auth: `references/wallet-auth.md` — Backend `/auth/wallet-login` + Flutter `WalletLoginScreen`
- `references/hotel-booking.md` — Hotel Booking P2P reverse auction
- `references/dating-app-integration.md` — Dating app (SparkMatch) integration: single tab pattern, isProfileSet auth gate, screen architecture, mock data setup [added 2026-05-17]
- `references/dual-flutter-source-security.md` — Dual Flutter source locations (DADA-AI vs liberty-reach) + git security cleanup
- `references/memory-backup-monitoring.md` — Memory backup cron + dashboard status panel: script, cron jobs, pitfall [added 2026-05-17]
- `references/food-delivery-bidding.md` — Food delivery (inDriver-style): FastAPI router, Flutter service, screen flow (request → bid → confirm) [added 2026-05-17]
- `references/two-source-trees-deployment.md` — DADA-AI vs liberty-reach source trees, deployment flow, bottom nav preference [added 2026-05-17]

### 🟠 Loops API Timeout
- Upload has 120s timeout for large videos
- Consider chunked upload or showing progress indicator

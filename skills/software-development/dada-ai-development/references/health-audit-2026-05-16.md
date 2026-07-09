# DADA-AI Project Health Audit — 2026-05-16

Comprehensive audit across all project components.

## Layer 1: Git Status

- Branch: `main`, up to date with `origin/main` (no divergence)
- **Uncommitted changes:** `server.py` (CORS headers for video), `server/app/main.py` (ai_chat router), new untracked file `server/app/routers/ai_chat.py` and `server/start.sh`
- No conflict markers found

## 🔴 Layer 2: Flutter Frontend — Critical Issues

**188 analyzer issues total.**

### Build-Blocking Errors (2):
1. `ai_response_bubble.dart:102` — `argument_type_not_assignable`: `TextStyle Function({Color? color})` can't be assigned to `TextStyle?`
2. `test/widget_test.dart:16` — `MyApp` isn't a class (`creation_with_non_type`)

### Missing Dependencies (20 errors in bloc/):
- `flutter_bloc` and `equatable` packages **not in pubspec.yaml** but imported by `bloc/chat_bloc.dart`, `bloc/chat_event.dart`, `bloc/chat_state.dart`
- Results in 20+ cascade errors (extends_non_class, undefined_method, undefined_class, undefined_identifier)

### `withOpacity()` Deprecation (160+ warnings):
- `withOpacity()` is deprecated in Flutter 3.41+. Use `.withValues(alpha: ...)` instead.
- Files affected: `ai_response_bubble.dart`, `bottom_nav.dart`, `chat_input_bar.dart`, `glass_rank_card.dart`, `loops_preview_bar.dart`, `p2p_video_player.dart`, `voice_input_button.dart`

### Minor Issues:
- Unused imports: `live_commerce_screen.dart` in `bottom_nav.dart`, `dart:io` in `chat_input_bar.dart`
- `use_build_context_synchronously` in `chat_input_bar.dart:93`

### Current Build State
- Deployed build at `/var/www/privseai/build/web/` is from 2026-05-16 06:54 UTC
- `main.dart.js` is 3MB — would likely fail to rebuild with current code

## 🔴 Layer 3: Backend API — Route Gap

**FastAPI registered routes (only 9):**
```
GET  /
GET  /health
POST /ai/chat
POST /ai/code-assist
GET  /ai/models
```

**Frontend calls these endpoints that DON'T EXIST:**
```
/loops/feed          → 404 (LoopsService.getFeed)
/loops/video/:id     → 404 (LoopsService.getVideo)
/loops/upload        → 404 (LoopsService.uploadVideo)
/leaderboard/all     → 404 (LeaderboardService.getLeaderboard)
/leaderboard/stats   → 404 (LeaderboardService.getStats)
/leaderboard/my-rank → 404 (LeaderboardService.getMyRank)
/leaderboard/weekly  → 404
/leaderboard/monthly → 404
/leaderboard/creators → 404
```

Plus services targeting `https://muhantube.com` (domain-specific, not on privseai):
- `/commerce/analyze`, `/commerce/trending`
- `/home/feed`, `/home/video/:filename`
- `/blockchain/reward`

**Backend compiles and loads OK:** `python3 -c "from app.main import app"` succeeds.

## Layer 4: PM2 Service Health

| Service | Status | Restarts | Uptime | Memory |
|---------|--------|----------|--------|--------|
| dada-ai-server | ✅ online | 1 | 5h | 24.6MB |
| openclaw-gateway | ✅ online | 112 | 2h | 457.8MB |
| opencode-server | ✅ online | 0 | 8h | 45.4MB |
| opencode-telegram-bot | ✅ online | 0 | 8h | 147.2MB |

**openclaw-gateway restarts:** 112 times — caused by invalid config key `agents.defaults.systemInstructions` (removed in v2026.5.12). Now stable after config fix.

## 🟡 Layer 5: Caddy CSP — Potential Parse Issue

```
Content-Security-Policy "default-src 'self'; ... script-src 'self' 'unsafe-inline' 'unsafe-eval' 'wasm-unsafe-eval' https://www.gstatic.com  worker-src 'self' blob:; ..."
```

The `script-src` value ends with `https://www.gstatic.com  worker-src` — there's a double space before `worker-src`. While this may parse correctly, it's worth checking that `worker-src` isn't being swallowed by the last `script-src` origin.

Caddy is running fine, no recent errors.

## Layer 6: System Resources

- Disk: 78% used (90G of 116G, 26G free)
- Memory: 2.3G used / 6.5G free / 13G available
- No immediate resource pressure

## Layer 7: Rust Build Chain

- `cargo check` passes with 10 warnings (unused methods, etc.)
- Binary binary at `/root/liberty-reach/target/release/liberty-reach`: built 2026-05-15
- **No P2P nodes currently running** (process not found)

## Layer 8: Port Inventory

Key listening ports on privseai:
- 22 (SSH), 80/443 (Caddy), 8000 (FastAPI), 5572 (rclone Web UI), 5573 (rclone WebDAV)
- 8384 (Syncthing), 8643 (Hermes API), 18789 (OpenClaw Gateway)
- 4096 (OpenCode Server)

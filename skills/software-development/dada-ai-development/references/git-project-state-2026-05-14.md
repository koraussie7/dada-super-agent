# DADA-AI Git Project State (2026-05-14)

## Overview
The DADA-AI/Liberty Reach project is undergoing a **clean architecture restructuring** via interactive rebase. The rebase was **paused mid-flight** with 6 remaining commits. This document captures the exact state for any agent picking up the codebase.

## Git State

### Current State
- **Repo:** `/root/DADA-AI/`
- **Branch:** `main` (no branch, rebasing)
- **Remote:** `origin/main`, `origin/opencode/brave-wolf`
- **HEAD:** `081cc64` — "Update README.md" (the base commit for the rebase)

### Rebase Status
```
interactive rebase in progress; onto 081cc64
Last command done: pick da51b36 (refactor: restructure to clean architecture)
Remaining: 6 commits to pick
```

### Commits Queued (in order)
```
pick 21f5b10 fix: resolve Flutter web build errors - animateTo duration param and nullable peerId
pick c0d853e fix: web-compatible image picker and correct model name gemma-4-e2b-it
pick 76fe067 fix: proper XFile handling for Flutter web image picker
pick 7d0a9c5 fix: remove cross_file dep, XFile from image_picker
pick 30b9105 feat: switch from LocalAI to Ollama (llava:7b) for stable vision support
pick a6348b8 Initial full project commit from OpenCode - 2026-05-12 14:23
```

### Conflict
Only `README.md` has a conflict: `both added` (the rebase-injected README vs existing).

### Staged Files
**67 files staged** (from the `da51b36` commit) — this is the clean architecture restructuring:

| Directory | Purpose |
|-----------|---------|
| `flutter_app/lib/core/` | Constants, theme |
| `flutter_app/lib/features/` | Feature modules: ai_agents, chat, loops, profile, reward, voice |
| `flutter_app/lib/shared/` | Shared models, services, widgets |
| `rust_core/` | Rust backend (moved from `/root/liberty-reach/src/`) |
| `server/` | Python FastAPI server |
| `docker/` | Dockerized deployment |
| `docs/` | Architecture, roadmap, tokenomics, privacy |

### Unstaged Changes
**34 files modified** — additional changes on top of the staged architecture:

| File | Likely Issue |
|------|-------------|
| `flutter_app/lib/app.dart` | App entry point changes |
| `flutter_app/lib/main.dart` | Main entry changes |
| `flutter_app/lib/services/*` | Service additions (hybrid_ai, leaderboard, loops, etc.) |
| `flutter_app/lib/screens/*` | Screen updates (chat, contacts, settings, splash) |
| `flutter_app/lib/widgets/*` | Widget changes |
| `flutter_app/pubspec.yaml` | Dependency updates |
| `rust_core/src/lib.rs` | Rust core changes |

### Untracked Files
**~30 untracked files** — new screens, services, widgets, and config files that exist on disk but have never been committed:
- `flutter_app/lib/screens/home_screen.dart`, `leaderboard_screen.dart`, `loops_screen.dart`, etc.
- `flutter_app/lib/services/commerce_service.dart`, `loops_service.dart`, etc.
- `flutter_app/lib/widgets/bottom_nav.dart`, `chat_input_bar.dart`, etc.
- `flutter_app/web/index.html` (deployed build)

## How to Resume

```bash
cd /root/DADA-AI

# Check current state
git status

# Resume rebase
git rebase --continue
# Resolve README.md conflict (accept current staging version or merge)

# After all 6 commits applied
git status  # should show clean working tree

# Then commit the unstaged changes
git add -A
git commit -m "[agent] feat: apply remaining UI/backend changes"
```

## Architecture After Restructuring

```
/root/DADA-AI/
├── flutter_app/          # Flutter Web frontend (port 8000)
│   └── lib/
│       ├── core/         # Constants, theme, design system
│       ├── features/     # Feature modules (clean architecture)
│       │   ├── chat/
│       │   ├── loops/
│       │   ├── ai_agents/
│       │   ├── profile/
│       │   ├── reward/
│       │   └── voice/
│       ├── shared/       # Shared widgets/services/models
│       └── screens/      # Screen files (legacy)
├── rust_core/            # Rust libp2p backend
│   └── src/
│       ├── ai/           # LocalAI/Hyperspace AI service
│       ├── api/          # HTTP API
│       ├── crypto/       # Noise protocol
│       ├── p2p/          # libp2p swarm
│       ├── ranking/      # Ranking system
│       └── storage/      # SQLite storage
├── server/               # Python FastAPI server
├── docker/               # Docker configs
└── docs/                 # Architecture, roadmap, tokenomics
```

## Related Resources
- `PLAN.md` at repo root — Multi-agent completion plan
- References in this skill — Caddy config, Flutter caching, backend checks

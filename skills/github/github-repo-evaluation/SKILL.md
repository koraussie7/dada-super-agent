---
name: github-repo-evaluation
description: "Quickly evaluate a GitHub repo: clone, identify tech stack, detect backend presence, and report findings. Covers Flutter, Firebase, Go, Node.js, and general projects."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [GitHub, Evaluation, Tech Stack, Backend Detection, Flutter, Firebase]
    related_skills: [github-repo-management, codebase-inspection]
---

# GitHub Repository Evaluation

Quickly evaluate any GitHub repo to determine its tech stack, whether it has a backend (and what kind), and overall project structure. Designed for rapid project discovery — clone → inspect → report.

## When to Use

- User sends multiple GitHub URLs and asks "does this have a backend?"
- User asking "what tech stack does this use?"
- Rapid-fire project evaluation loop
- Determining if a repo is UI-only vs full-stack

## Method

### Step 1 — Clone (pick one)

```bash
# Fast shallow clone (preferred for evaluation)
git clone --depth 1 https://github.com/owner/repo-name.git ~/repo-name

# Or full clone
git clone https://github.com/owner/repo-name.git ~/repo-name
```

### Step 2 — Quick Structure Scan

```bash
cd ~/repo-name

# Show root-level files and dirs
ls -la

# Quick file scan — identify key config files
find . -maxdepth 2 -type f | head -40

# Check README for project description
head -30 README.md
```

### Step 3 — Backend Detection Checklist

Check these indicators in order. First match wins.

**Primary signal — config files tell the story:**

| Signal | File to check | Means |
|--------|---------------|-------|
| `firebase_core` dep | `pubspec.yaml` | **Firebase BaaS** (no custom backend) |
| `cloud_firestore` dep | `pubspec.yaml` | Firebase Firestore backend |
| `firebase_auth` dep | `pubspec.yaml` | Firebase Auth |
| `google-services.json` | `android/app/` | Firebase project configured |
| `firebase_app_id_file.json` | `ios/` or `macos/` | Firebase iOS/macOS configured |
| `go.mod` at root | `go.mod` | **Go backend** (check `cmd/` for services) |
| `Dockerfile` + `docker-compose.yml` | `deployments/` or root | Containerized backend |
| `server/` or `backend/` dir | root listing | Custom backend |
| `api/` dir with server code | `api/` | Custom API backend |
| `package.json` w/ express/fastify | `package.json` | **Node.js backend** |
| `requirements.txt` + Flask/Django | `requirements.txt` | **Python backend** |
| `Gemfile` + Rails | `Gemfile` | Ruby on Rails backend |

**Secondary signal — platform config files confirm Firebase setup even if pubspec.yaml is ambiguous:**

```bash
# Check for Android Firebase plugin
grep -r "google-services" android/app/build.gradle 2>/dev/null
# Check for iOS Firebase config
ls ios/firebase_app_id_file.json 2>/dev/null && echo "iOS Firebase configured"
# Check for macOS Firebase config
ls macos/firebase_app_id_file.json 2>/dev/null && echo "macOS Firebase configured"
```

If pubspec.yaml lacks firebase deps but platform config files exist, this may indicate a **partial migration** (Dart code updated but platform config not cleaned up).

For **Flutter projects specifically** — always check `pubspec.yaml`:

```bash
head -65 pubspec.yaml | grep -E "firebase|http|graphql|amplify|dart_frog|server"
```

- `firebase_core` + `cloud_firestore` → Firebase BaaS
- `http` + REST endpoints in source → custom HTTP client to a server
- `graphql_flutter` → GraphQL backend
- No backend-related deps at all → **UI-only**

**Three-category classification (always use this):**

| Category | Backend | Detection Signal |
|----------|---------|-----------------|
| **UI-only** | ❌ None | No networking deps, no server dirs, no firebase |
| **Firebase BaaS** | ✅ Firebase | firebase_core + cloud_firestore + platform config files |
| **Custom Backend** | ✅ Custom | go.mod / package.json w/ express / server/ dir / Dockerfile |

### Step 4 — Categorize

| Category | Backend | When |
|----------|---------|------|
| **UI-only** | ❌ None | Pure frontend, no networking deps |
| **Firebase BaaS** | ✅ Firebase | Uses firebase_core, cloud_firestore, etc. |
| **Custom Backend** | ✅ Custom | Go/Node/Python/Rails server | 
| **Full-stack Suite** | ✅ Custom | Multiple frontends + backend microservices |

### Step 5 — Report Concisely

Use a compact table format:

```
| 프로젝트 | 백엔드 | 방식 |
|----------|--------|------|
| repo-name | ✅/❌ | Firebase / Go / UI-only |
```

## Flutter-Specific Detection

When evaluating Flutter projects, check:

1. **pubspec.yaml** → list all dependencies, especially firebase_*, http, graphql
2. **lib/** structure → look for provider, BLoC, GetX patterns
3. **android/ios/macos/linux/windows** → multi-platform targets
4. **firebase_options.dart** → Firebase configured
5. **Assets** → images, fonts, animations

Common detection patterns for Flutter FoodPanda-like clones:
- `pubspec.yaml` with only UI deps + `http` → **May have backend API calls but server code not in this repo**
- `pubspec.yaml` with firebase deps → **Firebase BaaS**
- Pure UI widgets + static assets → **UI-only**

## Pitfalls

1. **Shallow clone is fast but lacks git history** — fine for evaluation, bad for development
2. **README may be in a foreign language** — README can be in Arabic, French, etc. Look for recognizable keywords (API, backend, server, architecture diagram)
3. **Multi-repo projects** — the backend might be in a SEPARATE repo not linked in the README
4. **Firebase is still a backend** — firebase-backed apps are not "backend-free," they use BaaS
5. **Next.js can be full-stack** — check for API routes in `pages/api/` or `app/api/`

## Example Session

User: `https://github.com/user/some-app — backend?`

```bash
# Clone shallow
cd ~ && git clone --depth 1 https://github.com/user/some-app.git

# Quick check
cd ~/some-app
ls -la
head -60 pubspec.yaml 2>/dev/null && grep -E "firebase|http|server" pubspec.yaml
```

Found firebase_core + cloud_firestore → "✅ Firebase BaaS"
No backend deps at all → "❌ UI-only"

## Related Skills

- `github-repo-management` — for deeper repo operations (fork, release, CI)
- `codebase-inspection` — for LOC/metrics analysis
- `github-code-review` — for reviewing PRs

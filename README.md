# DADA Super Agent — Unlimited AI Endpoint (UAE)

> **Unlimited AI Endpoint**: Proactive Agent + 9Router + OmniRoute + IPFS Eternal Memory + P2P Collective Intelligence

## Architecture

```
┌──────────────────────────────────────────────────────────────┐
│                        UAE PLATFORM                          │
├──────────────────────────────────────────────────────────────┤
│                                                              │
│  User CLI (OpenClaw / Claude Code / Cursor / Cline)          │
│         │                                                     │
│         ▼                                                     │
│  ┌─────────────────── 1️⃣ 9Router ───────────────────┐        │
│  │  Tier 1: 구독 모델 (Claude Code Pro)              │        │
│  │  Tier 2: 저렴한 API (GLM $0.6/1M, DeepSeek)       │        │
│  │  Tier 3: OpenCode Free (no auth, 무료)            │        │
│  │  └── RTK Token Saver: 토큰 20-40% 절약             │        │
│  └─────────────────────────────────────────────────────────── │
│         │                                                     │
│         ▼                                                     │
│  ┌─────────────────── 2️⃣ OmniRoute ──────────────────┐        │
│  │  290+ 프로바이더 (90개 무료)                        │        │
│  │  500+ 모델 자동 fallback                            │        │
│  │  Caveman 압축: 토큰 95% 절약                        │        │
│  └─────────────────────────────────────────────────────────── │
│         │                                                     │
│         ▼                                                     │
│  ┌─────────────────── 3️⃣ OpenCode ───────────────────┐        │
│  │  추천인 시스템 / 크레딧 / $0 시작                    │        │
│  │  $5/friend → 28 friends = Lifetime Free             │        │
│  └─────────────────────────────────────────────────────────── │
│                                                              │
│  ┌──────────── 4️⃣ UAE Core Services ────────────┐           │
│  │  • Proactive AI Agent (OpenClaw 기반)          │           │
│  │  • IPFS Eternal Memory (영구 저장소)            │           │
│  │  • Loops 통합 (숏비디오 + IPFS 백업)            │           │
│  │  • P2P Collective Intelligence                 │           │
│  │  • n8n Automation Engine                       │           │
│  └────────────────────────────────────────────────────── │
│                                                              │
└──────────────────────────────────────────────────────────────┘
```

## Quick Start

### 1. Install UAE Core + AI Routers

```bash
# Install all dependencies
cd deploy && ./install-uae.sh

# Or install individually
npm install -g 9router          # 9Router (스마트 AI 라우터)
npm install -g omniroute         # OmniRoute (AI 게이트웨이)
```

### 2. Start UAE Server

```bash
node uae/server.js
# or PM2
pm2 start uae/server.js --name uae
```

### 3. Configure AI Routing

```bash
# 9Router: Add OpenCode Free as provider
9router config add-provider opencode-free

# OmniRoute: Enable Caveman compression
omniroute config set compression 95
```

## Modules

| Module | Description | Status |
|--------|-------------|--------|
| `uae/` | UAE Core Server + API | 🚧 Building |
| `routers/` | 9Router + OmniRoute 통합 | 🚧 Building |
| `deploy/` | 설치/배포 스크립트 | 🚧 Building |
| `ipfs/` | IPFS 영구 저장소 | 📋 Plan |
| `apps/` | UAE 애플리케이션 | 📋 Plan |
| `scripts/` | Hermes 기존 스크립트 | ✅ Ready |

## License

MIT — Built on OpenClaw, 9Router, OmniRoute, OpenCode

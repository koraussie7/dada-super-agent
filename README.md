# DADA Super Agent — UAE (Unlimited AI Endpoint)
> **Unlimited AI Endpoint**: Proactive Agent + 9Router + OmniRoute + IPFS Eternal Memory + P2P Collective Intelligence + n8n + Obsidian

## 🧬 통합 레포지토리

```
dada-super-agent/          ← UAE Unified Repository
│
├── 🚀 uae/                ← UAE Core Server (Express API)
│   ├── server.js          ←   AI routing + VPN + status
│   └── package.json       ←   Dependencies
│
├── 📡 server/             ← 서버 사이드
│   ├── api/               ←   uae/server.js 라우트
│   ├── python/            ←   DADA-AI server.py (FastAPI) + OpenMythos
│   ├── routes/            ←   추가 API 라우트
│   └── models/            ←   LocalAI + LLM 모델 설정
│
├── 📱 apps/               ← 애플리케이션
│   ├── flutter/           ←   DADA-AI Flutter 앱 (채팅, AI 에이전트)
│   ├── agent-mesh/        ←   dada-agent-mesh (Rust P2P + agent service)
│   │   ├── rust-p2p/      ←     Rust P2P 네트워킹
│   │   └── agent-service/ ←     AI Agent 서비스
│   ├── hermes-skills/     ←   DADA-AI Hermes 스킬
│   └── openclaw/          ←   OpenClaw 코어 (-AI-agent fork)
│
├── 🔀 routers/            ← AI 라우팅
│   ├── 9router/           ←   9Router 통합
│   ├── omniroute/         ←   OmniRoute 통합
│   └── combo/             ←   uae-router.js (3-tier 통합 라우터)
│
├── 🤖 automations/        ← 자동화
│   └── n8n/               ←   n8n 워크플로우 엔진
│       ├── workflows/     ←     4개 기본 워크플로우
│       └── credentials/   ←     API 키 / 인증
│
├── 🧠 memory/             ← 메모리 & 지식
│   ├── obsidian/          ←   옵시디언 볼트 연동
│   │   ├── docs/          ←     UAE 비즈니스 문서 13개
│   │   ├── sync.sh        ←     동기화 스크립트
│   │   └── INDEX.md       ←     문서 인덱스
│   └── (daily logs)       ←   에이전트 일일 로그
│
├── 🌐 ipfs/               ← 영구 저장소
│   └── backup.sh          ←   IPFS 백업 스크립트
│
├── 📦 deploy/             ← 배포
│   ├── install-uae.sh     ←   풀 설치 스크립트
│   ├── pm2.uae.json       ←   PM2 설정 (uae, 9router, omniroute)
│   └── docker-compose.yml ←   Docker (agent-mesh)
│
├── 📄 docs/               ← 문서
│   ├── architecture.md    ←   DADA-AI 아키텍처
│   ├── roadmap.md         ←   로드맵
│   ├── tokenomics.md      ←   토크노믹스
│   └── privacy.md         ←   프라이버시
│
├── 📜 scripts/            ← Hermes + 기존 스크립트 (39개)
│
└── ✅ README.md (you are here)
```

## 3-Tier AI Routing

```
User Prompt
    │
    ▼
┌──────────────────── Tier 1: 9Router ───────────────────┐
│  • 40+ providers, RTK token saver (20-40% 절약)        │
│  • 구독 모델 → API → OpenCode Free auto fallback        │
└─────────────────────────────────────────────────────────┘
    │ (fallback on fail)
    ▼
┌──────────────────── Tier 2: OmniRoute ──────────────────┐
│  • 290+ providers (90+ 무료), 500+ models               │
│  • Caveman 압축 (토큰 95% 절약)                         │
└─────────────────────────────────────────────────────────┘
    │ (fallback on fail)
    ▼
┌──────────────────── Tier 3: OpenCode Free ──────────────┐
│  • 완전 무료, no auth needed                             │
│  • $5/referral → 28 friends = Lifetime Free              │
└─────────────────────────────────────────────────────────┘
```

## 자동화 (n8n)

| Workflow | Trigger | Description |
|----------|---------|-------------|
| UAE AI Router | Webhook | 3-tier AI 라우팅 (9Router → OmniRoute → OpenCode) |
| Obsidian Sync | Daily 06:00 | UAE 문서 동기화 + Git push + IPFS 백업 |
| Loops Backup | Hourly | 신규 영상 IPFS 업로드 |
| Referral Tracker | Weekly | OpenCode 추천인 체크 + 구독 업데이트 |

## Origins

이 레포는 5개의 레포지토리를 통합했습니다:

| Source | Content | Integrated As |
|--------|---------|---------------|
| [koraussie7/DADA-AI](https://github.com/koraussie7/DADA-AI) | Flutter + Python + Skills | `apps/flutter/`, `server/python/`, `apps/hermes-skills/` |
| [koraussie7/dada-agent-mesh](https://github.com/koraussie7/dada-agent-mesh) | Rust P2P + Agent Service | `apps/agent-mesh/` |
| [koraussie7/-AI-agent](https://github.com/koraussie7/-AI-agent) | OpenClaw + OpenMythos | `apps/openclaw/`, `server/python/open_mythos/` |
| [koraussie7/dada-super-agent](https://github.com/koraussie7/dada-super-agent) | UAE Framework + Hermes | `uae/`, `routers/`, `scripts/` |
| `/root/obsidian-vault/` | UAE Business Docs | `memory/obsidian/docs/` |

## Quick Start

```bash
# 1. Install AI routers + UAE server
cd deploy && bash install-uae.sh

# 2. Start n8n automation
cd automations/n8n && docker-compose up -d

# 3. Sync Obsidian docs
bash memory/obsidian/sync.sh

# 4. Check UAE status
curl http://localhost:3001/api/uae/status
```

## Architecture Vision

```
User
  │
  ├── 📱 Flutter App ────┐
  ├── 💬 Telegram Bot ───┤
  └── 🖥️ OpenClaw Agent ─┘
          │
          ▼
  ┌───────────── UAE Server ─────────────┐
  │  • Express API (port 3001)           │
  │  • FastAPI Python (DADA-AI)          │
  │  • OpenMythos Multi-Agent            │
  │  • Rust P2P Network                  │
  └──────────────────────────────────────┘
          │
  ┌───────┴──────────────────┬───────────┐
  ▼                          ▼           ▼
9Router                 OmniRoute    OpenCode
(Tier 1)                (Tier 2)    (Tier 3)
  │                          │           │
  └──────────────────────────┴───────────┘
          │
          ▼
  ┌───────── AI Model Providers ─────────┐
  │  Claude, OpenAI, DeepSeek, GLM,     │
  │  Groq, HuggingFace, Ollama, etc     │
  └──────────────────────────────────────┘
          │
  ┌───────┴──────────────────────────────┐
  ▼                                      ▼
n8n Automation                    IPFS Eternal Memory
  • Obsidian Sync                    • Chain Protocol
  • Loops Backup                     • Knowledge DHT
  • Referral Tracker                  • P2P Storage
  • VPN Config                        • Decentralized
```

## License & Credits

- Built on: OpenClaw, 9Router, OmniRoute, OpenCode
- Stack: Node.js, Python, Dart/Flutter, Rust
- Docs: Obsidian vault at `/root/obsidian-vault/`

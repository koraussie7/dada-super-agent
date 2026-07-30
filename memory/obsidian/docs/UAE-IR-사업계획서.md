---
created: 2026-07-30
tags: [IR, business-plan, investment, UAE, AI, startup]
---

# UAE (Unlimited AI Endpoint) — 투자 유치용 사업계획서

> **"당신의 모든 것이 영원히 기록됩니다."**
> 
> Your AI never dies. It never forgets.

---

## 📋 목차

1. [Executive Summary](#1-executive-summary)
2. [문제 정의 & 솔루션](#2-문제-정의--솔루션)
3. [기술 아키텍처](#3-기술-아키텍처)
   - 3.7 [n8n Automation Engine](#37-n8n-automation-engine--무한-확장-자동화)
   - 3.8 [AI Model Routing Layer](#38-ai-model-routing-layer--9router--omniroute-통합)
4. [제품 및 서비스](#4-제품-및-서비스)
5. [시장 분석](#5-시장-분석)
6. [경쟁 분석](#6-경쟁-분석)
7. [비즈니스 모델](#7-비즈니스-모델)
8. [재무 전망](#8-재무-전망)
9. [로드맵](#9-로드맵)
   - W9-W10 [n8n Automation Engine 통합](#phase-3-scale-week-5-12)
10. [투자 유치](#10-투자-유치)
11. [팀](#11-팀)

---

## 1. Executive Summary

### 비전

**UAE (Unlimited AI Endpoint)** 는 OpenClaw 기반의 **Proactive AI Agent** + **Loops 영상 플랫폼** + **IPFS 영구 저장** + **P2P 집단 지능**을 결합한 차세대 AI 인프라 서비스입니다.

기존 AI는 당신을 잊고, 당신이 질문해야만 반응합니다. UAE의 AI는 스스로 움직이고, 당신의 모든 순간을 IPFS에 영원히 기록하며, 당신의 후손에게조차 당신의 디지털 존재를 전승합니다.

### 3대 킬링포인트

| # | 킬링포인트 | 설명 | 기술적 차별성 |
|---|-----------|------|-------------|
| 🥇 | **IPFS Eternal Memory** | AI가 당신을 절대 잊지 않음. 서버가 불타도 IPFS에서 기억 복원 | Content-addressed immutable chain, 자정 스냅샷 자동화 |
| 🥇 | **Proactive AI Agent** | 질문 기다리지 않음. 당신의 Obsidian/메일/캘린더를 읽고 먼저 액션 | OpenClaw 기반 멀티에이전트, Hermes 오케스트레이션 |
| 🥇 | **AI Legacy** | 당신의 AI + 모든 기억 + 영상을 후손에게 전승 | IPFS CID 체인 + 복원 프로토콜 |

### UAE만의 유일무이한 기술 조합

```
OpenClaw (AI Agent Platform)
  + IPFS (Permanent Decentralized Storage)
  + Loops (Short Video Platform)
  + Obsidian (Knowledge Base)
  + Hermes (AI Orchestrator)
  + P2P Network (Collective Intelligence)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
= UAE — 지구상에 단 하나뿐인 AI 서비스
```

### 핵심 지표 (12개월 목표)

| 지표 | 3개월 | 6개월 | 12개월 |
|------|-------|-------|--------|
| 유료 유저 | 200명 | 1,000명 | 5,000명 |
| MRR | $4,180 | $20,900 | $104,500 |
| 월간 API 콜 | 200만 | 1,000만 | 5,000만 |
| IPFS 스냅샷 | 6,000개 | 30,000개 | 150,000개 |

---

## 2. 문제 정의 & 솔루션

### Problem 1: "AI는 당신을 잊는다"

**현실:**
- ChatGPT는 세션이 끝나면 당신의 대화를 잊습니다
- Claude는 제한된 컨텍스트 윈도우(200K 토큰)를 넘으면 과거를 잊습니다
- 당신의 AI와 쌓아온 모든 맥락이 휘발됩니다

**기술적 원인:**
- 대부분의 AI 서비스는 stateless API 기반 (요청-응답 패턴)
- 모델 컨텍스트 윈도우의 물리적 한계
- 사용자 데이터 저장에 대한 프라이버시/비용 부담

**✅ UAE 솔루션 — IPFS Eternal Memory Chain**

```
매일 자정 → MEMORY.md + daily notes → IPFS CID 생성 → 체인 연결
                                                         
MEMORY_CHAIN.json                                         
┌─────────────────────────────────────────────┐           
│ agent_id: "uae-user-42"                     │           
│ chain: [                                     │           
│   { date: "2026-07-30", cid: "QmX7..." }    │  ← Genesis
│   { date: "2026-07-31", cid: "QmY2..." }    │           
│   { date: "2026-08-01", cid: "QmZ3..." }    │           
│ ]                                            │           
│ latest_cid: "QmZ3..."                        │           
└─────────────────────────────────────────────┘           
                                                         
특징:                                                     
- CID = Content Identifier (내용 기반 해시)                 
- 동일 내용 = 동일 CID (중복 제거)                          
- IPFS에 Pinning = 영구 보존                                
- genesis_cid 하나로 모든 기억 복원 가능                     
```

### Problem 2: "AI는 수동적이다"

**현실:**
- 모든 AI는 당신이 질문할 때만 반응합니다
- 중요한 알림, 기한, 인사이트를 놓칩니다
- "Push"가 아니라 "Pull" 방식

**✅ UAE 솔루션 — Proactive AI Agent (OpenClaw 기반)**

```python
# UAE Agent 의사코드
class UAEAgent:
    def __init__(self):
        self.memory = IPFSMemoryChain()
        self.tools = [Browser, SSH, FileSystem, Email, Calendar]
        self.obsidian_vault = ObsidianWatcher("/root/obsidian-vault/")
    
    async def heartbeat_cycle(self):
        # 30분마다 실행
        tasks = [
            self.check_email_urgent(),
            self.check_calendar_upcoming(),
            self.check_obsidian_changes(),
            self.check_system_alerts()
        ]
        results = await asyncio.gather(*tasks)
        
        if any(results):  # 중요한 이벤트가 있으면
            self.proactive_push(results)  # 사용자에게 먼저 알림
    
    async def proactive_push(self, alerts):
        """사용자가 묻기 전에 먼저 알림"""
        for alert in alerts:
            await self.send_message(
                channel="telegram",
                message=f"🔔 {alert.title}: {alert.summary}"
            )
```

### Problem 3: "당신의 디지털 존재는 사라진다"

**현실:**
- TikTok 영상은 서버에서 삭제됩니다
- 당신의 SNS는 플랫폼이 망하면 사라집니다
- 당신의 디지털 흔적은 당신의 자녀에게 전해지지 않습니다

**✅ UAE 솔루션 — AI Legacy + Loops IPFS 백업**

```
당신의 모든 디지털 존재
    │
    ├── 📝 Obsidian 노트 → IPFS (영원한 지식)
    ├── 🤖 AI 기억 → IPFS (영원한 에이전트)
    ├── 🎬 Loops 영상 → IPFS (영원한 순간)
    └── 🔗 CID 체인 → 후손에게 전달
              │
              ▼
    100년 후, 당신의 증손자가 묻습니다:
    "증조할아버지, 젊을 때 어떤 사람이었어요?"
    → UAE AI가 Loops 아카이브에서 영상을 꺼내고
      당신의 일기와 생각을 들려줍니다
```

---

## 3. 기술 아키텍처

### 3.1 전체 시스템 구조

```
┌─────────────────────────────────────────────────────────────────────┐
│                        🌐 UAE PLATFORM                               │
├─────────────────────────────────────────────────────────────────────┤
│                                                                     │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐              │
│  │  📓 Obsidian  │  │  🤖 OpenClaw │  │  🧿 Hermes   │              │
│  │  Knowledge    │  │  Agent       │  │  Orchestrator │              │
│  │  Base         │  │  Engine      │  │              │              │
│  └──────┬───────┘  └──────┬───────┘  └──────┬───────┘              │
│         │                 │                 │                        │
│         └─────────────────┼─────────────────┘                        │
│                           │                                          │
│                           ▼                                          │
│  ┌────────────────────────────────────────────────────────────────┐  │
│  │                    🚀 UAE API GATEWAY                           │  │
│  │  ┌─────────┐ ┌──────────┐ ┌─────────┐ ┌──────────────────┐   │  │
│  │  │ Auth    │ │ Rate     │ │ Load    │ │ Service          │   │  │
│  │  │ Service │ │ Limiter  │ │ Balancer│ │ Discovery         │   │  │
│  │  └─────────┘ └──────────┘ └─────────┘ └──────────────────┘   │  │
│  └────────────────────────────────────────────────────────────────┘  │
│                           │                                          │
│         ┌─────────────────┼─────────────────┐                        │
│         ▼                 ▼                 ▼                        │
│  ┌───────────┐    ┌────────────┐    ┌──────────────┐                │
│  │ User Pod 1 │    │ User Pod 2 │    │  User Pod N  │                │
│  │ (Docker)   │    │ (Docker)   │    │  (Docker)    │                │
│  ├───────────┤    ├────────────┤    ├──────────────┤                │
│  │ OpenClaw  │    │ OpenClaw   │    │ OpenClaw     │                │
│  │ Agent     │    │ Agent      │    │ Agent        │                │
│  │ MEMORY.md │    │ MEMORY.md  │    │ MEMORY.md    │                │
│  │ Loops API │    │ Loops API  │    │ Loops API    │                │
│  └─────┬─────┘    └──────┬─────┘    └──────┬───────┘                │
│        │                 │                 │                          │
│        └─────────────────┼─────────────────┘                          │
│                          ▼                                            │
│  ┌────────────────────────────────────────────────────────────────┐  │
│  │                    🌐 IPFS NETWORK                               │  │
│  │  ┌─────────────────────┐  ┌────────────────────────────────┐   │  │
│  │  │ IPFS Local Node     │  │ Pinning Services              │   │  │
│  │  │ (97 Server)         │  │ (Pinata / Infura / Web3.Storage)│   │  │
│  │  └─────────────────────┘  └────────────────────────────────┘   │  │
│  │                                                                │  │
│  │  ┌─────────────────────────────────────────────────────────┐  │  │
│  │  │ IPFS Cluster (P2P) — 모든 유저 디바이스 = IPFS 노드      │  │  │
│  │  │ 97 Server · p2p · User PC · User Phone · User Laptop    │  │  │
│  │  └─────────────────────────────────────────────────────────┘  │  │
│  └────────────────────────────────────────────────────────────────┘  │
│                          │                                            │
│                          ▼                                            │
│  ┌────────────────────────────────────────────────────────────────┐  │
│  │                    📹 LOOPS PLATFORM                             │  │
│  │  ┌─────────┐ ┌──────────┐ ┌──────────┐ ┌────────────────┐   │  │
│  │  │ Laravel │ │ MySQL    │ │ IPFS     │ │ LoopMaster     │   │  │
│  │  │ Web     │ │ loops_db │ │ CID Store│ │ Worker (Python)│   │  │
│  │  └─────────┘ └──────────┘ └──────────┘ └────────────────┘   │  │
│  └────────────────────────────────────────────────────────────────┘  │
│                                                                     │
└─────────────────────────────────────────────────────────────────────┘
```

### 3.2 OpenClaw 멀티테넌트 아키텍처

#### 현재 (Phase 1 — 단일 서버)

```
┌─────────────────────────────────────────────────────┐
│                  97 Server (ontvkorea)               │
│  CPU: 12코어 | RAM: 32GB | Disk: 500GB SSD          │
├─────────────────────────────────────────────────────┤
│                                                      │
│  ┌─────────────────────────────────────────────────┐ │
│  │  OpenClaw Gateway (port 3001)                   │ │
│  │  ┌─────────┐ ┌─────────┐ ┌─────────────────┐   │ │
│  │  │ User 1  │ │ User 2  │ │ User 3 ...      │   │ │
│  │  │ (Docker)│ │ (Docker)│ │ (Docker)        │   │ │
│  │  │ Agent   │ │ Agent   │ │ Agent           │   │ │
│  │  │ MEMORY  │ │ MEMORY  │ │ MEMORY          │   │ │
│  │  │ CID QmA │ │ CID QmB │ │ CID QmC         │   │ │
│  │  └────┬────┘ └────┬────┘ └──────┬──────────┘   │ │
│  │       │           │             │               │ │
│  │       └───────────┼─────────────┘               │ │
│  │                   ▼                              │ │
│  │          ┌────────────────┐                      │ │
│  │          │  UAE Controller│                     │ │
│  │          │  - Usage Track │                     │ │
│  │          │  - Rate Limit  │                     │ │
│  │          │  - IPFS Sync  │                     │ │
│  │          └────────────────┘                     │ │
│  └─────────────────────────────────────────────────┘ │
│                                                      │
│  ┌─────────────────────────────────────────────────┐ │
│  │  IPFS Node (Kubo)                               │ │
│  │  - 로컬 Pinning                                 │ │
│  │  - IPFS Cluster 연동                             │ │
│  │  - P2P 네트워크 참여                              │ │
│  └─────────────────────────────────────────────────┘ │
│                                                      │
│  ┌─────────────────────────────────────────────────┐ │
│  │  Caddy Reverse Proxy (port 443)                 │ │
│  │  fx2.privseai.com → Static files                │ │
│  │  vpn.ontvkorea.com → VPN config                 │ │
│  │  api.privseai.com → UAE API                     │ │
│  └─────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────┘
```

#### 사용자 격리 메커니즘

```yaml
# Docker Compose — 각 사용자별 isolated container
services:
  uae-user-1:
    image: openclaw-agent:latest
    container_name: uae-user-1
    environment:
      - AGENT_ID=uae-user-1
      - MEMORY_PATH=/data/memory
      - ALLOWED_MODELS=gpt-4o,claude-3
      - RATE_LIMIT=100/min
      - IPFS_ENABLED=true
    volumes:
      - user1_memory:/data/memory
      - user1_config:/data/config
    networks:
      - uae_internal
    cpus: '1.0'
    mem_limit: 2g
    restart: unless-stopped
  # ... User 2, 3, N 동일 패턴

volumes:
  user1_memory:
    driver: local
    driver_opts:
      type: none
      device: /opt/uae/data/user-1/
      o: bind

networks:
  uae_internal:
    driver: bridge
```

### 3.3 IPFS Memory Chain — 상세 프로토콜

#### 체인 데이터 구조

```json
{
  "protocol_version": "1.0",
  "agent_id": "uae-user-42",
  "genesis_cid": "QmGenesisCIDHere",
  "chain": [
    {
      "date": "2026-07-30",
      "cid": "QmDay1Snapshot",
      "prev_cid": null,
      "timestamp": "2026-07-30T23:00:00Z",
      "size_bytes": 24576,
      "file_count": 8,
      "checksum_sha256": "a1b2c3d4e5f6...",
      "summary": "초기 설정. 사용자 선호도 학습 시작.",
      "snapshot_type": "full"
    },
    {
      "date": "2026-07-31",
      "cid": "QmDay2Snapshot",
      "prev_cid": "QmDay1Snapshot",
      "timestamp": "2026-07-31T23:00:00Z",
      "size_bytes": 12345,
      "file_count": 5,
      "checksum_sha256": "b2c3d4e5f6a7...",
      "summary": "프로젝트 분석 완료. Loops 영상 5개 백업.",
      "snapshot_type": "incremental"
    }
  ],
  "latest_cid": "QmDay2Snapshot",
  "total_snapshots": 2,
  "last_updated": "2026-07-31T23:00:05Z",
  "pinned_nodes": ["97-server", "pinata-cloud"],
  "encrypted": true,
  "encryption_scheme": "age-encryption/x25519"
}
```

#### 스냅샷 자동화 파이프라인

```python
# snapshot_pipeline.py
import subprocess
import json
from datetime import datetime
from pathlib import Path

class IPFSSnapshotPipeline:
    def __init__(self, agent_id: str, base_path: Path):
        self.agent_id = agent_id
        self.base_path = base_path
        self.chain_path = base_path / "MEMORY_CHAIN.json"
        self.encryption_key = self._load_key()
    
    async def daily_snapshot(self):
        # 1. 수집할 파일 수집
        files_to_archive = [
            self.base_path / "MEMORY.md",
            *self.base_path.glob("memory/*.md"),
            self.base_path / "TOOLS.md",
            self.base_path / "HEARTBEAT.md",
        ]
        
        # 2. 스냅샷 디렉토리 생성
        snapshot_dir = self.base_path / f"snapshots/{datetime.now().strftime('%Y-%m-%d')}"
        snapshot_dir.mkdir(parents=True, exist_ok=True)
        
        for f in files_to_archive:
            if f.exists():
                subprocess.run(["cp", str(f), str(snapshot_dir)])
        
        # 3. IPFS에 추가
        result = subprocess.run(
            ["ipfs", "add", "-r", "-Q", str(snapshot_dir)],
            capture_output=True, text=True
        )
        cid = result.stdout.strip()
        
        # 4. 암호화 (선택사항)
        encrypted_cid = self._encrypt_cid(cid)
        
        # 5. Pin to multiple providers
        await self._pin_to_services(cid, ["local", "pinata"])
        
        # 6. 체인 업데이트
        self._update_chain(cid)
        
        return cid
    
    def _update_chain(self, new_cid: str):
        chain = json.loads(self.chain_path.read_text())
        prev = chain["latest_cid"]
        
        entry = {
            "date": datetime.now().strftime("%Y-%m-%d"),
            "cid": new_cid,
            "prev_cid": prev,
            "timestamp": datetime.now().isoformat(),
            "snapshot_type": "full" if not prev else "incremental"
        }
        chain["chain"].append(entry)
        chain["latest_cid"] = new_cid
        chain["total_snapshots"] = len(chain["chain"])
        
        self.chain_path.write_text(json.dumps(chain, indent=2))
    
    async def restore(self, genesis_cid: str):
        """genesis_cid로 전체 체인 복원"""
        # IPFS에서 genesis 스냅샷 다운로드
        subprocess.run(["ipfs", "get", genesis_cid, "-o", str(self.base_path / "restored")])
        # 체인 순차 복원
        # MEMORY.md + memory/*.md 재구성
        # AI 기억 복원 완료
```

#### 복원 프로토콜 (Disaster Recovery)

```
1. 사용자 로그인 → agent_id 확인
2. genesis_cid 조회 (DB 또는 블록체인)
3. IPFS에서 genesis 스냅샷 다운로드
4. 체인 순차 복원 (latest_cid까지)
5. MEMORY.md + memory/*.md 파일 재구성
6. Loops 영상 CID 맵핑 복원
7. AI가 깨어남: "어서 오세요. 모든 기억과 영상을 복원했습니다."
```

**RTO (Recovery Time Objective):** < 5분 (10MB 기준)
**RPO (Recovery Point Objective):** 최대 24시간 (일간 스냅샷)

### 3.4 Loops + IPFS 영구 영상 저장

#### 현재 Loops 인프라

| 구성 요소 | 정보 |
|----------|------|
| 서버 | 185.55.240.110 (p2p) |
| 웹 프레임워크 | Laravel (PHP) |
| 데이터베이스 | MySQL (loops_server) |
| 비디오 처리 | LoopMasterWorker (Python) |
| 피드 API | loops_feed_api.py (FastAPI) |

#### IPFS 통합 흐름

```
영상 업로드
    │
    ▼
1. 사용자가 Loops에 영상 업로드
    │
    ▼
2. LoopMasterWorker가 영상 처리 (썸네일, 트랜스코딩)
    │
    ▼
3. 처리 완료된 영상 파일 → IPFS 업로드
    ├── 원본:     QmVideoOriginalCID
    ├── 썸네일:   QmThumbnailCID
    └── 트랜스코딩: QmTranscodedCID
    │
    ▼
4. MySQL videos 테이블에 ipfs_cid 저장
    ├── ALTER TABLE videos ADD COLUMN ipfs_cid VARCHAR(128)
    ├── ALTER TABLE videos ADD COLUMN ipfs_thumbnail_cid VARCHAR(128)
    └── ALTER TABLE videos ADD COLUMN ipfs_pinned BOOLEAN DEFAULT FALSE
    │
    ▼
5. Pinata/Infura에 Pinning (3중 백업)
    │
    ▼
6. 재생 시:
    ├── 1순위: 로컬 캐시 (CDN)
    ├── 2순위: IPFS 게이트웨이 (https://ipfs.io/ipfs/Qm...)
    └── 3순위: P2P 스트리밍 (IPFS bitswap)
```

#### P2P 비디오 스트리밍

```python
# P2P 스트리밍 의사코드
class P2PVideoStreamer:
    """IPFS 기반 P2P 비디오 스트리밍"""
    
    def stream_video(self, video_cid: str, range_header: str):
        # 1. 로컬 IPFS 노드에서 CID 확인
        if self.local_node.has(video_cid):
            return self.local_node.serve(video_cid, range_header)
        
        # 2. IPFS 네트워크에서 bitswap으로 조각 수집
        #    (여러 피어에서 동시에 조각 다운로드)
        stream = self.ipfs_client.cat(video_cid, stream=True)
        
        # 3. HLS/DASH로 변환하여 스트리밍
        return self.transcode_to_hls(stream)
```

### 3.5 P2P 집단 지능 네트워크

#### 4계층 아키텍처

```
┌─────────────────────────────────────────────────────────────┐
│                🧠 APPLICATION LAYER (Layer 4)                │
│    개인 UAE Agent / Loops / Obsidian Hub / ChatGPT UI       │
│    각 유저의 AI가 이 레이어에서 동작                         │
├─────────────────────────────────────────────────────────────┤
│                🤖 KNOWLEDGE LAYER (Layer 3)                  │
│    Collective Memory (DHT 기반 분산 지식 저장)                │
│    Knowledge Graph (개념 간 관계 자동 추출)                   │
│    Skill Marketplace (AI 스킬 공유)                          │
│                                                              │
│    프로토콜: Kademlia DHT + CRDT (Conflict-free Replicated   │
│              Data Types) for eventual consistency            │
├─────────────────────────────────────────────────────────────┤
│                ⚡ COMPUTE LAYER (Layer 2)                     │
│    분산 GPU/CPU 연산 (Folding@Home 스타일)                    │
│    작업: Work Queue → 분할 → 분산 실행 → 결과 취합            │
│                                                              │
│    노드 기여도: GPU 시간 · CPU 시간 · 디스크 공간 · 대역폭     │
│    보상: Knowledge Credit / UAE Pro 무료 업그레이드           │
├─────────────────────────────────────────────────────────────┤
│                🔗 NETWORK LAYER (Layer 1)                    │
│    P2P Mesh (EasyTier / libp2p / IPFS)                      │
│    NAT Traversal (STUN/TURN/UPnP)                            │
│    Supernode: 97 Server, Relay: p2p Server                   │
├─────────────────────────────────────────────────────────────┤
│                📱 DEVICE LAYER (Layer 0)                     │
│    Server 97 · p2p Server · User Desktop · User Laptop       │
│    User Phone · User VPS · Any Device                        │
└─────────────────────────────────────────────────────────────┘
```

#### Knowledge DHT — 분산 지식 저장소

```
UAE User A가 "한국 AI 시장 2026 보고서" 분석
    │
    ▼
A의 AI가 요약 생성 → Knowledge DHT에 등록:
  Key:   sha256("한국 AI 시장 2026 보고서")
  Value: {
    cid:        "QmSummaryCID",
    topic:      "한국 AI 시장",
    tags:       ["AI", "시장분석", "2026", "한국"],
    quality:    4.2,        // 커뮤니티 평가 (1-5)
    language:   "ko",
    created:    "2026-07-30",
    author:     "uae-user-42"  // 익명
  }
    │
    ▼
UAE User B가 "한국 AI 시장 성장률" 검색
    ▼
DHT lookup → 관련 CID 발견 → User A의 요약 조회 가능
    ▼
User B: "아, User A가 이미 분석했네. 그 위에 내 인사이트를 더하자"
    ▼
Knowledge Layer에 축적 → 집단 지성 성장
```

#### 기여도 측정 및 보상 시스템

```python
class ContributionSystem:
    def __init__(self):
        self.metrics = {
            "compute": {"gpu_hours": 0, "cpu_hours": 0},
            "storage": {"disk_gb": 0, "pinned_cids": 0},
            "knowledge": {"contributions": 0, "quality_score": 0.0}
        }
    
    def calculate_credits(self, user_id: str) -> float:
        """
        기여도 → 크레딧 환산
        
        기준:
        - GPU 1시간 = 100 credits
        - CPU 1시간 = 10 credits  
        - 1GB 디스크 = 5 credits/month
        - 고품질 지식 기여 = 50-500 credits (평가 기반)
        """
        m = self.metrics
        return (m["compute"]["gpu_hours"] * 100 +
                m["compute"]["cpu_hours"] * 10 +
                m["storage"]["disk_gb"] * 5 +
                m["knowledge"]["contributions"] * m["knowledge"]["quality_score"] * 10)
```

### 3.6 보안 아키텍처

```
┌─────────────────────────────────────────────────────────────┐
│                    SECURITY ARCHITECTURE                     │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│  🔐 E2E Encryption                                         │
│  ├── 사용자 메모리: age-encryption (X25519)                  │
│  ├── Loops 영상: AES-256-GCM (키는 사용자 소유)             │
│  └── Knowledge DHT: 공유 데이터만 평문, 개인 데이터 암호화   │
│                                                              │
│  🔒 Access Control                                          │
│  ├── Docker 컨테이너 완전 격리 (user namespace)              │
│  ├── 각 Agent: 자체 MEMORY.md + 파일 시스템                  │
│  └── API Gateway: JWT + rate limiting + IP whitelist         │
│                                                              │
│  🛡️ Data Isolation                                          │
│  ├── User A가 User B의 데이터 접근 불가 (OS 레벨)            │
│  ├── IPFS: 개인 키로 암호화된 데이터만 업로드                 │
│  └── IPFS 게이트웨이: 인증된 사용자만 접근                   │
│                                                              │
│  📋 Compliance 준비                                          │
│  ├── GDPR: 데이터 삭제 요청 대응 (IPFS unpinning)            │
│  ├── PIPA (한국): 개인정보 암호화 저장                       │
│  └── CCPA: 캘리포니아 소비자 프라이버시 대응                 │
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

### 3.7 n8n Automation Engine — 무한 확장 자동화

UAE는 n8n을 핵심 인프라로 통합하여 AI 에이전트의 자동화 능력을 극대화합니다.
n8n은 오픈소스 자동화 엔진으로, 400개 이상의 서비스와 연동 가능합니다.

```
┌─────────────────────────────────────────────────────────────┐
│                 UAE + n8n AUTOMATION ENGINE                  │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│  🤖 AI Agent Layer                                          │
│  ├── Proactive Agent → n8n 워크플로우 트리거                 │
│  ├── AI 판단 → 어떤 워크플로우 실행할지 결정                 │
│  └── 실행 결과 → Agent가 분석 & IPFS 저장                    │
│                                                              │
│  🔄 n8n Workflow Engine                                     │
│  ├── 400+ 커넥터 (Gmail, Slack, Notion, Stripe 등)           │
│  ├── Webhook 수신 → AI 처리 → 응답                           │
│  ├── Schedule: 매일/매시간 작업 자동화                       │
│  └── Error Handling: 실패 시 재시도 + 알림                   │
│                                                              │
│  🌐 External Services                                       │
│  ├── 📧 Gmail/Outlook → AI 자동 분류/답변                   │
│  ├── 💬 Slack/Discord → AI 에이전트 채팅 참여               │
│  ├── 📓 Notion → AI 문서 자동 동기화                        │
│  ├── 📊 Sheets → AI 분석 결과 자동 기록                     │
│  ├── 💳 Stripe → 구독/환불 자동화                           │
│  └── 🐙 GitHub → PR 리뷰, 이슈 관리 자동화                  │
│                                                              │
│  📦 IPFS Storage Layer                                      │
│  ├── 모든 n8n 실행 결과 → JSON → IPFS 영구 저장             │
│  ├── 체인 구조: 이전 실행 CID 참조                           │
│  └── 복원: 특정 워크플로우 실행 이력 CID로 조회             │
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

#### UAE + n8n 핵심 시너지

| 영역 | n8n 없는 UAE | UAE + n8n |
|------|-------------|-----------|
| **트리거** | 질문/명령어로만 동작 | 이메일, 웹훅, 스케줄, 크론, Slack 명령어 등 400+ 트리거 |
| **외부 연동** | 직접 개발 필요 | 400+ 커넥터 즉시 사용 |
| **워크플로우** | 수동 구현 | 노코드 비주얼 에디터 + AI 자동 생성 |
| **데이터 보관** | AI 메모리만 저장 | 모든 자동화 실행 결과 IPFS 영구 저장 |
| **확장성** | 개발자 필요 | 일반 유저도 자동화 가능 |
| **실패 복구** | 기본 에러 처리 | Retry + Fallback + 알림 자동화 |

#### 킬러 시나리오 예시

**시나리오 1: 완전 자동 고객 응대**
```
고객 이메일 → n8n Gmail Trigger → UAE AI 분석 → 답변 생성
→ IPFS 기록 저장 → Slack 알림 → Loops 요약 영상 자동 생성
→ 모두 IPFS에 영구 보관 (감사 로그 기능)
```

**시나리오 2: AI 마케팅 자동화**
```
매일 08:00 → n8n Schedule → UAE Agent:
  1. 어제 블로그 조회수 분석 (Google Analytics API)
  2. 새 콘텐츠 아이디어 생성 (AI)
  3. Canva/Photoshop 자동 편집 요청
  4. 결과 → Loops 영상 자동 게시
  5. 성과 → IPFS 저장 + 텔레그램 리포트
```

#### 경쟁사 대비 차별성

| 서비스 | 가격 | AI 연동 | 데이터 보관 | 오픈소스 |
|--------|------|---------|-----------|---------|
| **Zapier** | $30/월 (2,000 태스크) | ❌ 제한적 | ❌ 3개월 | ❌ |
| **Make** | $14/월 (2,000 ops) | ❌ Webhook만 | ❌ 30일 | ❌ |
| **n8n (단독)** | 무료 (Self-host) | ❌ 기본 Webhook | 제한적 | ✅ |
| **UAE + n8n 🔥** | **$12~$25/월** | ✅ **AI Agent 내장** | ✅ **IPFS 영구 보관** | ✅ |

---

### 3.8 AI Model Routing Layer — 9Router + OmniRoute 통합

UAE는 **9Router**와 **OmniRoute**를 AI 모델 라우팅 계층으로 통합하여 사용자에게
**비용 $0의 AI 액세스**를 제공합니다.

```
┌─────────────────────────────────────────────────────────────┐
│              UAE AI MODEL ROUTING LAYER                      │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│  사용자 CLI (OpenClaw / Claude Code / Cursor / Cline)       │
│          │                                                   │
│          ▼                                                   │
│  ┌──────────────── 1️⃣ 9Router ────────────────┐             │
│  │  Tier 1: 구독 (Claude Code Pro)            │             │
│  │  Tier 2: 저렴 (GLM $0.6/1M)                │             │
│  │  Tier 3: 무료 (OpenCode Free / Kiro)       │             │
│  └────────────────┬───────────────────────────┘             │
│                   │ fallback                                 │
│                   ▼                                          │
│  ┌──────────────── 2️⃣ OmniRoute ──────────────┐             │
│  │  290+ 프로바이더 (90개 무료)                │             │
│  │  RTK + Caveman 압축 (최대 95% 토큰 절약)    │             │
│  │  최후의 보루 fallback                       │             │
│  └────────────────┬───────────────────────────┘             │
│                   │                                          │
│                   ▼                                          │
│  ┌──────────────── 3️⃣ OpenCode ────────────────┐             │
│  │  레퍼럴 시스템: 친구 초대 → $5 크레딧       │             │
│  │  OpenCode Free: 9Router/OmniRoute에서 무료 AI             │
│  │  크레딧 → UAE + 모델 라우터 공용 포인트     │             │
│  └─────────────────────────────────────────────┘             │
│                                                              │
│  ┌──────────────── 4️⃣ IPFS Memory Chain ───────┐             │
│  │  모든 AI 응답 + 라우팅 이력 IPFS 영구 저장     │            │
│  │  체인 구조로 모든 세션 복원 가능              │             │
│  └─────────────────────────────────────────────┘             │
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

#### 3.8.1 9Router — 스마트 AI 라우터

| 특징 | 설명 |
|------|------|
| **프로바이더** | 40+ 프로바이더 (OpenAI, Claude, Gemini, DeepSeek, GLM, Kiro 등) |
| **3단계 Fallback** | 구독 → 저렴 → 무료, 제로 다운타임 |
| **RTK Token Saver** | 도구 출력 압축 → 입력 토큰 20-40% 절약 |
| **OpenCode Free 내장** | 설정 필요 없음, OpenCode Free를 무료 티어로 즉시 사용 |
| **호환** | OpenClaw, Claude Code, Codex, Cursor, Cline, Copilot |

#### 3.8.2 OmniRoute — 무한 fallback 게이트웨이

| 특징 | 설명 |
|------|------|
| **프로바이더** | 290+ 프로바이더 (90개 무료), 500+ 모델 |
| **압축** | RTK + Caveman Mode = 최대 95% 토큰 절약 |
| **Free Tier 집계** | 43개 프로바이더 풀의 무료 티어 실시간 모니터링 |
| **MCP/A2A** | Model Context Protocol, Agent-to-Agent 지원 |
| **배포** | Docker, Desktop, PWA, 어디서나 실행 가능 |

#### 3.8.3 3자 시너지 효과

| 영역 | UAE alone | UAE + 9Router + OmniRoute + OpenCode |
|------|-----------|--------------------------------------|
| **AI 모델 비용** | API 비용 발생 (GPT-4o $5/1M 토큰) | **$0** (OpenCode Free + Kiro 무료) |
| **프로바이더 수** | 1~2개 | 290+개 (OmniRoute) + 40+개 (9Router) |
| **Fallback** | 수동 전환 | 자동 5단계 fallback (절대 중단 없음) |
| **토큰 효율** | 기본 | RTK 20-40% + Caveman 최대 95% 절약 |
| **레퍼럴** | 별도 시스템 | OpenCode 통합 → 추천 = AI 비용 $0 |
| **사용자 유치** | 유료 마케팅 | 바이럴 (추천 28명 = 평생 무료) |

#### 킬러 콤보 예시

**9Router 공식 추천 콤보 (비용 $0):**
```
Combo: "free-forever"
 1. kr/claude-sonnet-4.5 (Kiro 무료, 50크레딧/월)
 2. oc/<auto> (OpenCode Free, 인증 불필요)
 3. kimi/k2.5 (Kimi 무료)
→ RTK Token Saver + $0 = 20-40% 토큰 절약 + Claude 4.5 무료
```

**UAE 사용자 기본 제공 콤보 (Pro 플랜):**
```
Combo: "uae-pro"
 1. UAE AI Agent (자체 엔진)
 2. 9Router → OmniRoute fallback (290개 프로바이더)
 3. OpenCode Free 마지막 보루
→ 모든 AI 응답 → IPFS Eternal Memory 체인 저장
```

---

## 4. 제품 및 서비스

### 4.1 서비스 티어

| 기능 | 무료 🆓 | Starter 💎 | Pro 🚀 | Enterprise 🏢 |
|------|---------|-----------|--------|--------------|
| **가격** | $0 | $12/월 | $25/월 | $100/월 |
| **AI 모델** | OpenClaw 기본 + 9Router 무료 | GPT-4o mini + 9Router | GPT-4o + Claude 3.5 + 9Router + OmniRoute | 전모델 + 커스텀 + 전용 라우터 |
| **일일 메시지** | 30회 | 무제한 | 무제한 | 무제한 |
| **IPFS 메모리** | 7일 | ✅ 영구 | ✅ 영구 | ✅ 풀백업 |
| **Loops 연동** | ❌ | ❌ | ✅ 저장 | ✅ 무제한 |
| **브라우저 사용** | ❌ | ✅ | ✅ | ✅ |
| **SSH/도구** | ❌ | ❌ | ✅ | ✅ |
| **Obsidian 연동** | ❌ | ✅ 읽기 | ✅ 읽기+쓰기 | ✅ 풀액세스 |
| **P2P 기여** | ❌ | ✅ Storage | ✅ Storage+Compute | ✅ 전참여 |
| **전용 서버** | ❌ | ❌ | ❌ | ✅ |
| **AI Legacy** | ❌ | ❌ | ✅ | ✅ |

### 4.2 평생 라이선스

| 티어 | 가격 | 할인율 | 한정 |
|------|------|--------|------|
| 🎉 **Founding** | **$99** | 67% (정가 $299) | 선착순 100명 |
| 💎 **Starter Lifetime** | **$139** | 계산해보세요 → 12개월치와 동일 |
| 🚀 **Pro Lifetime** | **$349** | 14개월치와 동일 (25개월부터 이익) |
| 🏢 **Enterprise Lifetime** | **$999** | 10개월치와 동일 |

**손익분기점:** Starter = 12개월 / Pro = 14개월

### 4.3 레퍼럴 시스템 (OpenCode 기반)

```
OpenCode: 이전 게임 플랫폼에서 만든 추천 시스템

1. 기존 유저가 친구에게 OpenCode 링크 전송
2. 친구가 UAE 가입 (무료 티어 가능)
3. 추천인에게 $5 OpenCode Credit 적립
4. Credit → UAE 구독료 차감 가능

28명 추천 = Lifetime Pro 무료 🎉
(28 × $5 = $140, 아직 $349 모자라지만)
→ 추가 혜택: 28명 = 4명 월 구독 + 24명 무료 = 네트워크 효과
```

### 4.4 핵심 기능 상세

#### 능동형 AI (Proactive Agent)

```
시나리오: 사용자가 아침에 일어났을 때

기존 AI: "무엇을 도와드릴까요?" (사용자가 먼저 말해야 함)
UAE AI: 
  06:00 → 캘린더 확인: "오늘 10시 미팅이 있습니다"
  06:30 → 이메일 스캔: "어젯밤에 고객사에서 메일이 왔어요"
  06:45 → Obsidian 확인: "어제 쓰신 아이디어, 확장해봤어요"
  07:00 → Loops: "어제 올리신 영상, 조회수가 500 돌파했어요"
```

#### 불멸의 기억 (IPFS Eternal Memory)

```
타임라인:
  Day 1:  사용자 가입 → AI가 학습 시작
  Day 30: 30일치 대화 + 결정 + 선호도가 IPFS에 저장
  Day 365: 1년치 인생 데이터가 IPFS 체인에 영구 보존
  Year 10: AI가 사용자의 모든 것을 기억 (결혼, 출산, 승진, 이사...)
  Year 50: 사용자의 자녀가 AI와 대화:
           "아버지가 30살 때 무슨 생각을 했는지 알려줘"
           AI가 IPFS에서 50년 전 기억을 꺼내 응답

기술적 구현:
  매일 23:00 cron job 실행:
    1. MEMORY.md + memory/*.md 수집
    2. tar + gzip 압축
    3. ipfs add -Q (CID 생성)
    4. MEMORY_CHAIN.json 업데이트
    5. Pinata API로 원격 pinning
    6. healthcheck: "✅ 오늘의 기억이 영원히 저장되었습니다"
```

---

## 5. 시장 분석

### 5.1 글로벌 AI 시장 규모

| 지표 | 2024 | 2025 | 2026 | 2027 | 2028 | 2030 |
|------|------|------|------|------|------|------|
| 글로벌 AI 시장 (B USD) | $196B | $244B | $305B | $407B | $544B | $826B |
| AI 에이전트 시장 (B USD) | $5.1B | $7.8B | $12.5B | $20.3B | $29.4B | $47.1B |
| CAGR (AI 전체) | — | 24.5% | 25.0% | 33.4% | 33.7% | 34.2% |
| CAGR (AI 에이전트) | — | 52.9% | 60.3% | 62.4% | 44.8% | 41.2% |

**출처:** Grand View Research, MarketsAndMarkets, Gartner Hype Cycle 2025-2026

### 5.2 한국 AI 시장

| 항목 | 2025 | 2026 | 2027 | 2028 |
|------|------|------|------|------|
| 한국 AI 시장 (조 원) | 12.8 | 17.2 | 23.1 | 30.8 |
| AI 에이전트 사용률 (기업) | 34% | 52% | 68% | 79% |
| 1인 창업가 수 (만 명) | 185 | 198 | 210 | 225 |
| AI 개인비서 사용률 | 22% | 35% | 48% | 61% |

### 5.3 타겟 세그먼트

| 세그먼트 | 규모 (한국) | 월 지불 의사 | UAE 적합 제품 |
|---------|------------|-------------|-------------|
| 🧑‍💻 **1인 창업가** | 198만 명 | $10-20/월 | Pro ($25) |
| 👨‍💻 **개발자/프리랜서** | 50만 명 | $15-30/월 | Pro ($25) |
| 🏢 **스타트업 (2-10인)** | 3.5만 개 | $30-100/월 | Enterprise ($100) |
| 👤 **일반인 (AI 관심)** | 500만 명 | $0-10/월 | Free → Starter ($12) |
| 🌏 **한국 거주 외국인** | 200만 명 | $10-20/월 | Starter ($12) |

### 5.4 TAM / SAM / SOM

| 구분 | 정의 | 규모 (USD) |
|------|------|-----------|
| **TAM** (Total Addressable Market) | 글로벌 AI 에이전트 시장 2027 | **$20.3B** |
| **SAM** (Serviceable Addressable Market) | 한국 + 일본 AI 개인비서 시장 | **$890M** |
| **SOM** (Serviceable Obtainable Market) | 3년 내 목표 점유율 0.5% | **$4.45M** |
| **UAE 3년 매출 목표** | SOM의 합리적 목표 | **$1.2M** |

---

## 6. 경쟁 분석

### 6.1 경쟁사 비교 매트릭스

| 기능 | ChatGPT | Claude | Gemini | Perplexity | 뤼튼 | **UAE** |
|------|---------|--------|--------|-----------|------|---------|
| **AI 기억** | ❌ 세션 휘발 | ⚠️ 제한적 | ❌ | ❌ | ⚠️ 대화단위 | **✅ IPFS 영구** |
| **Proactive** | ❌ 수동 | ❌ 수동 | ❌ 수동 | ❌ 수동 | ❌ 수동 | **✅ 능동형** |
| **도구 사용** | ⚠️ 제한 | ❌ | ⚠️ 제한 | ⚠️ 검색만 | ⚠️ | **✅ 완전 자유** |
| **영상 저장** | ❌ | ❌ | ❌ | ❌ | ❌ | **✅ IPFS 영구** |
| **세대 전승** | ❌ | ❌ | ❌ | ❌ | ❌ | **✅ 가능** |
| **내 서버** | ❌ | ❌ | ❌ | ❌ | ❌ | **✅ 완전 통제** |
| **탈중앙** | ❌ | ❌ | ❌ | ❌ | ❌ | **✅ P2P** |
| **Obsidian 연동** | ❌ | ❌ | ❌ | ❌ | ❌ | **✅ 읽기+쓰기** |
| **멀티모달** | ✅ | ✅ | ✅ | ⚠️ | ❌ | **✅ (도구로)** |
| **가격** | $20/월 | $20/월 | $20/월 | $20/월 | 무료 | **$12/월~** |

### 6.2 포지셔닝 맵

```
                    능동형 (Proactive)
                        ↑
              ★ UAE ★ ←──── 단 하나뿐인 위치
                        │
                  [공백 시장]
                        │
    수동형 (Reactive) ←─┼─────────→ 기능의 자유도
    ChatGPT ●           │
    Claude ●            │
    Gemini ●            │
    Perplexity ●        │
    뤼튼 ●              │
                        │
                    제한적          완전 자유
                        │
                   ←─── UAE ───→
```

### 6.3 UAE의 방어 가능한 경쟁 우위

| 우위 | 설명 | 모방 난이도 |
|------|------|-----------|
| 🏗 **OpenClaw 독점** | UAE는 OpenClaw 에이전트 플랫폼 기반 — 유일무이 | 극상 (플랫폼 자체) |
| 🔗 **IPFS 통합 깊이** | 단순 저장이 아닌 체인 + 복원 + P2P 프로토콜 | 상 |
| 🤝 **P2P 네트워크 효과** | 유저 많을수록 강력 — 선점 효과 | 극상 (네트워크 효과) |
| 🎬 **Loops 플랫폼** | 이미 운영 중인 영상 플랫폼 + IPFS | 중-상 |
| 📓 **Obsidian 생태계** | 300만+ Obsidian 유저 대상 전환 | 중 |
| 🧠 **전체 통합** | 6개 기술의 조합 — 복제에 12-18개월 필요 | 극상 |

---

## 7. 비즈니스 모델

### 7.1 수익 구조

```
수익원 1: 월간 구독 (MRR) → 주요 수익
  Starter: $12/월 × 유저 수
  Pro: $25/월 × 유저 수
  Enterprise: $100/월 × 유저 수

수익원 2: 평생 라이선스 (선불)
  Starter Lifetime: $139
  Pro Lifetime: $349
  Enterprise Lifetime: $999

수익원 3: P2P 네트워크 (장기)
  Knowledge Credit Marketplace (수수료 5%)
  Compute Credit Marketplace (수수료 5%)

수익원 4: 부가 서비스
  Loops 프리미엄 업로드 (대용량)
  커스텀 AI 모델 파인튜닝
  전용 IPFS 스토리지
```

### 7.2 유닛 이코노믹스

| 항목 | Starter | Pro | Enterprise |
|------|---------|-----|-----------|
| **월 구독료 (ARPU)** | $12 | $25 | $100 |
| **예상 월별 COGS** | $2.50 | $5.00 | $20.00 |
| ├── API 비용 | $1.50 | $3.00 | $12.00 |
| ├── 스토리지 | $0.50 | $1.00 | $4.00 |
| └── 인프라 | $0.50 | $1.00 | $4.00 |
| **Gross Margin** | **79%** | **80%** | **80%** |
| **예상 CAC** | $15 | $25 | $50 |
| **예상 LTV (24개월)** | $228 | $480 | $1,920 |
| **LTV/CAC 비율** | 15.2x | 19.2x | 38.4x |

### 7.3 비용 구조 (월간)

| 항목 | Month 1 | Month 3 | Month 6 | Month 12 |
|------|---------|---------|---------|----------|
| **서버 (97서버)** | $30 | $30 | $100 | $200 |
| **API 비용** | $20 | $400 | $2,000 | $10,000 |
| **IPFS Pinning** | $5 | $25 | $100 | $500 |
| **도메인/SSL** | $2 | $2 | $2 | $2 |
| **마케팅** | $100 | $500 | $2,000 | $5,000 |
| **인력 (1인)** | $0 | $2,000 | $3,000 | $5,000 |
| **총 비용** | **$157** | **$2,957** | **$7,202** | **$20,702** |

---

## 8. 재무 전망

### 8.1 12개월 MRR 전망

| 월 | 유료 유저 | MRR | 비용 | 순이익 | 누적 |
|----|---------|-----|------|--------|------|
| 1 | 10 | $190 | $157 | **+$33** | +$33 |
| 2 | 50 | $950 | $650 | **+$300** | +$333 |
| 3 | 200 | $4,180 | $2,957 | **+$1,223** | +$1,556 |
| 4 | 350 | $7,180 | $3,800 | **+$3,380** | +$4,936 |
| 5 | 600 | $12,000 | $5,200 | **+$6,800** | +$11,736 |
| 6 | 1,000 | $20,900 | $7,202 | **+$13,698** | +$25,434 |
| 7 | 1,500 | $31,500 | $9,000 | **+$22,500** | +$47,934 |
| 8 | 2,200 | $45,400 | $11,500 | **+$33,900** | +$81,834 |
| 9 | 3,000 | $62,500 | $14,000 | **+$48,500** | +$130,334 |
| 10 | 3,800 | $79,800 | $16,500 | **+$63,300** | +$193,634 |
| 11 | 4,500 | $93,900 | $18,500 | **+$75,400** | +$269,034 |
| 12 | 5,000 | $104,500 | $20,702 | **+$83,798** | +$352,832 |

**가정:** Starter:Pro 비율 = 70:30, Enterprise 소수

### 8.2 3년 재무 모델

| 항목 | Year 1 | Year 2 | Year 3 |
|------|--------|--------|--------|
| **유료 유저 (누적)** | 5,000 | 15,000 | 40,000 |
| **연간 매출 (ARR)** | **$781,356** | **$2,340,000** | **$5,850,000** |
| ├── 구독 | $756,000 | $2,160,000 | $5,400,000 |
| ├── 평생라이선스 | $25,356 | $80,000 | $150,000 |
| └── 부가서비스 | $0 | $100,000 | $300,000 |
| **총 비용** | $105,000 | $420,000 | $1,200,000 |
| **EBITDA** | **$676,356** | **$1,920,000** | **$4,650,000** |
| **EBITDA 마진** | **86.5%** | **82.1%** | **79.5%** |

### 8.3 손익분기점 (BEP)

```
손익분기점 분석:

고정비 (월): 서버 $30 + 도메인 $2 = $32
변동비 (유저당): API $0.15 + 스토리지 $0.05 = $0.20
평균 ARPU: $15.60 (Starter 70% + Pro 30% 가중)

BEP (유저 수) = $32 / ($15.60 - $0.20) = 2.1명

→ 단 3명의 Starter 가입자로 BEP 달성 가능!
→ 97서버가 이미 운영 중이므로 추가 인프라 비용 거의 없음
```

---

## 9. 로드맵

### Phase 1: MVP (Week 1-2) → 97서버 PoC

```
D1-D2: 서버 리소스 체크 (CPU/RAM/Disk/트래픽)
       → 97서버: 12코어, 32GB RAM, 500GB SSD ✅
       
D3-D4: IPFS 노드 설치 (Kubo)
       → ipfs init → ipfs daemon → API 확인
       
D5-D6: 멀티테넌트 Docker PoC
       → User 1 컨테이너 격리 테스트
       → OpenClaw Gateway 설정
       
D7-D8: IPFS Memory Chain 스크립트 개발
       → snapshot_pipeline.py 완성
       → cron 등록 (매일 23:00)
       
D9-D10: 기본 가입 페이지 제작
       → Stripe 계정 연결
       → 무료/Starter/Pro 결제 플로우
       
D11-D12: 알파 테스터 5명 모집
        → 피드백 수집 채널 확보
        
D13-D14: 버그 수정 + 안정화
        → 알파 1주차 운영
```

**✅ 이미 완료된 작업:**
- 97서버 운영 중 (Caddy, Express, PM2)
- Obsidian vault 설정 완료 (10개 문서)
- Loops 플랫폼 운영 중 (p2p 서버)
- IPFS 개념 검증 완료

### Phase 2: Core (Week 3-4)

```
W3: Loops-IPFS 연결
    → ALTER TABLE videos ADD COLUMN ipfs_cid
    → LoopMasterWorker에 IPFS 업로드 추가
    → IPFS 게이트웨이 URL 라우팅
    
W3: Stripe 정식 연동
    → 월간 구독 + 평생 라이선스
    → OpenCode 레퍼럴 연동
    
W4: 알파 50명 확장
    → 대시보드 v1 (사용량, 스냅샷 현황)
    → 피드백 기반 개선
```

### Phase 3: Scale (Week 5-12)

```
W5-W6: K8s 마이그레이션 준비
      → Docker 이미지 빌드
      → K8s 매니페스트 작성
      → Auto-scaling 설정

W7-W8: P2P Network Phase 1
      → Storage P2P (모든 UAE 유저 = IPFS 노드)
      → 개인 데이터 암호화, 메타데이터만 공유
      → 베타 200명

W9-W10: n8n Automation Engine 통합
       → n8n Docker 설치 (컨테이너 격리)
       → UAE Agent → n8n 워크플로우 트리거 연동
       → 400+ 커넥터 게이트웨이 설정
       → n8n 실행 결과 → IPFS 체인 저장 파이프라인
       → 베타 테스터 대상 n8n 워크플로우 템플릿 배포

W11-W12: 정식 오픈
        → 마케팅 캠페인 시작
        → PR / 언론 홍보
        → n8n 워크플로우 마켓플레이스 오픈
        → 지속적 기능 개선
```

### Phase 4: Growth (Month 4-12)

```
M4-M6: Knowledge P2P
      → Knowledge DHT 구축
      → 집단 지식 검색/공유 시스템
      → 유료 1,000명 목표
      
M7-M9: Compute P2P
      → 분산 GPU/CPU 연산 풀
      → 기여도 보상 시스템
      → 유료 3,000명 목표

M10-M12: Global Expansion
        → 일본/동남아 타겟 마케팅
        → 글로벌 IPFS 노드 확장
        → 유료 5,000명 목표
```

---

## 10. 투자 유치

### 10.1 투자 요청 금액

| 항목 | Seed | Series A | Series B |
|------|------|----------|----------|
| **요청 금액** | **$50,000** | **$500,000** | **$3,000,000** |
| 지분 | 10% | 15% | 20% |
| Pre-money Valuation | $450,000 | $2,833,333 | $12,000,000 |
| **시기** | 2026 Q3 (현재) | 2027 Q1 | 2028 Q1 |
| **마일스톤** | MVP + 200명 유료 | 1,000명 유료 (ARR $250K) | 10,000명 유료 (ARR $2.5M) |

### 10.2 Seed $50K 사용 계획

| 항목 | 금액 | 비율 | 세부 |
|------|------|------|------|
| **서버 인프라** | $10,000 | 20% | K8s 노드 추가, GPU 서버 |
| **개발 도구/API** | $15,000 | 30% | OpenAI API, Claude API, Stripe |
| **마케팅** | $10,000 | 20% | FB/Google 광고, 인플루언서 |
| **법인 설립/법무** | $5,000 | 10% | 한국 법인 (주식회사), 특허 출원 |
| **디자인/브랜딩** | $5,000 | 10% | 로고, 랜딩페이지, 앱 디자인 |
| **예비비** | $5,000 | 10% | 예상치 못한 비용 |
| **총계** | **$50,000** | **100%** | |

### 10.3 펀딩 마일스톤

```
Seed ($50K)
  ├── MVP 완성 (멀티테넌트 + IPFS + Loops)
  ├── 200명 유료 (MRR $4,180)
  ├── K8s 전환 준비 완료
  └── → Series A 준비 완료

Series A ($500K)
  ├── 1,000명 유료 (RRR $20,900)
  ├── P2P Network Phase 1 완료
  ├── 한국 시장 안정화
  └── → 일본/동남아 진출 준비

Series B ($3M)
  ├── 10,000명 유료 (ARR $2.5M)
  ├── 글로벌 P2P 네트워크
  ├── Knowledge DHT + Compute Pool
  └── → 매각 또는 IPO 검토
```

### 10.4 출구 전략

| 시나리오 | 예상 시점 | 예상 가치 | ROI (Seed 기준) |
|---------|---------|---------|----------------|
| **전략적 인수** (AI/클라우드 기업) | 3-5년 | $20-50M | 40-100x |
| **IPO** (한국 코스닥) | 5-7년 | $100-200M | 200-400x |
| **대형 기술기업 합병** | 3-4년 | $30-80M | 60-160x |

**잠재적 인수 후보:** OpenAI, Google, Naver, Kakao, Cloudflare, Notion

---

## 11. 팀

### 11.1 현재 인력

| 역할 | 인원 | 기술 스택 | 상태 |
|------|------|----------|------|
| 🧑‍💻 **설립자 / 풀스택 개발** | 1 | Node.js, Python, Docker, K8s, Caddy, OpenClaw | ✅ Full-time |
| 🤖 **AI 엔지니어링** | OpenClaw | Agent 설계, 도구 개발 | ✅ 플랫폼 활용 |
| 🎬 **Loops 개발** | 기존 운영 | Laravel, MySQL, Python | ✅ 운영 중 |
| 💻 **인프라** | Self-hosted | 97서버 + p2p 서버 | ✅ 운영 중 |

### 11.2 필요 인력

| 역할 | 시기 | 급여 (월) | 업무 |
|------|------|----------|------|
| 🎨 **UI/UX 디자이너** | Month 2 | $3,000 | 랜딩페이지, 대시보드, 브랜딩 |
| 👨‍💻 **백엔드 개발자** | Month 3 | $5,000 | K8s, API, Stripe, 스케일링 |
| 📢 **마케터** | Month 3 | $3,000 | 디지털 마케팅, SNS, PR |
| 👩‍💼 **고객 지원** | Month 6 | $2,000 | 온보딩, 트러블슈팅 |

### 11.3 조언진 / 파트너

| 분야 | 기대 역할 | 상태 |
|------|---------|------|
| ⚖️ **법무** | 법인 설립, 이용약관, 개인정보 처리방침 | 확보 필요 |
| 💰 **회계/세무** | 한국 세무 신고, 해외 결제 대응 | 확보 필요 |
| 🏢 **멘토** | 스타트업 조언, 투자 네트워킹 | 확보 필요 |
| 🌏 **글로벌** | 해외 진출 전략 | 단계적 확보 |

---

## 부록: 현재 인프라 상태

### 서버 현황

| 서버 | IP | 사양 | 역할 |
|------|-----|------|------|
| **97서버 (ontvkorea)** | 192.255.201.97 | 12코어, 32GB RAM, 500GB SSD | UAE 메인, Caddy, Express, IPFS 노드 |
| **p2p 서버** | 185.55.240.110 | — | Loops 플랫폼, 영상 처리 |

### 현재 운영 중인 서비스

| 서비스 | URL | 용도 | 상태 |
|--------|-----|------|------|
| 환율 계산기 | fx2.privseai.com | 암시장 환율 정보 | ✅ |
| 평생 무료 VPN | vpn.ontvkorea.com | Easytier 기반 P2P VPN | ✅ |
| 실시간 한국 TV | live.ontvkorea.com | 한국 TV 생중계 | ✅ |
| 고스톱 게임 | gostop.privseai.com | P2P 온라인 고스톱 | ✅ |
| 주소모아 | site.missav.site | 링크 모음 | ✅ |
| Loops (숏비디오) | loops 서비스 | 숏폼 영상 플랫폼 | ✅ |
| P2P 거래 | fx.kbizhub.com | P2P 환전 | ✅ |

### UAE 구축 진행 상황

- [x] **IPFS Memory Chain 개념 설계 완료**
- [x] **멀티테넌트 아키텍처 설계 완료**
- [x] **P2P 네트워크 4계층 구조 설계 완료**
- [x] **Knowledge DHT 프로토콜 설계 완료**
- [x] **Loops-IPFS 통합 설계 완료**
- [x] **사업계획서 / IR 문서 완성**
- [ ] IPFS 노드 설치 (97서버)
- [ ] 멀티테넌트 Docker PoC
- [ ] IPFS Memory Chain 스크립트 구현
- [ ] Loops-IPFS 실제 연결
- [ ] Stripe 결제 연동
- [ ] 기본 가입 페이지
- [ ] 알파 테스터 모집

---

> **"당신의 모든 것이 영원히 기록됩니다."**
> 
> **UAE — Your AI. Every moment. Forever.**
> 
> 2026-07-30 · IR v1.0
> Contact: UAE@privseai.com

---

*본 사업계획서는 투자 유치 목적으로 작성되었습니다.*
*기술적 세부사항은 요청 시 추가 제공 가능합니다.*

---
created: 2026-07-30
tags: [technical, architecture, IPFS, UAE]
---

# UAE — IPFS 영구 저장 기술 아키텍처

---

## 🔄 IPFS 메모리 체인 시스템

### 매일 자정 실행

```
1. Agent Memory Collector
   ├── MEMORY.md (장기 기억)
   ├── memory/YYYY-MM-DD.md (일간 기록)
   ├── HEARTBEAT.md (상태)
   └── TOOLS.md (설정)

2. IPFS Uploader
   ├── CID 생성 (내용 기반 해싱)
   ├── Pin to IPFS (Pinata / Infura / 자체노드)
   └── 로컬 IPFS에도 저장

3. Memory Chain Update
   ├── MEMORY_CHAIN.json 에 CID 기록
   ├── 날짜별 CID 맵핑
   └── 이전 CID → 다음 CID 연결

4. User Notification
   └── "오늘의 기억이 IPFS에 저장되었습니다"
       CID: QmX...
```

### 체인 구조

```json
{
  "agent_id": "uae-user-42",
  "chain": [
    {
      "date": "2026-07-30",
      "cid": "QmX7...",
      "prev_cid": null,
      "summary": "초기 설정 완료. 사용자 선호도 학습 시작."
    },
    {
      "date": "2026-07-31",
      "cid": "QmY2...",
      "prev_cid": "QmX7...",
      "summary": "프로젝트 A 분석 완료. Loops 영상 5개 백업."
    }
  ],
  "genesis_cid": "QmG1...",
  "latest_cid": "QmY2...",
  "total_snapshots": 2
}
```

---

## 📹 Loops + IPFS 영구 영상 저장

### 현재 Loops 서비스

- **서버:** 185.55.240.110 (p2p)
- **플랫폼:** Laravel 기반 숏비디오 (TikTok 스타일)
- **DB:** MySQL (loops_server)
- **Worker:** LoopMasterWorker (Python)
- **API:** loops_feed_api.py

### IPFS 연결 구현

```
Loops 영상 업로드
    │
    ▼
1. 영상 파일 → IPFS 업로드 (CID 생성)
2. DB에 CID 저장 (videos 테이블에 ipfs_cid 컬럼 추가)
3. Pinata/Infura에 Pinning (영구 보존)
4. IPFS 게이트웨이 URL 제공 (ipfs.io / gateWay)

재생:
├── IPFS 게이트웨이 직접 재생
├── 또는 로컬 캐시 → IPFS fallback
└── CID만 있으면 영원히 재생 가능
```

---

## 🔄 복원 프로세스

### 새 서버에서 AI 부활

```
1. UAE 로그인
2. genesis_cid 입력 (또는 유저 ID로 조회)
3. IPFS에서 체인 전체 다운로드
4. MEMORY.md + memory/*.md 재구성
5. Loops 영상 CID 맵핑 복원
6. AI가 깨어남

→ "어서 오세요. 모든 기억과 영상을 복원했습니다."
```

---

## 🏗 단계별 아키텍처

### Phase 1: MVP (1-2주)

```
[97서버]
├── OpenClaw Gateway (멀티테넌트)
├── IPFS Node (로컬)
├── IPFS Pinning Service (Pinata)
└── Loops 연동 API
```

### Phase 2: K8s (1-3개월)

```
[K8s Cluster]
├── User Pods (완전 격리)
├── IPFS Cluster (멀티노드)
├── Redis + PostgreSQL
└── Auto-scaling
```

### Phase 3: 글로벌 (3-6개월)

```
[멀티 리전 IPFS 네트워크]
├── 97서버 (한국)
├── Node 2 (일본)
├── Node 3 (US West)
└── IPFS Global Pinning
```

---

## 🛠 구현 우선순위

- [ ] IPFS 노드 설치 (97서버)
- [ ] 자동 메모리 업로드 스크립트
- [ ] 메모리 체인 JSON 구조 설계
- [ ] Loops DB에 ipfs_cid 컬럼 추가
- [ ] 영상 업로드 시 IPFS 자동 저장
- [ ] 복원 프로세스 구현
- [ ] Pinata/Infura 계정 설정
- [ ] IPFS 게이트웨이 URL 라우팅

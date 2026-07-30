---
created: 2026-07-30
tags: [execution-plan, todo, MVP, launch, UAE]
---

# 🚀 UAE 실행 계획 — 구체적 액션 플랜

> "오늘부터 시작해서 12주 안에 런칭한다."

---

## 📋 전체 로드맵 (12주)

```
주차 1-2: 🏗 MVP     — 기초 시스템 구축
주차 3-4: 🔐 Alpha   — 폐쇄 테스트 (5명)
주차 5-8: 🚀 Beta    — 공개 베타 (50명)
주차 9-12: 🎯 Launch  — 정식 오픈 (200명 목표)
```

---

## Week 1-2: 🏗 MVP (기초 시스템)

### Day 1-3: 97서버 준비

```
☐ 서버 리소스 체크
    - CPU: ?코어 / RAM: ?GB / DISK: ?GB 남음
    - 현재 부하 확인 (pm2, docker)
    - 확장 가능 용량 산정

☐ IPFS 노드 설치
    - wget https://dist.ipfs.tech/kubo/v0.27.0/kubo_v0.27.0_linux-amd64.tar.gz
    - ipfs init
    - ipfs daemon (systemd 등록)
    - Pinata 계정 생성 (https://pinata.cloud) — 무료 1GB

☐ Docker 기반 유저 격리 PoC
    - Dockerfile: OpenClaw + 커스텀 config
    - docker-compose.yml: 유저별 컨테이너
    - 포트 매핑: 유저1=3001, 유저2=3002, ...

☐ Caddy 리버스 프록시 설정
    - api.uae.ai → UAE API 서버
    - 각 유저: user1.uae.ai → 내부 포트
    - TLS 자동 발급
```

### Day 4-5: 코어 기능

```
☐ IPFS 메모리 백업 스크립트 (Python/bash)
    - /usr/local/bin/uae-ipfs-backup.sh
    - 매일 00:00 실행 (cron)
    - MEMORY.md + memory/*.md → tar → ipfs add → CID 저장
    - 체인 JSON 업데이트

☐ UAE API 서버 (Express/FastAPI)
    - POST /api/register — 가입
    - POST /api/login — 로그인 (JWT)
    - GET /api/user/{id}/memories — IPFS CID 조회
    - GET /api/status — 서버 상태

☐ 유저 온보딩 플로우
    1. Telegram에서 /start
    2. 가입 링크 전송
    3. Free 티어 즉시 활성화
    4. "원한다면 친구 초대 링크도 드립니다"
```

### Day 6-7: 테스트

```
☐ 본인 테스트
    - 97서버에서 OpenClaw 유저 2개 격리 실행
    - IPFS 백업 → 복원 테스트
    - 메모리 체인 정상 작동 확인

☐ 지인 1명 온보딩
    - 실제 가입 플로우 테스트
    - 피드백 수집: "뭐가 불편한가요?"

☐ GitHub Private Repo 생성
    - https://github.com/ontvkorea/uae
    - config, scripts, docs 백업
```

---

## Week 3-4: 🔐 Alpha (5명)

### Day 8-10: 리퍼럴 시스템

```
☐ OpenCode 리퍼럴 조건 확인
    - OpenCode 공식 문서: 리퍼럴 $5 조건 확인
    - UAE 추천 링크 생성 로직
    - 리워드 자동 감지 API 확인

☐ UAE 리퍼럴 트래킹 DB
    - 테이블: referrals (user_id, friend_id, reward, status)
    - 테이블: credits (user_id, amount, source, expires_at)
    - 크레딧 자동 적용 로직

☐ 리퍼럴 링크 생성기
    - https://uae.ai/ref/{user_code}
    - 친구 가입 시 추천인에게 $5 크레딧
    - 다음 구독에 자동 차감
```

### Day 11-13: 결제 시스템

```
☐ Stripe 계정 생성
    - https://stripe.com — 한국 계정 가능
    - API 키 발급 (Secret + Publishable)

☐ Stripe 웹훅 구현
    - POST /api/webhooks/stripe
    - payment_intent.succeeded → 유저 업그레이드
    - subscription.updated → 요금제 변경

☐ 가격 상품 등록 (Stripe Products)
    ├── Free: $0
    ├── Starter Monthly: $9
    ├── Pro Monthly: $19
    ├── Family Monthly: $29
    ├── Lifetime Starter: $139 (one-time)
    ├── Lifetime Pro: $349 (one-time)
    ├── Lifetime Founding: $99 (첫 100명 only)
    └── Lifetime Enterprise: $999 (one-time)

☐ 환불 정책 문서화
    - 월 구독: 7일 환불 보장
    - Lifetime: 30일 환불 보장 (이후 불가)
    - 환불 요청 → 수동 처리 (초기)
```

### Day 14: 알파 오픈

```
☐ 알파 테스터 5명 모집 (Telegram 채널)
☐ Discord/Q&A 채널 개설
☐ 피드백 수집 템플릿 (Google Form)
☐ 1:1 온보딩 콜 (각 테스터와 15분)
```

---

## Week 5-8: 🚀 Beta (50명)

### Week 5-6: 기능 완성

```
☐ Loops-IPFS 연결
    - loops_server.videos 테이블에 ipfs_cid 컬럼 추가
    - 영상 업로드 시 IPFS 자동 저장
    - IPFS 게이트웨이 URL 라우팅

☐ 관리자 대시보드 (/admin)
    - 유저 목록 + 상태
    - 수익 현황 (MRR)
    - 서버 부하 (CPU/RAM/Disk)
    - 리퍼럴 통계

☐ 자동화 스크립트
    - 신규 유저 컨테이너 자동 생성
    - 일일 IPFS 백업 알림
    - 결제/리퍼럴 알림 (Telegram Bot)
```

### Week 7-8: K8s 전환 준비

```
☐ K8s 클러스터 구축
    - 97서버에 k3s 설치 (경량 K8s)
    - kubectl + Helm
    - Ingress Controller (Traefik or nginx-ingress)

☐ OpenClaw Helm Chart 작성
    - values.yaml: 유저별 설정
    - 자동 스케일링: CPU 사용률 70% 기준

☐ 성능 테스트
    - 동시 유저 100명 부하 테스트
    - IPFS 업로드/다운로드 속도 측정
    - 응답 시간: 99% < 2초 목표
```

### 마일스톤: Beta 오픈

```
☐ 랜딩 페이지 제작
    - https://uae.ai
    - 메인 카피 + 요금제 + 리퍼럴 설명
    - 가입 버튼 → Stripe 결제

☐ Telegram 채널 생성
    - @UAEOfficial — 공지 채널
    - @UAECommunity — 사용자 그룹

☐ Beta 가입 오픈
    - 선착순 50명
    - Founding Lifetime $99 판매 시작 (첫 100명)
    - 50명 채워지면 → 대기자 리스트
```

---

## Week 9-12: 🎯 Launch (200명 목표)

### Week 9: 마케팅 준비

```
☐ 마케팅 자료 제작
    - 제품 소개 페이지 (한글/영문)
    - 비교 infographic (ChatGPT vs UAE)
    - 15초 숏폼 영상 3개
    - 사용자 후기 (알파/베타 테스터)

☐ PR 아웃리치
    - okky.kr — "AI 사이드 프로젝트로 창업했습니다"
    - 클리앙 — "월 9달러 AI 비서 만들어봤습니다"
    - Reddit r/selfhosted — "I built a P2P AI network"
    - Product Hunt — 런칭 준비

☐ 채널별 마케팅 카피 세팅
    - Telegram: 일주일에 2-3번 포스팅
    - Twitter/X: @UAE_AI 계정 생성
    - Blog: uae.ai/blog — 기술 블로그
```

### Week 10-11: 바이럴 엔진 가동

```
☐ 리퍼럴 경쟁 이벤트
    - "1주일 동안 가장 많은 친구 초대한 사람 = Lifetime Pro 무료"
    - 리더보드 공개 (실시간 업데이트)
    - 매일 알림: "당신이 초대한 N명이 가입했습니다!"

☐ 커뮤니티 빌딩
    - 매주 금요일: UAE 위클리 업데이트
    - 사용자 피처: "이번 주의 UAE 유저"
    - 기능 요청 게시판 (Feedback → 반영 → 공개)

☐ 바이럴 루프 최적화
    - A/B 테스트: 리퍼럴 카피 (카톡/문자/텔레그램용 각각)
    - 전환율 분석: 어디서 유입이 가장 많은가?
    - 가장 효과적인 채널에 집중 투자
```

### Week 12: 정식 런칭 🚀

```
☐ Product Hunt 런칭
    - Title: "UAE — Your AI agent that never dies. P2P powered."
    - 태그: AI, Open Source, Productivity, Self-hosted
    - 메이커 코멘트 준비
    - 커뮤니티에 투표 요청

☐ Hacker News 런칭
    - "Show HN: UAE — P2P AI Network with IPFS Eternal Memory"
    - 댓글 모니터링 + 즉시 응답
    - GitHub repo 공개 여부 결정

☐ 미디어/블로거 아웃리치
    - 한국: IT동아, 블로터, 테크잇
    - 글로벌: TechCrunch, The Verge (가능하면)

☐ 200명 돌파 기념
    - "200명 감사합니다 → Lifetime 10% 할인 이벤트"
    - "200명의 AI가 하나의 네트워크를 이룹니다" (P2P 강조)
```

---

## 📊 실행 체크리스트 (일별)

### Week 1

```
월: 서버 체크 + IPFS 설치
화: Docker 유저 격리 PoC
수: Caddy 리버스 프록시
목: IPFS 백업 스크립트
금: UAE API 서버
토: 본인 테스트 + 지인 1명
일: GitHub + 문서 정리
```

### Week 2

```
월: OpenCode 리퍼럴 확인
화: 리퍼럴 DB 설계
수: Stripe 연동
목: Stripe 웹훅 + 상품 등록
금: 가격 정책 결정
토: 알파 테스터 모집
일: 알파 준비 완료 🎉
```

### Week 3 (Alpha)

```
월: 알파 오픈 (5명)
화: 피드백 수집
수: 버그 수정
목: 기능 개선
금: 1차 리뷰
토: 2차 개선
일: 알파 피드백 정리
```

### Week 4 (Alpha 마무리)

```
월: Loops-IPFS 연결 시작
화: 관리자 대시보드
수: 자동화 스크립트
목: K8s 준비
금: 성능 테스트
토: 랜딩 페이지
일: Beta 준비 완료 🎉
```

### Week 5-6 (Beta)

```
매일:
├── 버그 픽스
├── 피드백 반영
├── Telegram 채널 활동
└── 리퍼럴 테스트
```

### Week 7-8 (Beta 확장)

```
매일:
├── K8s 전환 (점진적)
├── 성능 모니터링
├── 마케팅 자료 준비
└── PR 아웃리치 준비
```

### Week 9-11 (프리런칭)

```
매일:
├── 마케팅 콘텐츠 발행
├── 커뮤니티 활동
├── PR/언론 연락
└── Product Hunt 준비
```

### Week 12 (런칭 주간)

```
월: Product Hunt 제출
화: HN 제출 + 커뮤니티 대응
수: 미디어 아웃리치
목: 실시간 모니터링 + 버그 픽스
금: 200명 달성 기념
토: 첫주 리뷰 + 다음 스텝 정리
일: 🚀🚀🚀
```

---

## 👨‍💻 역할 분담 (2인 기준)

### 사용자님 (CEO/Product)
```
✅ 제품 방향성 결정
✅ 마케팅/PR
✅ Telegram 채널 운영
✅ 커뮤니티 매니징
✅ 비즈니스 결정 (가격, 파트너십)
✅ 디자인 (UI/UX)
```

### OpenClaw (CTO/Dev)
```
✅ 서버 세팅 (97/p2p)
✅ IPFS 설치 + 스크립트
✅ UAE API 서버
✅ Stripe 연동
✅ 리퍼럴 시스템
✅ 유저 격리 (Docker/K8s)
✅ Loops-IPFS 연결
✅ 모니터링/자동화
```

---

## ⚠️ 블로커 체크리스트

| 블로커 | 심각도 | 해결 방안 |
|--------|--------|----------|
| OpenCode 리퍼럴 ToS 확인 | 🔴 | 공식 문서 확인, 대안: 자체 리퍼럴 |
| 97서버 디스크 부족 | 🟡 | 불필요한 파일 정리, 외장 스토리지 |
| IPFS 포트 개방 필요 | 🟢 | 방화벽 설정 (4001, 5001) |
| Stripe 한국 계정 심사 | 🟡 | 미리 신청 (최대 1주 소요) |
| OpenClaw 멀티테넌트 한계 | 🟡 | Docker 격리로 우회, 추후 K8s |
| 도메인: uae.ai 구매 | 🟢 | 구글 도메인/Cloudflare Registrar |

---

## 🎯 Week 1 액션 — 지금 당장 할 일

### 오늘 (Day 1)

```
    [ ] 서버 스펙 체크 → 용량 산정
    [ ] IPFS 설치
    [ ] GitHub 리포지토리 생성
    [ ] Stripe 계정 신청
    [ ] uae.ai 도메인 확인
```

---

## 📁 필요한 파일/리소스

| 파일 | 용도 | 위치 |
|------|------|------|
| server.js | UAE API 서버 | /opt/uae/api/ |
| ipfs-backup.sh | IPFS 백업 스크립트 | /usr/local/bin/ |
| docker-compose.yml | 유저 컨테이너 | /opt/uae/docker/ |
| Caddyfile | 리버스 프록시 | /etc/caddy/sites/uae.ai.conf |
| stripe-webhook.js | 결제 처리 | /opt/uae/webhooks/ |
| referral.js | 리퍼럴 시스템 | /opt/uae/referral/ |
| admin.html | 관리자 대시보드 | /opt/uae/admin/ |
| landing.html | 랜딩 페이지 | /var/www/uae.ai/ |

---

## 💬 실행 원칙

```
1. "완벽보다 출시" — MVP는 최소 기능으로 2주 안에
2. "일단 Free 오픈" — 돈보다 유저가 먼저
3. "리퍼럴이 영업" — 유저가 직접 데려오게 하라
4. "P2P가 서버" — 유저 많을수록 강해지는 구조
5. "IPFS가 영혼" — 이걸로 경쟁사와 완전 차별화
```

---

> **"오늘 시작해서 2주 안에 띄운다. 완벽하지 않아도 된다. 일단 띄우고 고친다."**

---

*Execution Plan v1.0 — 2026-07-30*

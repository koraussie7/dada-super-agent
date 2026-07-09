# AdSense Growth Hub — Optimization Tips (Google Help Article 10568458)

**Source:** https://support.google.com/adsense/answer/10568458

## 요약 (4가지 핵심 최적화)

### 1. 모든 페이지에 광고 태그 지정
- 광고를 게재하려는 **모든 페이지**에 AdSense 광고 코드를 삽입
- 방문자 수 충분한지, 프로그램 정책 준수하는지 사전 확인
- Blogger 템플릿: 설정 → HTML 편집 → `<head>` 태그 직전에 자동광고 코드 삽입

### 2. 자동 광고 활성화
- 자동 광고 = AI가 최적의 위치와 형식을 자동 선택
- **앵커 광고** (Anchor ads): 모바일 화면 하단/상단 고정
- **전면 광고** (Interstitial ads): 페이지 전환 시 전체화면
- **In-page 자동 배치**: 콘텐츠 사이사이 최적 위치 자동 선택
- 활성화: AdSense 대시보드 → 광고 → 자동 광고 → 사이트 URL 추가

### 3. 과도한 차단 방지
- 광고 카테고리/광고주를 너무 많이 차단하면 수익 제한됨
- AdSense는 방문자 관심사 기반 광고를 표시하도록 설계됨
- 차단은 정책 위반, 민감 카테고리 등 **최소한**으로 제한
- 차단 전략: 경쟁사 광고만 차단, 성인/도박 등 정책 위반만 차단

### 4. 최신 통계 확인
- 월간 맞춤 이메일 수신 설정 → 성과 개선 추천 제공
- AdSense 대시보드 → 맞춤 최적화 추천 수시 확인

## Blogger 적용 가이드

### 자동 광고 코드 심기 (Blogger)
1. Blogger 대시보드 → 테마 → HTML 수정
2. `</head>` 태그 직전에 아래 코드 삽입:
```html
<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-XXXXX"
     crossorigin="anonymous"></script>
```
3. `ca-pub-XXXXX` = AdSense 승인 시 발급된 Publisher ID

### 게재 신청 전 체크리스트 (AdSense 승인용)
- [ ] **10+ 게시물** (20+ 권장)
- [ ] **About 페이지** (블로그 소개)
- [ ] **Contact 페이지** (이메일/문의 양식)
- [ ] **Privacy Policy 페이지** (쿠키/AdSense 수집 고지)
- [ ] **2-3주** 이상 꾸준한 포스팅 기록
- [ ] **1500자 이상** 원본 콘텐츠
- [ ] 성인 콘텐츠 = **아니요** (Blogger 설정)
- [ ] 언어 = **한국어** (Blogger 설정)

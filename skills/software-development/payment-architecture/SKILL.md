---
name: payment-architecture
description: 다중 PG 결제 아키텍처 설계 — PortOne (국내) + Hyperswitch (글로벌) 분기 전략. Astro + React Islands 결제 UI. Caddy 배포.
domain: software-development
tags:
  - payment
  - portone
  - hyperswitch
  - astro
  - caddy
  - architecture
  - global-payments
  - card-issuing
  - ccbill
  - wallester
tier: 3
trigger: 사용자가 결제 시스템 아키텍처, PG사 연동, PortOne+Hyperswitch 통합, Visa Direct, Wallester, 카드 발행, 글로벌 결제 커버리지, 국가별 결제 지원, Astro 결제 UI, 한국-호주 송금/환전, Airwallex, Embedded Finance, P2P 송금 앱 분석, 또는 라이선스 없이 송금 서비스 운영 방안을 요청하면 이 스킬을 로드한다.
---

# 다중 PG 결제 아키텍처 설계

### WooCommerce Plugin (hyperswitch-checkout v1.6.1)

Hyperswitch has an official WordPress plugin for WooCommerce integration. Install via WP-CLI:

```bash
docker exec kstore-wp wp --allow-root plugin install hyperswitch-checkout --activate
```

**Plugin verification (confirm it's working):**
```bash
docker exec kstore-wp wp --allow-root plugin list --status=active | grep hyperswitch
# → hyperswitch-checkout   active   ...   1.6.1
```

**Plugin internals (from hyperswitch-checkout.php source):**
| Line | Component | Detail |
|------|-----------|--------|
| 62 | `init_form_fields()` | Defines settings form fields |
| 78 | `$hyperswitch_url = 'https://sandbox.hyperswitch.io'` | Sandbox endpoint |
| 82 | `$hyperswitch_url = 'https://api.hyperswitch.io'` | Production endpoint |
| 100-105 | Publishable key → merchant_id mapping | `publishable_key` is used as merchant ID in API calls |
| 285-315 | `form_fields` array | Defines api_key and publishable_key form inputs |
| 469-480 | Payment creation | `POST /payments` with API key auth |
| 575-580 | Customer ID hash generation | HMAC-SHA512 with publishable key |
| 641-643 | Payment retrieval | `GET /payments/{payment_id}` |
| 663-665 | Customer creation | `POST /customers` |
| 690-711 | Checkout session | Uses publishable_key as merchant_id |
| 750-773 | Capture & Refund | `POST /payments/{id}/capture`, `POST /refunds` |

**Configuration requires Hyperswitch account:**
1. Sign up at https://app.hyperswitch.io
2. Get API Key + Publishable Key from Developers → API Keys
3. Configure in WP Admin: WooCommerce → Settings → Checkout → Hyperswitch

**Compatibility:** Works alongside existing Stripe plugin. Hyperswitch handles frontend checkout; Stripe remains as a fallback processor underneath Hyperswitch or for direct API access.

**Settings stored in:** WordPress option `woocommerce_hyperswitch_checkout_settings`

**Self-hosted deployment (225 server):**
```bash
git clone https://github.com/juspay/hyperswitch
cd hyperswitch && docker compose up -d
# Requires PostgreSQL + Redis, ~4GB RAM
# Then point WooCommerce plugin to self-hosted URL
```

## 🎯 핵심 전략: 국내/해외 분기 (Split Architecture)

```
한국 고객 → PortOne + 토스페이먼츠
            (카드, 계좌이체, 카카오페이, 네이버페이, 가상계좌, 휴대폰)

해외 고객 → Hyperswitch Prism + Stripe/Adyen
            (Visa, Mastercard, Amex, PayPal, Apple Pay, Google Pay)
```

### 왜 이 구조인가?

| PG | 강점 | 약점 |
|----|------|------|
| **PortOne (포트원)** | 한국 모든 PG사 통합, 정기결제, 에스크로 | 해외 PG 연동 약함 |
| **토스페이먼츠** | API 깔끔, 정기결제 강함, 간편결제 | 해외 없음 |
| **KG 이니시스** | 국내 점유율 1위, 모든 결제 수단 | API 레거시, 문서 별로 |
| **NHN KCP** | 안정적, 대형 쇼핑몰 | 개발자 경험 별로 |
| **Hyperswitch** | 글로벌 100+ PG, 오픈소스, 자체호스팅 가능 | 국내 PG 미지원 |
| **Prism** | 클라이언트사이드 SDK, PCI-Scope 감소 | 상대적 신규 |

### 권장 PG 조합 (2026년 기준)

| 용도 | PG사 | 비고 |
|------|------|------|
| 국내 온라인 결제 | **토스페이먼츠** | PortOne으로 연동 |
| 국내 정기결제 | **토스페이먼츠** 빌링 | PortOne API |
| 국내 간편결제 | 카카오페이, 네이버페이 | 토스페이먼츠 채널 |
| 해외 결제 | **Stripe** | Hyperswitch로 연동 |
| 해외 정기결제 | Stripe Subscription | Hyperswitch |
| 글로벌 확장시 | +Adyen, +PayPal | Hyperswitch로 추가 |

---

## 🏗️ 기술 스택

```
프론트엔드 : Astro + React Islands
              ├── PortOneCheckout (국내)  ← React Island
              └── HyperswitchCheckout (글로벌) ← React Island

백엔드      : Node.js / Python API 서버 (PG사 분기 + 웹훅)
배포        : Caddy (reverse proxy + static file server)
도메인      : privseai.com/payment
```

### 왜 Astro인가?

- **React Islands**로 PortOne SDK, Hyperswitch SDK 각각 독립적 로드
- `client:load` → 결제 페이지는 즉시 hydration
- 메인 페이지는 정적(SSG/SSR)으로 빠른 로딩
- SEO 필요한 페이지와 동적 결제 페이지 공존

### Astro 결제 컴포넌트 구조

```
src/
├── pages/
│   ├── payment/index.astro          # 💳 결제 체크아웃 (Island)
│   └── pricing.astro                # 💎 가격 플랜 (SSG)
│
├── components/payment/
│   ├── PaymentRouter.tsx            # 🧭 PG 분기 (국가/통화 자동 감지)
│   ├── PortOneCheckout.tsx          # 🇰🇷 국내 결제 Island
│   ├── HyperswitchCheckout.tsx      # 🌍 해외 결제 Island
│   └── PaymentResult.tsx            # ✅ 결제 결과
│
└── lib/paymentConfig.ts             # 설정 파일
```

### PG 분기 로직 (PaymentRouter.tsx 핵심)

```typescript
function detectProvider(country: string): PaymentProvider {
  if (country === 'KR') return 'portone';
  return 'hyperswitch';
}

// 국가 선택 UI
<button onclick={() => handleCountryChange('KR')}>🇰🇷 한국</button>
<button onclick={() => handleCountryChange('US')}>🇺🇸 미국</button>

// 조건부 렌더링
{provider === 'portone' && <PortOneCheckout ... />}
{provider === 'hyperswitch' && <HyperswitchCheckout ... />}
```

---

### 🚀 빌드 & 재배포 명령어

```bash
cd /root/dada-platform

# 1. 빌드
npm run build

# 2. 배포 (web root에 복사)
cp -r dist/* /var/www/privseai/astro-payment/

# 3. Caddy 리로드
caddy reload --config /etc/caddy/Caddyfile
```

> **참고:** Astro 빌드는 `dist/`에 출력. `cp -r`로 전체 디렉토리를 web root에 덮어쓰면 `_astro/` 해시파일명도 자동 갱신된다.

## 🎨 PG 랜딩 페이지 디자인 패턴 (SaaSify 스타일)

### 목표: SaaS/핀테크 수준의 프로페셔널한 랜딩 페이지

PG사 랜딩 페이지는 **신뢰감**과 **전문성**을 전달해야 한다. 일반 SaaS 템플릿과 달리 결제 인프라 페이지는 다음 요소가 필수:
- 통계/수치로 신뢰감 구축 (기업 고객 수, 가용률, 월 처리액)
- PG사 연동 목록 (국내 + 해외 칩 형태로)
- 기능 비교표 (요금제별 차별화)
- 실제 데이터를 보여주는 대시보드 미리보기

### 디자인 시스템 (SaaSify Inspired)

```css
/* 라이트 테마 — 핵심 변수 */
--bg: #f5f3ff;              /* 연한 라벤더 배경 */
--bg-card: #ffffff;          /* 흰색 카드 */
--text-primary: #1e1b2e;     /* 진한 다크 퍼플 */
--text-secondary: #6b6580;   /* 중간 회색 */
--primary: #7c3aed;          /* 보라 메인 */
--gradient-1: linear-gradient(135deg, #7c3aed, #a78bfa);
--gradient-2: linear-gradient(135deg, #8b5cf6, #6366f1);
--border: #e8e5f0;
--shadow-lg: 0 10px 40px rgba(124, 58, 237, 0.1);
```

### 랜딩 페이지 섹션 구조 (권장 순서)

```
1. HERO          → 배지 + 큰 타이틀 + 대시보드 미리보기 + 통계
2. SECTION MENU  → 스티키 네비게이션 (기능 / Hyperswitch / 연동 / 가격 / 개발자)
3. FEATURES      → 12개 기능 카드 (3열 그리드)
4. HYPERWITCH    → Hyperswitch 전용 섹션 (6개 카드)
5. INTEGRATIONS  → 국내 PG 칩 + 해외 PG 칩
6. PRICING       → 월간/연간 토글 + 3단계 카드 + 비교표
7. DEVELOPERS    → SDK/API 카드 6개
8. CTA           → 시작하기 버튼
9. FOOTER        → 4컬럼 + 소셜 링크
```

### 주요 디자인 패턴

#### 1. 큰 대시보드 미리보기 (Hero 내부)
실제 대시보드처럼 보이는 카드를 Hero 아래에 배치:
- KPI 4개 (오늘 결제, 승인율, Revenue Recovery, 응답시간)
- 주간 차트 (7일 막대 + 증감률 배지)
- 실시간 거래 목록 (결제 수단 아이콘 + 금액)
- `● LIVE` 배지 + 애니메이션
- `box-shadow: 0 20px 60px ...` 깊은 그림자

```astro
<div class="hero-preview-card">
  <div class="preview-header">          <!-- 신호등 점 + 타이틀 + LIVE -->
  <div class="preview-kpi-row">         <!-- 4개 KPI 숫자 -->
  <div class="preview-main-chart">      <!-- 7일 바 차트 -->
  <div class="preview-tx-list">         <!-- 거래 내역 4행 -->
</div>
```

#### 2. 스티키 섹션 메뉴 버튼
Hero 직후, 스크롤 시 상단에 고정되는 섹션 네비게이션:
- `position: sticky; top: 57px`
- `backdrop-filter: blur(16px)` 반투명 배경
- 각 버튼에 이모지 아이콘 + 텍스트
- 스크롤 시 active 상태 자동 변경 (IntersectionObserver 기반)
- CTA 버튼은 보라 그라데이션으로 강조

#### 3. 기능 비교표 (Pricing 하단)
요금제별 기능을 한눈에 비교하는 그리드 테이블:
- 좌측 열: 기능명 (bold)
- 우측 3열: 각 요금제 (✓/✗)
- featured 열은 보라 배경 강조
- 마지막 행: 가격 요약
- hover 시 행 하이라이트

#### 4. 그라데이션 카드 호버 효과
카드에 마우스 올리면 보라색 오버레이가 아래에서 위로 채워짐:
```css
.card-gradient::before {
  content: '';
  position: absolute; inset: 0;
  background: linear-gradient(135deg, var(--purple-400), var(--purple-600));
  height: 0; opacity: 0.12;
  transition: height 0.3s;
}
.card-gradient:hover::before {
  height: 100%;
}
```

#### 5. 스크롤 등장 애니메이션 (IntersectionObserver)
IntersectionObserver + CSS transition으로 fade-in-up 구현:
```html
<div data-aos="fade-up" data-aos-delay="100"> ... </div>
```
```js
const observer = new IntersectionObserver((entries) => {
  entries.forEach(entry => {
    if (entry.isIntersecting) {
      const delay = parseInt(entry.target.dataset.aosDelay) || 0;
      setTimeout(() => entry.target.classList.add('aos-animate'), delay);
      observer.unobserve(entry.target);
    }
  });
}, { threshold: 0.1 });
```
```css
[data-aos] { opacity: 0; transform: translateY(30px); transition: ... }
[data-aos].aos-animate { opacity: 1; transform: translateY(0); }
```

#### 6. 월간/연간 가격 토글
```html
<div class="pricing-toggle">
  <button class="active" data-period="monthly">월간</button>
  <button data-period="yearly">연간 <span class="saved">20% 할인</span></button>
</div>
```
```js
// data-monthly / data-yearly 속성으로 가격 전환
prices.forEach(price => {
  price.innerHTML = price.dataset[period] + suffix;
});
```

#### 7. 타이포그래피 계층
| 요소 | 크기 | 두께 | 용도 |
|------|------|------|------|
| Hero h1 | 64px | 900 | 메인 타이틀 |
| section-title | 44px | 800 | 섹션 제목 |
| feature-card h3 | 20px | 700 | 카드 제목 |
| body / p | 14-18px | 400 | 본문 |
| section-label | 13px | 600 | 섹션 라벨 배지 |
| stats number | 40px | 800 | 통계 숫자 |

#### 8. 다크모드 토글 (UI only)
CTAs 옆에 🌙/☀️ 토글 버튼 배치. 현재는 시각적 피드백만 (테마 전환은 미구현).

### Astro 프로젝트 구조 (랜딩 페이지)

```
/root/dada-platform/
├── src/
│   ├── layouts/
│   │   └── PGLayout.astro          # 메인 레이아웃 (네비, 푸터, CSS 변수)
│   └── pages/
│       └── payment/index.astro     # 랜딩 페이지 (모든 섹션)
├── dist/                           # astro build 출력
└── astro.config.mjs
```

**PGLayout.astro** — 공통 요소:
- 고정 네비게이션 바 (스크롤 시 그림자)
- `🌙` 테마 토글 버튼
- CTA 버튼 (`시작하기`)
- 모바일 햄버거 메뉴 (전체화면 오버레이)
- 4컬럼 푸터 (제품/리소스/회사/소셜)
- CSS 변수 (색상, 그림자, 간격)

**payment/index.astro** — 모든 섹션:
- 모든 섹션에 `data-aos` 속성으로 애니메이션
- 카드에 `card-gradient` 클래스로 호버 효과
- `<style>` 블록에 페이지별 CSS (스코프 자동 적용)
- `<script>` 블록에 JS (IntersectionObserver, pricing toggle, menu scroll)

### ⚠️ 디자인 피드백 반복 패턴

사용자가 번호로 요청한 디자인 수정을 빠르게 반영하는 방법:
```
사용자 입력: "1큰대쉬보드 2그라데이션 4 넓게 5 굿"
해석:
  1=큰 대시보드 (Hero preview 확장)
  2=그라데이션 (카드/섹션 배경)
  4=넓게 (section padding 100→120px, gap 증가)
  5=애니메이션 (scroll fade-in-up)
```

변경 후 반드시:
1. `npx astro build` (빌드)
2. `cp -r dist/* /var/www/privseai/astro-payment/` (배포)
3. 사용자에게 Ctrl+Shift+R 안내 (캐시 방지)

---

## 🚀 Caddy 배포 (handle vs handle_path 주의)

### Caddyfile 구조 (privseai.com 예시)

```
privseai.com {
    root * /var/www/privseai/build/web     # Flutter 앱 (기본)

    # Astro payment 페이지 (Flutter보다 먼저 매칭되어야 함)
    redir /payment /payment/ 308
    handle /payment/* {
        root * /var/www/privseai/astro-payment
        file_server
    }
    handle /pricing/* {
        root * /var/www/privseai/astro-payment
        file_server
    }

    # Flutter SPA fallback
    handle {
        file_server
    }
}
```

### ⚠️ handle_path vs handle 차이 (매우 중요)

| 지시어 | 동작 | 이 문제가 발생한 상황 |
|--------|------|----------------------|
| `handle_path /payment* { ... }` | URL에서 `/payment` **prefix를 제거**한 후 handler 실행 | `privseai.com/payment` → `/`로 바뀌며 **루트 index.html** 서빙 |
| `handle /payment/* { ... }` | URL **유지**, 전체 경로로 파일 찾음 | `privseai.com/payment/` → `astro-payment/payment/index.html` 정상 서빙 ✅ |

**올바른 패턴:** `handle` (prefix 유지) + `redir` (trailing slash)
```caddy
redir /payment /payment/ 308              # /payment → /payment/ redirect
handle /payment/* {
    root * /var/www/privseai/astro-payment
    file_server                            # /payment/index.html 찾음
}
```

**Astro asset routing (`_astro/` 디렉토리):**
Astro 빌드는 CSS/JS를 `/_astro/` 경로에 생성한다. 이 파일들은 `handle /payment/*`과 별도로 라우팅해야 한다:
```caddy
# Astro assets — CSS/JS 번들 파일
handle /_astro/* {
    root * /var/www/privseai/astro-payment
    file_server
}
```
`handle_path`가 아닌 `handle`을 사용해야 경로가 보존된다 (`/_astro/file.css` → `astro-payment/_astro/file.css`).

**전체 Astro + Flutter 공존 Caddyfile 패턴:**
```caddy
privseai.com {
    root * /var/www/privseai/build/web     # Flutter 앱 (기본)

    # 1. Astro 정적 페이지 (Flutter보다 먼저 매칭)
    redir /payment /payment/ 308
    handle /payment/* {
        root * /var/www/privseai/astro-payment
        file_server
    }
    redir /pricing /pricing/ 308
    handle /pricing/* {
        root * /var/www/privseai/astro-payment
        file_server
    }

    # 2. Astro 에셋 (CSS/JS 번들)
    handle /_astro/* {
        root * /var/www/privseai/astro-payment
        file_server
    }

    # 3. Flutter SPA fallback (마지막에 위치)
    handle {
        @not_file { not file }
        rewrite @not_file /index.html
        file_server
    }
}
```

---

## 🔐 환경변수 설정 (API 키)

| 변수 | 설명 | 발급처 |
|------|------|--------|
| `PUBLIC_PORTONE_STORE_ID` | PortOne 상점 ID | portone.io 대시보드 |
| `PUBLIC_PORTONE_CHANNEL_KEY` | PG사 채널 키 | PortOne → 채널 설정 |
| `PUBLIC_HYPERSWITCH_PUBLISHABLE_KEY` | Hyperswitch publishable key | Hyperswitch 대시보드 |
| `PUBLIC_HYPERSWITCH_API_URL` | Hyperswitch API URL | 기본: `https://api.hyperswitch.io` |

---

## 📖 참조 파일

- `references/global-payment-infrastructure.md` — 글로벌 결제 PG/카드발행/오케스트레이션/Visa Direct/국가별 커버리지 비교 및 통합 시나리오
- `references/korea-australia-remittance.md` — 한국↔호주 송금/환전 아키텍처 (Airwallex + Paynuri), 라이선스 없이 Embedded Finance로 제공하는 모델, P2P vs 실제 송금 구분

### Visa Direct Pull (카드 결제 수취) 시나리오 요약

Visa Direct Pull로 유저 카드 결제를 받으려면:
1. **Visa Direct Originator** 라이선스 필요 (Visa 직접 OR Wallester 경유)
2. **AFT (Account Funding Transaction)** API 사용 (BID: AA, PP, CO, LO)
3. Visa 카드만 가능 (한국~40%, 동남아~50% 커버리지)
4. 나머지 카드는 Hyperswitch → CCBill/Stripe 라우팅

상세 내용은 `references/global-payment-infrastructure.md`의 "Visa Direct" 및 "Visa Direct Pull 국가별 지원 현황" 섹션 참조.

## 📦 관련 GitHub 저장소

| 저장소 | ⭐ | 설명 |
|--------|---|------|
| [juspay/hyperswitch](https://github.com/juspay/hyperswitch) | 42K | 오픈소스 결제 오케스트레이터 (Rust) |
| [juspay/hyperswitch-prism](https://github.com/juspay/hyperswitch-prism) | 1.3K | 클라이언트사이드 SDK 라이브러리 |
| [juspay/hyperswitch-web](https://github.com/juspay/hyperswitch-web) | 115 | Web SDK (ReScript/React, 결제 UI) |
| [juspay/hyperswitch-control-center](https://github.com/juspay/hyperswitch-control-center) | 81 | 관리자 대시보드 UI |
| [portone-io/portone_flutter](https://github.com/portone-io) | 73 | Flutter 결제 모듈 |
| [portone-io/iamport-react-native](https://github.com/portone-io) | 175 | React Native 결제 모듈 |
| [portone-io/server-sdk](https://github.com/portone-io) | 15 | PortOne Server SDK (Python) |
| [portone-io/developers.portone.io](https://github.com/portone-io) | 18 | 개발자센터 (MDX) |
| [flutter-stripe/flutter_stripe](https://github.com/flutter-stripe/flutter_stripe) | 1.1K | 공식 Flutter Stripe SDK — 법적으로 가장 안전한 결제 UI |
| [marcieltorres/open-ledger](https://github.com/marcieltorres/open-ledger) | 신규 | **FastAPI 복식부기 원장** — 다다 스택과 동일, 내부 DB 지갑으로 추천 |
| [Manishram-ai/Cross-Platform-P2P-Money-Transfer-App](https://github.com/Manishram-ai/Cross-Platform-P2P-Money-Transfer-App) | 0 | Flutter P2P 송금 앱 — 프론트만 분리 사용 가능 (백엔드는 버림) |
| [amoako-franque/p2p-transfer-app](https://github.com/amoako-franque/p2p-transfer-app) | 0 | Node.js P2P 송금 — DB 원장 구조만 참고, 실제 운영 ❌ |

---

## 🛠️ Hyperswitch에 커스텀 커넥터 추가하기

PortOne을 Hyperswitch 커넥터로 만들려면 공식 `add_connector.md` 가이드 참조:

```
hyperswitch/
├── add_connector.md                   # 커넥터 추가 가이드
├── crates/hyperswitch_connectors/src/connectors/
│   ├── stripe/                        # 예시: Stripe 커넥터
│   ├── adyen/                         # 예시: Adyen 커넥터
│   └── portone/                       # 🔜 새로 만들어야 함
└── connector-template/                # 커넥터 템플릿
```

필요한 작업:
- PortOne REST API 문서 분석
- Rust 타입 정의 (request/response transformers)
- 결제(Payment), 취소(Refund), 상태조회 구현
- 에러 핸들링, 웹훅 처리
- Control Center 연동

> 예상 작업량: Rust 숙련자 기준 2~4주

---

---

## 🇰🇷🇦🇺 한국↔호주 송금/환전 아키텍처 (Airwallex Embedded Finance)

### 핵심 구조: 라이선스 없이 송금 서비스 제공

```
다다앱 (UI/UX)
  └── Airwallex API (실제 송금/환전 실행)
        ├── 한국 Paynuri (한국 전자금융업 라이선스)
        └── 호주 AFSL (호주 금융 라이선스)
```

**DADA가 라이선스 없이도 가능한 이유:**
- DADA는 UI/UX + API 호출만 담당
- 실제 자금 이동, KYC/AML, 환전, 정산은 Airwallex가 수행 (규제 주체)
- DADA는 사용자 자금을 보유/보관하지 않음
- DADA는 Airwallex의 "유통 채널" 역할 (Platform Partner)

**라이선스가 필요한 경우 (DADA가 직접 할 때):**
- ❌ 사용자 자금을 DADA 계좌에 보관
- ❌ DADA 명의로 환전/송금 실행
- ❌ "DADA가 송금합니다"라고 광고
- → 이 경우 한국 소액해외송금업 등록 (자본금 2억원) 또는 호주 AFSL 필요

### Airwallex Embedded Finance 모델

Airwallex는 Platform Partner 프로그램으로 white-label 임베디드 파이낸스 제공:
- 파트너 앱이 Airwallex API를 호출 → Airwallex가 규제 책임 수행
- 60개국 라이선스 보유 (한국 Paynuri + 호주 AFSL 포함)
- 송금, 환전, 카드 발행, 결제 수취 모두 가능
- 수수료 모델: Airwallex 수수료 + DADA 마진 구조

**실제 사례 (동일 모델):**
- 인터파크 해외송금 (Airwallex 제휴, 자체 라이선스 없음)
- G마켓 글로벌 정산 (Airwallex 제휴)

### 한국↔호주 환전 경쟁력

| 서비스 | KRW→AUD 수수료 | AUD→KRW 수수료 |
|--------|---------------|---------------|
| Airwallex (B2B) | **0.5~1%** | **0.5~1%** |
| 시중은행 | 1.5~2% | 1.5~2% |
| Wise | 0.4~0.6% | 0.4~0.6% |

Airwallex가 Paynuri 인수 완료 (2026.1) → KRW↔AUD 직접 FX 가능. 양국 라이선스 모두 자체 보유하므로 중개 수수료 없음.

### P2P 내부 매칭 (추가 수익)

```
A (한국): AUD 1,000 필요
B (호주): KRW 900,000 필요

→ 다다앱 내부 매칭: 수수료 0~0.1%
→ 외부 FX 시장 거치지 않음
→ P2P 환율을 플랫폼이 설정 (스프레드 수익)
```

---

## 💳 Wallester + Visa Direct (송금) + 호주사 (결제수취) 분할 아키텍처

### 분할 구조

```
유저 결제 (수취) → Airwallex (호주, 한국 Paynuri)
                    ├─ 한국 카드/카카오페이
                    ├─ 호주 AUD/NPP
                    └─ 글로벌 카드 (Visa/MC)

유저 송금 (지급) → Wallester + Visa Direct
                    ├─ Wallester VCC 발행 (다다 브랜드)
                    ├─ Visa Direct Push (Visa 카드로 즉시)
                    └─ Wallester SEPA/SWIFT (은행 송금)
```

### 수수료 최적화 효과

| 단계 | 단일 PG 사용 | 분할 아키텍처 |
|------|------------|-------------|
| 결제 수취 (IN) | Stripe 2.9%+$0.30 | Airwallex 1.75~2% |
| 환전 (FX) | 1~2% | 0.5~1% |
| 송금 (OUT) | SWIFT $20+ | Visa Direct 0.5~1% |
| **총합** | **~4.2%** | **~2.5%** |

### Wallester 주요 수수료 (반드시 기억)

| 항목 | 비용 |
|------|------|
| **Foreign Exchange (환전)** | **Visa Exchange Rate + 2%** |
| ATM 출금 (유럽) | 2% (최소 €2) |
| ATM 출금 (유럽 외) | €2 + 2% |
| EUR 계좌 충전 (은행송금) | **무료** |
| 타통화 계좌 충전 | **€15/회** |
| 카드 충전 (EUR) | 1.20% |
| SEPA 송금 (EUR) | **무료** |

> ⚠️ Wallester 자체 환전은 2%로 비쌈. 한국-호주 FX는 Airwallex(0.5~1%) 사용이 유리.

### Visa Direct Pull/Push 요약

| 구분 | Pull (카드에서 받음) | Push (카드로 보냄) |
|------|-------------------|-------------------|
| API | AFT (Account Funding Transaction) | OCT (Original Credit Transaction) |
| 용도 | 지갑 충전, 대금 결제 | 페이아웃, 정산 |
| BID 코드 | AA, PP, CO, LO | PP, FD, CC |
| 수수료 | 0.5~1% | 0.5~1% |
| 실시간 | ✅ VisaNet 실시간 | ✅ VisaNet 실시간 |
| Visa만? | ✅ Visa 카드만 | ✅ Visa 카드만 |
| 라이선스 | **Visa Direct Originator** | **Visa Direct Originator** |

> Wallester (Visa Principal Member)를 통해 Visa Direct에 간접 접근 가능. 직접 Originator 신청시 3~6개월 소요.

---

## 🔗 P2P Transfer App (오픈소스) 분석

### amoako-franque/p2p-transfer-app 평가

| 항목 | 평가 |
|------|------|
| 라이선스 | MIT (사용 자유) |
| 실제 결제 연동 | ❌ **전혀 없음** (DB 원장만) |
| 규제 준수 | ❌ **전혀 없음** |
| 최종 업데이트 | 6개월 전 (방치) |
| 인기 | Star 0, Fork 0 |

**이 앱의 실제 동작:**
```typescript
// 전부 DB UPDATE만 있음
walletService.debitWallet(senderId, amount);   // DB 차감
walletService.creditWallet(receiverId, amount); // DB 증가
```

**참고할 만한 부분:**
- Prisma 스키마 설계 (users, wallets, transactions)
- KYC 티어 시스템 구조
- QR 코드 생성/스캔 로직
- 거래 PIN 검증

**절대 사용 금지:**
- 실제 금융 서비스에 그대로 운영 ❌ (라이선스 위반)
- 다다앱에 필요한 Airwallex/Wallester 연동 없음
- 대신 내부 DB 원장 구조만 참고하여 FastAPI로 재구현

### Manishram-ai/Cross-Platform-P2P-Money-Transfer-App 분석

| 항목 | 평가 |
|------|------|
| 프론트엔드 | ✅ **Flutter** (깔끔한 feature 기반 구조: auth/home/transactions/profile) |
| 백엔드 | Node.js + MongoDB (사용 안 함) |
| API 연결 | `global_constants.dart`에 `uri` 한 줄 변경으로 FastAPI 연결 가능 |
| 활동 | 1 커밋, 3개월 전, ⭐ 0 |
| 라이선스 | LICENSE.md 있음 |
| 사용법 | `lib/features/*` Flutter UI만 분리 사용. `Pay-Mobile-Server-main/` 버림. API base URL + 엔드포인트 경로만 수정 |

### Laravel+Vue Admin Panel (AbdulVakeel) — ❌ 사용 불가

- 스택: Laravel(PHP)+Inertia.js+Vue → 다다 Flutter+FastAPI와 완전히 다름
- Inertia.js가 Laravel에 강하게 종속 → 프론트/백 분리 불가
- MLM 기능 포함 → 한국 유사수신 규제 리스크
- 대안: 다다가 Flutter Web으로 admin 직접 구축하거나, CoreUI Vue + FastAPI REST 조합

### 오픈소스 법적 안전성 분류

송금/결제 관련 오픈소스는 반드시 법적 안전성을 확인:

| 사용 가능 (라이선스 ❌) | 사용 금지 (라이선스 ✅ 필요) |
|------------------------|--------------------------|
| flutter_stripe (Stripe가 규제) | P2P 송금 앱 (직접 송금 실행) |
| open-ledger (DB 원장만) | 자체 결제 게이트웨이 |
| stripe-bookkeeper (데이터 가공) | 은행/지갑 시스템 |
| Hyperswitch (PG 중계) | 카드 발행 시스템 |

**핵심 원칙:** "DADA는 UI + API 호출, 실제 금융은 Airwallex/Wallester에 위임" → 이 구조면 거의 모든 오픈소스를 안전하게 사용 가능.

---

## 🧩 다다앱 결제 시스템 구현 로드맵

### Phase 1: MVP (1~2개월)
- 내부 DB 지갑 (유저 간 무료 송금)
- Airwallex 연동 (한국 카드/카카오페이 결제 수취)
- Flutter 결제 UI

### Phase 2: 확장 (2~3개월)
- 한국↔호주 송금/환전
- Wallester 카드 발행
- Visa Direct Push (즉시 출금)
- Hyperswitch PG 라우팅

### Phase 3: 고도화 (3~4개월)
- USDT 입출금 (Polygon)
- CCBill 고위험 결제
- 스마트 라우팅 자동화
- 정산/리포트 시스템

### 피해야 할 실수
1. **처음부터 모든 PG 연결 ❌** → 토스페이먼츠 or Airwallex 하나로 시작
2. **자체 카드 발행 먼저 ❌** → MVP에서는 불필요, Phase 2부터
3. **SDK.finance 과도한 도입 ❌** → 가볍게 유지, 필요할 때만
4. **라이선스 없이 직접 송금 ❌** → 반드시 Airwallex Embedded Finance 구조 사용

---

## ⚠️ 주의사항 및 팁

1. **Caddy handle vs handle_path:** Astro 정적 페이지를 serve할 때는 반드시 `handle`(prefix 유지) 사용. `handle_path`는 prefix 제거하므로 경로가 깨짐
2. **PortOne SDK 로드:** `<script>` 태그는 `<head>`에, `async` 속성 필수. React Island에서 `window.PortOne` 체크 필요
3. **Hyperswitch SDK 로드:** CDN에서 동적 로드. `onload` 콜백으로 초기화 완료 확인
4. **Pricing 페이지까지 함께 Astro로 제공:** `/pricing`도 같은 Astro 빌드에서 생성, 동일한 Caddy 패턴으로 serve
5. **Astro 빌드 후 재배포:** `npm run build` → dist를 web root에 복사 → Caddy reload
6. **위치 기반 PG 분기:** 국가 선택 UI로 명시적 분기가 가장 안정적. IP 기반 자동 감지는 보조 수단으로

## Absorbed Skills

The following payment-related skills have been consolidated into this umbrella. Their content is preserved as references in `references/`:

| Former Skill | Topic |
|---|---|
| payment-system-analysis | Website payment/business model analysis |
| korean-payment-integration | Korean payment infrastructure (PortOne/iamport) integration |

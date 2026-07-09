---
name: korean-payment-integration
description: 한국 결제 인프라 (PortOne/아임포트)와 글로벌 결제 오케스트레이터(Hyperswitch 등)를 통합하는 패턴과 설계 전략.
domain: devops
tags:
  - payment
  - portone
  - hyperswitch
  - korean-payments
  - PG
tier: 2
trigger: 사용자가 PortOne(포트원/아임포트)과 다른 결제 플랫폼의 통합, 한국 PG 연동 아키텍처, PG사 비교(토스페이먼츠/KG이니시스/NHN KCP 등), Hyperswitch Prism, 또는 Astro + 결제 체크아웃 UI 설계를 물어보면 이 스킬을 로드한다.
---

# 한국 결제 인프라 통합 가이드

## PortOne (포트원) 생태계

### 주요 저장소

| 저장소 | 설명 | 기술 |
|--------|------|------|
| `iamport-react-native` (175⭐) | React Native 결제/본인인증 모듈 | TypeScript |
| `portone_flutter` (73⭐) | Flutter 결제 모듈 | Dart |
| `react-native-sdk` (7⭐) | PortOne v2 React Native SDK | TypeScript |
| `android-sdk` (6⭐) | v2 Android SDK | Kotlin |
| `ios-sdk` | v2 iOS SDK | Swift |
| `server-sdk` (15⭐) | 통합 Server SDK | Python |
| `mcp-server` (25⭐) | PortOne MCP Server | TypeScript |
| `portone-cli` | CLI 도구 | TypeScript |
| `developers.portone.io` (18⭐) | 개발자센터 문서 | MDX |
| `sdk-playground.portone.io` (14⭐) | JS SDK 놀이터 | TypeScript |

> PortOne은 v1 (구 아임포트) → v2 (PortOne)로 마이그레이션 중.
> `*-old` 저장소들은 `server-sdk`로 통합되었다.

## Hyperswitch + PortOne 통합 패턴

### 개요

**Hyperswitch** (42K⭐, Rust)는 오픈소스 결제 오케스트레이터로,
100+ PG 커넥터를 내장한다. PortOne은 **한국 PG 전용 커넥터로 Hyperswitch에 추가**할 수 있다.

### Hyperswitch 관련 저장소

| 저장소 | ⭐ | 설명 |
|--------|-----|------|
| `juspay/hyperswitch` | 42K | 코어 오케스트레이터 (Rust) |
| `juspay/hyperswitch-prism` | 1.4K | ✅ **클라이언트 SDK** — 60+ PG 통일 API (Rust, JS/NPM) |
| `juspay/hyperswitch-web` | 115 | ✅ **Web SDK** — React 기반 체크아웃 UI (ReScript) |
| `juspay/hyperswitch-control-center` | 81 | ✅ **관리자 대시보드** UI (ReScript) |
| `juspay/hyperswitch-control-center-embedded` | 4 | 임베디드 버전 |

### Prism (클라이언트 라이브러리)

**Prism** (`npm install hyperswitch-prism`)은 Hyperswitch의 **stateless 클라이언트 SDK**다.
서버사이드가 아닌 브라우저/앱에서 직접 PG에 연결:

```javascript
// Prism — 하나의 SDK로 60+ PG 지원
import Prism from 'hyperswitch-prism';

const prism = new Prism();
const payment = await prism.authorize({
  amount: 5000,
  currency: 'USD',
  processor: 'stripe',   // → Stripe API로 자동 변환
  card: { number, cvc, exp_month, exp_year },
});
```

**특징:**
- PCI 규제 대상 아님 (카드 데이터가 서버로 안 감)
- DB/로깅 없음 — stateless
- 60+ PG, 100+ 결제 수단
- 프로세서 전환: `processor` 값만 바꾸면 됨

### Web SDK (hyperswitch-web)

**hyperswitch-web** (`@juspay-tech/hyper-js`, React ReScript)은 **체크아웃 UI 위젯**이다.

```javascript
import { Hyper } from '@juspay-tech/hyper-js';

const hyper = Hyper('pk_xxx');
const checkout = hyper.checkout();

await checkout.sessionFlow({
  sessionToken: 'tok_xxx',
  paymentSession: 'pay_on_delivery',
  elements: {
    businessName: 'DADA',
    custom: { theme: { primaryColor: '#6366f1' } },
  },
});
```

**UI 커스터마이징:**
```css
.hyper-checkout { font-family: inherit; }
.hyper-btn { border-radius: 12px; font-weight: 600; }
.hyper-input { border-radius: 8px; border: 2px solid #e5e7eb; }
.hyper-input:focus { border-color: #6366f1; }
```

### 아키텍처

```
[고객사 앱] → Hyperswitch API (통합 결제 오케스트레이션)
                  ↓
       [Hyperswitch PortOne Connector] ← 직접 구현 필요 (Rust)
                  ↓
       [PortOne API] → [국내 PG사들]
```

### 방법 1: Hyperswitch 커스텀 커넥터 (권장 중장기)

Hyperswitch는 `add_connector.md` 가이드로 새 커넥터 추가 지원.

```bash
git clone https://github.com/juspay/hyperswitch.git
cd hyperswitch
```

**구현해야 할 모듈:**
```
crates/hyperswitch_connectors/src/connectors/portone/
├── mod.rs              # 트레이트 구현
├── transformers.rs     # PortOne 응답 → Hyperswitch 표준 형식
└── (request/response 타입은 inline 정의)
```

**필수 API:**
- 결제 생성 (Payment Create)
- 결제 조회 (Payment Retrieve)
- 결제 취소 (Refund Create)
- 웹훅 처리 (Webhook)

**예상 작업량:** Rust 숙련자 기준 2~4주

### 방법 2: 프론트엔드 분기 (즉시 적용)

```javascript
if (isKoreanPayment(method)) {
  // PortOne SDK 직접 호출
  PortOne.requestPayment({ pg: "kakaopay", amount: 10000 });
} else {
  // Hyperswitch SDK
  HyperSwitch.payments.create({ amount: 100, currency: "usd" });
}
```

**장점:** 커스텀 커넥터 불필요, 바로 적용 가능
**단점:** 두 개의 결제 API 관리 필요

### 방법 3: Hyperswitch Webhook + PortOne 브릿지

Hyperswitch의 Webhook 기능으로 PortOne 결제 결과를 수신,
오케스트레이션만 Hyperswitch 사용.

### 방법 4 (신규): Astro + React Islands 분기 (추천 최신)

**Astro**에서 React Island으로 PortOne/Hyperswitch를 각각 렌더링하고,
국가/통화에 따라 자동 분기한다.

```astro
---
// src/pages/payment/index.astro
---
<PaymentRouter client:load country="KR" amount={50000} />
```

```tsx
// PaymentRouter.tsx — PG 분기 Island
function PaymentRouter({ country, amount }) {
  const provider = country === 'KR' ? 'portone' : 'hyperswitch';
  
  if (provider === 'portone')
    return <PortOneCheckout amount={amount} methods={['card','kakaopay','naverpay']} />;

  return <HyperswitchCheckout amount={amount} />;
}
```

**프로젝트 구조:**
```
src/
├── pages/
│   ├── index.astro             # 랜딩
│   ├── payment/index.astro     # 💳 결제 페이지 (Island)
│   └── pricing.astro           # 가격
├── components/payment/
│   ├── PaymentRouter.tsx       # 🧭 PG 분기 Island
│   ├── PortOneCheckout.tsx     # 🇰🇷 PortOne Island
│   ├── HyperswitchCheckout.tsx # 🌍 Hyperswitch Island
│   └── PaymentResult.tsx       # 결과
└── layouts/Layout.astro
```

**분기 UX 흐름:**
```
사용자 → 국가 선택 (🇰🇷🇺🇸🇯🇵🇻🇳)
              ↓
         ┌── 분기 ──┐
         │          │
       한국        해외
         │          │
         ↓          ↓
    PortOne    Hyperswitch
    (토스페이먼츠)  (Stripe)
         │          │
         └── 결과 ✅ ──┘
```

**장점:**
- Astro SSR로 초기 로딩 빠름
- React Island으로 결제 UI만 동적 렌더링
- PortOne SDK는 `<head>`에 `<script>`로 선언, Island에서 `window.PortOne` 접근
- Hyperswitch Web SDK는 Island 내 `useEffect`에서 동적 로드

**주의:**
- Hyperswitch는 `@juspay-tech/hyper-js` CDN 스크립트가 필요
- PortOne은 `https://cdn.portone.io/v2/browser-sdk.js` 스크립트 필요
- 환경변수로 storeId/channelKey/publishableKey 관리

## 한국 PG 상세 비교

> 상세 비교표는 `references/korean-pg-comparison.md` 참고.

| PG사 | 강점 | 약점 | 추천 용도 |
|------|------|------|----------|
| **토스페이먼츠** 🥇 | API 가장 깔끔, 정기결제 강함, 문서 좋음 | 해외 결제 약함 | **국내 1순위 추천** |
| **KG이니시스** | 커버리지 최고 (모든 수단), 안정성 | API 구림, 연동 복잡 | 레거시/대형몰 |
| **NHN KCP** | 정기결제 강함, 안정성 | 계약 조건 엄격, 느린 개발 | 정기결제 특화 |
| **카카오페이** | 사용자 경험 최고 | 카카오 전용, 단독 PG 불가 | 간편결제 옵션 |
| **네이버페이** | 네이버 유저 대상 | 네이버 전용 | 간편결제 옵션 |
| **일반 PG (PortOne)** | 통합 관리 용이 | 수수료 중간 | PG 여러 개 써야 할 때 |

### PG 선택 결정 트리

```text
스타트업/MVP?
  ├─ YES → 토스페이먼츠 (가장 빠름)
  └─ NO
       ├─ 해외도 필요?
       │  ├─ YES → PortOne(국내) + Hyperswitch(해외) ← 이 조합
       │  └─ NO  → 토스페이먼츠 or KG이니시스
       └─ 정기결제 메인?
          ├─ YES → NHN KCP or 토스페이먼츠 (둘 다 강함)
          └─ NO  → 토스페이먼츠 (무난)
```

PortOne을 **중간 레이어**로 쓰면 PG 변경이 자유롭다.
처음부터 PortOne에 연결해두고, 나중에 PG만 교체하면 된다.
참고로 개발자센터 문서(`developers.portone.io`, 18⭐)가 매우 잘 되어 있다.

| PG사 | 특징 | PortOne 연동 |
|------|------|-------------|
| 카카오페이 | JS SDK, 앱투앱 | PortOne 기본 지원 |
| 네이버페이 | JS SDK, 앱투앱 | PortOne 기본 지원 |
| 토스페이먼츠 | 자체 JS SDK | PortOne 기본 지원 |
| KG이니시스 | 구형, 다양한 결제수단 | PortOne 기본 지원 |
| 일반카드 | 간편결제 아님 | PortOne 기본 지원 |
| 가상계좌 | 입금 확인 필요 | Webhook 필요 |
| 계좌이체 | 실시간 | PortOne 기본 지원 |
| 휴대폰 결제 | 소액 위주 | PortOne 기본 지원 |
| 간편결제 (기타) | 각사별 SDK | PortOne 기본 지원 |

## 통합 전략 결정 트리

```
한국 시장만?
  ├─ YES → PortOne 단독 사용. Hyperswitch 불필요
  └─ NO (글로벌 + 한국)
       ├─ 글로벌 비중이 높다?
       │  ├─ YES → Hyperswitch에 PortOne 커스텀 커넥터 (방법 1)
       │  └─ NO  → 프론트엔드 분기 (방법 2)
       └─ 시간이 없다?
          └─ YES → 방법 2로 시작 → 점진적으로 방법 1로 마이그레이션
```

## 참고 자료

- PortOne 개발자센터: https://developers.portone.io
- Hyperswitch 커넥터 추가 가이드: https://github.com/juspay/hyperswitch/blob/main/add_connector.md
- PortOne MCP Server (25⭐): AI 도구와 결제 연동 가능

# 글로벌 결제 인프라 스택 — 리서치 & 통합 가이드

## Visa Direct (VisaNet Push/Pull)

### 개요
Visa Direct는 VisaNet 기반 실시간 Push/Pull 결제 API. 일반 PG(Stripe 등)와 달리 VisaNet에 직접 접근하여 결제를 처리한다.

### 두 가지 핵심 API

| API | 방향 | 설명 | BID 코드 |
|-----|------|------|----------|
| OCT (Original Credit Transaction) | Push (보냄) | 내 계좌 → 유저 Visa 카드로 송금 (지급/페이아웃) | PP, FD, CC, CO |
| AFT (Account Funding Transaction) | Pull (받음) | 유저 Visa 카드에서 내 계좌로 인출 (결제 받음) | AA, PP, LO, CO |

### BID (Business Application Identifier) — Pull 허용 목록

| BID | 사용처 | Visa Direct Pull 가능 |
|-----|--------|---------------------|
| AA | Account Funding (지갑 충전) | ✅ |
| PP | Person-to-Person | ✅ |
| CO | Card Bill Payment | ✅ |
| LO | Loan Repayment | ✅ |
| FD | Funds Disbursement | ❌ (Push 전용) |
| CC | Cash Claims | ❌ (Push 전용) |

### Pull (AFT) 결제 흐름

1. 유저가 내 플랫폼에서 Visa 카드로 결제
2. POST /visadirect/fundstransfer/v1/pullfundstransactions { amount, currency, senderPrimaryAccountNumber, businessApplicationId }
3. VisaNet → 카드 발급사 승인 요청
4. 승인 → 유저 카드에서 자금 인출 → 내 정산 계좌로 실시간~T+1 입금

### Visa Direct vs 일반 PG

| 항목 | Visa Direct Pull | Stripe/CCBill |
|------|-----------------|---------------|
| 카드 종류 | Visa만 | 모든 카드 |
| 네트워크 | VisaNet 직접 | 여러 카드 네트워크 |
| 수수료 | 협상 (~0.5~1.5%) | 2.9%+$0.30 |
| 정산 | 실시간~T+1 | T+2~7 |
| 라이선스 | Originator 필요 | 누구나 가입 |
| 글로벌 | 180+국가, 20억+ 카드 | PG별 상이 |

### 원하는 결제 흐름에 따라 비교

"카드로 결제 받고 싶다" → 두 가지 길:
1. Visa Direct Pull (AFT): Visa 카드만 (40~60% 커버리지), 저수수료, 실시간 정산, Originator 라이선스 필요
2. 일반 PG (Hyperswitch + CCBill/Stripe): 모든 카드 (100% 커버리지), 고수수료, T+2~7 정산, 가입 즉시 사용

→ 가장 강력한 조합: Hyperswitch가 스마트 라우팅
  "Visa 카드 → Visa Direct Pull (저수수료)
   나머지 카드 → CCBill/Stripe (일반 PG)"

### Visa Direct Originator 되는 법
- 직접 신청: Visa에 Originator Agreement 신청 (심사 3~6개월)
- Wallester 경유: Wallester가 Visa Principal Member로서 Visa Direct API 접근권 보유
- Visa Ready 핀테크 파트너: Ingo Payments, TabaPay, i2c 등 중개사 활용

### Wallester Visa Direct 연동 시나리오
Wallester는 Visa Principal Member이므로 Visa Direct API에 직접 접근 가능:
- Visa 카드 발행 (가상/실물)
- BIN Sponsorship (파트너사 카드 발행 지원)
- Visa Direct API 접근권 (Push/Pull 모두 가능)

고객사 입장: Wallester를 통해 카드 발행 + Visa Direct Pull 동시 사용 → "우리 브랜드 Visa 카드로 결제하면 수수료 0%, 실시간 정산"

---

## Visa Direct Pull: 국가별 지원 현황

Visa Direct는 전 세계 180+국가에서 사용 가능하나, Pull(AFT)에는 국가별 규제 제한이 있을 수 있다.

| 국가/지역 | Visa Pull 가능 | 특이사항 |
|-----------|---------------|----------|
| 미국 | ✅ 원활 | 규제 최소, ACH 병행 가능 |
| 유럽 (SEPA) | ✅ 원활 | PSD2, Strong Customer Authentication |
| 영국 | ✅ 원활 | FCA 규제 준수 |
| 한국 | ✅ 가능 | $1만↑ 외국환거래 신고, 해외이용수수료 1~2% |
| 싱가포르 | ✅ 원활 | Visa Direct 아시아 Hub |
| 일본 | ✅ 가능 | 일부 카드사 제한 있을 수 있음 |
| 홍콩 | ✅ 가능 | 자유로운 자본 이동 |
| 호주 | ✅ 원활 | 규제 최소 |
| 인도 | ⚠️ 제한적 | RBI 자본통제, Pull에 추가 규제 |
| 인도네시아 | ✅ 가능 (일부 한도) | 은행별 한도 상이 |
| 태국 | ✅ 가능 | 은행 승인 필요 |
| 말레이시아 | ✅ 가능 | 자본통제 있으나 Visa Pull 허용 |
| 필리핀 | ✅ 가능 | RCBC Visa Direct 론칭 (2025) |
| 베트남 | ⚠️ 제한적 | 연간 해외송금 한도 있을 수 있음 |
| 미얀마 | ⚠️ 은행별 상이 | 자본통제 심함, Visa 자체는 가능 |
| 중국 본토 | ❌ 제한적 | UnionPay 중심, 외화통제 |
| 브라질 | ⚠️ 제한적 | 자본통제, Pix 대체 |
| UAE | ✅ 가능 | 자유로운 자본 이동 |

### 한국(KR) 결제 특화 고려사항

- Visa 보급률: ~40% (Mastercard ~30%, BC/은련 ~30%)
- 해외결제 수수료: Visa 국제환율 + 1~2% 해외이용수수료
- 외국환거래법: $1만 이상 해외송금/결제 시 한국은행 보고
- 로컬 카드사: BC카드 등 일부는 자체 네트워크 우선
- 선호 간편결제: 카카오페이, 네이버페이, 토스 (국내 카드 연동)

권장 한국 결제 전략:
- Visa 카드 (40%) → Visa Direct Pull (저수수료)
- Mastercard/Amex (30%) → Stripe
- BC/은련 등 로컬 (30%) → PortOne + 토스페이먼츠

### 동남아(SEA) 결제 특화 고려사항

| 국가 | Visa 점유율 | 특징 |
|------|------------|------|
| 싱가포르 | ~65% | Visa Direct 지원 가장 안정적 |
| 말레이시아 | ~55% | Visa/Mastercard 균등 |
| 태국 | ~50% | 프롬프트페이 연동 가능 |
| 인도네시아 | ~45% | 고성장 시장, QRIS 병행 |
| 필리핀 | ~40% | RCBC-Visa Direct 파트너십 |
| 베트남 | ~30% | 현금 중심, Visa 성장중 |

권장 SEA 결제 전략:
- Visa 카드 (~40~65%) → Visa Direct Pull
- Visa 외 카드 (~35~60%) → Adyen (SEPA/글로벌) or Stripe
- 로컬 결제수단 → dLocal, Xendit 등 로컬 PG

---

## 결제 인프라 구성 레이어

```
레이어 1: 코어 뱅킹/원장      → SDK.finance, Mambu, Thought Machine
레이어 2: 결제 오케스트레이션   → Hyperswitch (오픈소스)
레이어 3: PG/어퀴어링          → CCBill, Stripe, Adyen, PayPal
레이어 4: 카드 발행             → Wallester, Marqeta, Stripe Issuing
레이어 5: 크립토 레일           → USDT, USDC, Polygon, Ethereum
```

## PG사 특성 매트릭스

| PG | 강점 | 수수료 | 고위험 | 정기결제 | 국가/지역 |
|----|------|--------|--------|----------|-----------|
| **CCBill** | 고위험/Adult 특화, 차지백 방어 | 3.5~7% | ✅ 특화 | ✅ | 미국/유럽/캐나다 |
| **Stripe** | API, 개발자 경험, 글로벌 | 2.9%+$0.30 | ❌ | ✅ | 글로벌 40+국가 |
| **Adyen** | 유럽 SEPA, 단일 플랫폼 | 협의 | ⚠️ 제한적 | ✅ | 글로벌 |
| **PayPal** | 브랜드 신뢰도, 사용자 기반 | 3.49%+$0.49 | ❌ | ✅ | 글로벌 200+국가 |
| **Razorpay** | 인도 특화 | 2% | ❌ | ✅ | 인도 |
| **dLocal** | 신흥국 로컬 결제 | 3~5% | ⚠️ | 제한적 | 아프리카/중남미/아시아 |

### CCBill 특이사항
- 가맹점 등록 가능 국가: 미국, 캐나다, 유럽 참여국 (Lithuania 포함)
- 소비자 결제: 리투아니아 발행 카드로 CCBill 가맹점 결제 가능
- SEPA/EU Direct Debit: 지원
- 주요 업종: Adult, Dating, 구독, 게임, 고위험 E-commerce
- Hyperswitch: 기본 커넥터 미지원 → Rust로 커스텀 개발 필요 (2~4주)

## 카드 발행 플랫폼

| 플랫폼 | BIN 소유 | 라이선스 | 가상카드 | 실물카드 | 지역 |
|--------|----------|----------|----------|----------|------|
| **Wallester** | ✅ Visa Principal Member | 에스토니아 FSA | ✅ | ✅ | EEA 41개국+UK |
| **Marqeta** | ✅ Visa/MC | 미국 | ✅ | ✅ | 미국 |
| **Stripe Issuing** | ⚠️ 파트너 BIN | 미국 | ✅ | ✅ | 미국/유럽 |
| **CoreGold** | ❌ 제3자 BIN | 불투명 | ✅ | ❌ | 글로벌(주장) |

### Wallester 상세

#### 라이선스 및 인증
- Visa Principal Member (직접 BIN 보유)
- PCI DSS Level 1
- 에스토니아 금융감독청(Finantsinspektsioon) 라이선스
- EEA 41개국 + 영국 서비스 가능

#### 제품 기능
- 화이트라벨 카드 발행 가능
- REST API로 실시간 카드 발행
- Apple Pay / Google Pay 지원
- 미국 ACH 계좌 파생 기능 (Direct Debit용)
- 다중 통화 계좌: EUR, USD, SEK, NOK, CZK, HUF, RON, GBP, PLN, DKK (KRW ❌ 미지원)
- 멀티 통화 간 환전 및 계좌 간 이체 기능 내장

#### 요금제 (Free / Premium €199/월 / Platinum €999/월)

Free 요금제 기준 주요 수수료:
- 가상카드: 300장 무료, 추가 €0.35/월
- 실물카드 발급: 무료 (배송 €5~€20)
- 사용자: 무제한 무료
- 계좌 충전 (EUR 은행송금): **무료**
- 계좌 충전 (EUR 외 통화): **€15/회**
- 계좌 충전 (카드, EUR 전용): **1.20%**
- **Foreign Exchange (환전): Visa Exchange Rate + 2%** (해외결제 FX도 동일)
- SEPA 송금 (EUR→EUR): 무료
- 계좌 간 이체 (같은 통화): 무료
- ATM 출금 (유럽 내): 2% (최소 €2)
- ATM 출금 (유럽 외): €2 + 2%
- ATM 잔액 조회: €0.50
- Stablecoin 충전 (USDC): 지원 (수수료 별도)

> ⚠️ KRW 미지원 — 원화 입금/환전 불가. 한국 유저가 Wallester에 직접 자금 입금하려면 EUR 또는 USD 경유 필요 (€15 or 1.20% 추가 비용)

#### 경쟁사 대비 환전 수수료 비교
| 서비스 | 환전 수수료 |
|--------|-----------|
| Wallester (Visa Rate + 2%) | 약 2~3% |
| 일반 은행 환전 | 약 1~2% |
| 위비/토스 환전 | 약 0.5~1% |
| Wise | 약 0.4~0.6% |
| Revolut (프리미엄, 주중 한도 내) | **0%** |

#### 다다앱/플랫폼 결제 시스템에 Wallester 통합 시 권장 구조
```
자체 지갑 원장 (DB 기반, 유저 간 송금 = 무료+즉시)
  ├─ 입금/충전 시에만 Wallester 연동
  ├─ 출금/카드 발행 시에만 Wallester 연동
  └─ 환전 필요 시 Wallester 2% 수수료 발생
```
- 자체 DB 원장 내 이체: **무료 + 즉시**
- 외부 출금 시에만 Wallester 수수료 발생
- 유저 경험: 자체 지갑 내에서는 완전 무료/즉시 송금 가능

## 결제 오케스트레이션

### Hyperswitch
- 언어: Rust
- 커넥터: 100+ PG 내장 (CCBill 미포함)
- 배포: Self-host (AWS/GCP/On-prem) or Cloud
- 라이선스: 오픈소스 (Apache 2.0)
- 핵심 기능:
  - 스마트 라우팅 (조건 기반 PG 선택)
  - 장애 조치 (Failover)
  - 단일 API 통합
  - 비용 분석 대시보드
  - PCI DSS Level 1

### 커스텀 커넥터 개발
```bash
sh scripts/add_connector.sh Ccbill <CCBill_API_URL>
# 구현 파일: crates/hyperswitch_connectors/src/connectors/ccbill/
```

## USDT-VCC-Direct-Debit (GitHub 마케팅 가이드 분석)
- 저장소: plincoln412-art/USDT-VCC-CARD-Direct-Debit (README만, 실제 코드 없음)
- 내용: Meta/Google 2026 Direct Debit 정책 대응 — USDT → CoreGold → ACH 계좌 파생
- 실상: CoreGold 마케팅 페이지 (제3자 VCC 플랫폼, 라이선스 불투명)
- 우리 스택 대체: Wallester가 동일 기능 제공 + 규제 준수 + Visa BIN 직접 보유

## Kinesis Money — 금/은 백킹 암호화폐 플랫폼 분석

### Kinesis 서비스 개요
- KAU: 1토큰 = 1g 금 (실물 1:1)
- KAG: 1토큰 = 1oz 은 (실물 1:1)
- 블록체인: Stellar 포크 (Kinesis Mainnet)
- KVT: Velocity Token — 수수료 수익 분배
- C1USD: USD 페그 스테이블코인 (7.5% APY)
- Virtual Card: Visa 카드 + 2% 골드백 캐시백
- Kinesis Pay: 가맹점 결제 솔루션
- Kinesis Mint: 자체 금/은 주조

### 우리 스택으로 구현 가능한 범위
- 금 토큰 (실물 1:1): ❌ 불가 → PAXG/XAUT 기존 골드토큰 연동으로 대체
- 실물 금고/보관: ❌ 불가 (수억 달러 자본 + 금고 계약 필요)
- 블록체인: ❌ 불가 → 기존 체인(Ethereum/Solana) 사용
- Visa 카드 발행: ✅ Wallester (동등 이상)
- 캐시백/리워드: ✅ SDK.finance
- 결제 처리: ✅ Hyperswitch (CCBill + Stripe + Adyen)
- 가맹점 결제: ✅ Hyperswitch Merchant Portal
- 모바일 앱: ✅ Flutter/React 커스텀 개발
- 예금 상품 (APY): ✅ SDK.finance (고금리 운용 리스크 수반)

결론: Kinesis의 핀테크 프론트(카드/결제/앱)는 구현 가능. 금속 백킹/블록체인 인프라는 불가능. 금 거래 기능이 필요하면 PAXG/XAUT 같은 ERC-20 토큰 연동으로 대체 가능.

## 스택 통합 시나리오

### 1. 글로벌 결제 게이트웨이
```
Hyperswitch
  ├── CCBill → 고위험/Adult/구독
  ├── Stripe → 일반 E-commerce
  └── Adyen → 유럽 SEPA/글로벌
```

### 2. 카드 발행 + 결제
```
Wallester (Visa 카드 발행)
  + Hyperswitch (카드 결제 라우팅)
  + 다중 PG (Stripe/CCBill/Adyen)
```

### 3. Crypto + Fiat 통합
```
USDT 입금
  → Wallester 카드 발행 (Visa)
  → 글로벌 결제 (어디서나 사용)
  → Hyperswitch가 PG별 최적 라우팅
```

### 4. 온프레미스 풀스택 뱅킹
```
SDK.finance (원장/지갑/KYC)
  + Wallester (카드 발행)
  + Hyperswitch (PG 라우팅)
  + CCBill (고위험 결제)
  = 자체 디지털 뱅크 완성
```

## USDT/크립토 → 전통 금융 레일

### 2026 Meta/Google Direct Debit 정책
- 월 $50,000+ 고액 광고 계정: 신용카드 결제 금지
- 강제 전환: Monthly Invoicing 또는 ACH Direct Debit
- 해결책: Wallester를 통해 미국 Checking Account 파생 (Routing # + Account # → ACH Direct Debit 등록)

### Crypto-to-Fiat 파이프라인
```
USDT (사용자)
  → VCC 플랫폼 (Wallester/CoreGold 등)
  → Visa 카드 또는 ACH 계좌 파생
  → 전통 금융망 결제 (Visa/ACH/SEPA)
```

## 리투아니아-에스토니아 핀테크 벨트

| 회사 | 본사 | 역할 |
|------|------|------|
| SDK.finance (TechFin UAB) | 🇱🇹 Vilnius | 핀테크 코어 플랫폼 |
| Wallester AS | 🇪🇪 Tallinn | Visa 카드 발행 |
| TransferGo | 🇱🇹 Vilnius | 송금 |
| Paysera | 🇱🇹 Vilnius | 결제/IBAN |

발트 3국은 EU 핀테크 규제(E-money license, PSD2, SEPA) 하에 안정적인 핀테크 인프라 운영 중.

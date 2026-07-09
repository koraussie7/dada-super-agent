# DADA App Payment System — Integration Guide

## Core Architecture Principle

DADA does NOT need a financial license. DADA = UI + API calls only. All regulated financial activities are handled by licensed partners.

```
DADA App (Flutter) — UI/UX + API calls only
  ↓ REST API (https://pay.privseai.com/api/v1)
DADA Payment API (FastAPI, localhost:8009) — order/wallet/webhook
  ├── open-ledger (복식부기 DB 원장) — internal P2P transfers
  ├── Airwallex — KRW/AUD 결제 수취 + FX (licensed in KR+AU)
  ├── Wallester — Visa card issuing + BIN sponsorship (Visa PM)
  ├── Hyperswitch — PG orchestration (smart routing)
  └── Visa Direct — instant push/pull (Visa cards only)
```

## License-Free Structure

| Who | What | License Needed |
|-----|------|---------------|
| DADA App | UI/UX, API 호출, DB 내부 원장 | ❌ 불필요 |
| Airwallex | KRW/AUD 결제 수취, FX 환전 | ✅ Paynuri (KR) + AFSL (AU) |
| Wallester | Visa 카드 발행, IBAN 계좌 | ✅ 에스토니아 FSA + Visa PM |
| Hyperswitch | PG 라우팅 (오픈소스) | ❌ 불필요 (도구) |
| CCBill | 고위험 결제 처리 | ✅ 미국 라이선스 |

## Legal-Safe Open Source Categories (for DADA)

### ✅ SAFE to use
- **Flutter UI components**: flutter_stripe, payment form UI, QR scanner
- **PG API SDKs**: stripe-python, airwallex-python-sdk
- **Internal DB ledger**: open-ledger (FastAPI + PostgreSQL + double-entry accounting)
- **Payment orchestration**: Hyperswitch (open source PG router)
- **KYC UI**: identity verification screens (actual KYC done by licensed partner)

### ❌ AVOID (need license)
- "P2P Payment Gateway" — 직접 송금 실행
- "Remittance Platform" — 송금업 등록 필요
- "Digital Wallet (real money)" — 전자금융업 등록 필요
- "Crypto Exchange" — 가상자산사업자 신고 필요

## Implemented System (as of 2026-06)

### Backend: DADA Payment API
- **Location**: `/root/dada-backend/` on 225 server
- **Port**: 8009 (dev), Caddy SSL → pay.privseai.com
- **Framework**: FastAPI + Python 3.11
- **Database**: PostgreSQL (in-memory for dev, migrate to DB for prod)

### Endpoints
```
POST /api/v1/auth/signup          # 회원가입
POST /api/v1/auth/signin          # 로그인 + JWT
GET  /api/v1/auth/me              # 내 정보
GET  /api/v1/wallet/balance       # KRW/AUD/USD/USDT 잔액
POST /api/v1/wallet/deposit       # 충전
POST /api/v1/wallet/withdraw      # 출금
POST /api/v1/wallet/transfer      # P2P 송금 (DB only)
GET  /api/v1/wallet/transactions  # 거래내역
GET  /api/v1/wallet/transactions  # (Flutter 호환)
```

### Flutter UI
- Source: Manishram-ai/Cross-Platform-P2P-Money-Transfer-App
- Extracted: `lib/features/{auth,home,onboarding,profile,transactions}`
- API config: `/root/dada-payment-ui/lib/core/utils/global_constants.dart`
- Base URL: `https://pay.privseai.com/api/v1`

### open-ledger (Double-Entry Ledger)
- Cloned: `/root/dada-open-ledger/`
- Stack: FastAPI + PostgreSQL + SQLAlchemy + Alembic
- Key features: double-entry bookkeeping, idempotent transactions, entity isolation
- To integrate: wire DADA Payment API → open-ledger for real accounting

## Open Source Recommendations

| Purpose | Recommended Repo | Why |
|---------|-----------------|-----|
| Flutter payment UI | flutter_stripe (⭐1.1k) | Official Stripe SDK, legally safe |
| DB ledger (FastAPI) | open-ledger (marcieltorres) | FastAPI+PostgreSQL, matches DADA stack |
| PG orchestration | Hyperswitch (⭐42.8k) | Open source, PCI DSS, 100+ connectors |
| Stripe → accounting | stripe-bookkeeper | Converts Stripe data to GAAP entries |

## Payment Strategy by Region

| Region | IN (Receive) | OUT (Send) | FX |
|--------|-------------|-----------|-----|
| 🇰🇷 한국 | Airwallex Paynuri | Wallester SEPA | Airwallex 0.5% |
| 🇦🇺 호주 | Airwallex AU (NPP) | Visa Direct Push | Airwallex 0.5% |
| 🌍 글로벌 | Hyperswitch→Stripe/CCBill | Visa Direct/Push | Airwallex |

## Cost Optimization

| Method | Fee | Speed | Coverage |
|--------|-----|-------|----------|
| Internal DB transfer | **0%** | Instant | DADA-only |
| Visa Direct Pull | 0.5~1% | Real-time | Visa cards (40~50%) |
| Airwallex FX | 0.5~1% | Real-time | KRW↔AUD |
| Wallester FX | **2%** | Instant | EUR/USD/GBP |
| Stripe card | 2.9%+$0.30 | T+2 | All cards |
| CCBill (high-risk) | 3.5~5% | T+2 | High-risk only |

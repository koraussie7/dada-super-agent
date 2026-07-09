# 한국↔호주 송금/환전 아키텍처

> Session: DADA payment system planning (2026-06)

## 구조: Embedded Finance로 라이선스 없이 송금 서비스

```
다다앱 (UI/UX 계층, 라이선스 불필요)
  └── Airwallex API (규제 주체, 60개국 라이선스)
        ├── Paynuri (한국, 2026.1 Airwallex 인수)
        │     ├─ 한국 카드 결제 수취
        │     ├─ 카카오페이/토스/네이버페이
        │     └─ 원화(KRW) 정산
        │
        └── Airwallex Australia (호주 AFSL)
              ├─ AUD 결제 수취 (NPP 실시간)
              ├─ AUD 송금
              └─ PayTo/BPAY

다른 레그 (EU/US):
  └── Wallester (에스토니아 FSA, Visa Principal Member)
        ├─ EUR/USD/GBP 계좌
        ├─ Visa 카드 발행 (가상/실물)
        └─ SEPA/SWIFT 송금

Visa Direct (실시간 출금):
  └── Wallester 통해 간접 접근
        ├─ Push (OCT): 유저 Visa 카드로 즉시 송금
        └─ Pull (AFT): 유저 Visa 카드에서 결제 수취
```

## 한국↔호주 환전 수수료 비교

| 서비스 | KRW→AUD | AUD→KRW | 비고 |
|--------|---------|---------|------|
| Airwallex B2B | 0.5~1% | 0.5~1% | Paynuri 자회사로 직접 FX |
| 시중은행 | 1.5~2% | 1.5~2% | 스프레드 + 중개수수료 |
| Wise | 0.4~0.6% | 0.4~0.6% | 송금 전용 |
| PayPal | 3~4% | 3~4% | 가장 비쌈 |
| USDT 경유 | 0.1~0.5% | 0.1~0.5% | 규제 리스크 |

**Airwallex 경쟁력 포인트:** Paynuri 인수 완료로 한국 라이선스 + 호주 라이선스를 한 회사가 보유. 중개 과정 없이 KRW↔AUD 직접 FX 가능.

## 법적 구조

### DADA가 라이선스 없이 운영 가능한 조건
1. DADA는 UI/UX + Airwallex API 호출 레이어만 담당
2. 실제 자금 이동, KYC/AML, 환전, 정산 = Airwallex가 수행
3. DADA는 사용자 자금을 보유/보관하지 않음
4. "송금 서비스는 Airwallex이 제공합니다" 이용약관 명시
5. DADA는 자체 수수료만 별도로 부과 (Airwallex 수수료 + DADA 마진)

### 라이선스가 필요한 경우 (DADA가 직접 운영시)
- 한국: 소액해외송금업 등록 (자본금 2억원, 금융위원회)
- 호주: AFSL (Australian Financial Services License) or AUSTRAC 등록
- 전자금융거래법 상 "선불전자지급수단" 규제 가능성

## Wallester + Visa Direct 송금 수수료

| 방식 | 수수료 | 소요시간 | 대상 |
|------|--------|---------|------|
| Visa Direct Push | 0.5~1% | 1~5초 실시간 | Visa 카드 소지자 |
| SEPA (EUR→EUR) | 무료 | 수시간~1일 | 유럽 계좌 |
| SWIFT (USD/기타) | €5~€20 | 1~3일 | 글로벌 은행 계좌 |
| Wallester FX (수동) | 2% | 즉시 | Wallester 내 환전 |

## P2P 내부 매칭 (추가 수익 모델)

다다앱 내부에서 한국 ↔ 호주 유저 간 환전 니즈 매칭:
- 내부 스왑 수수료: 0~0.1% (외부 FX 시장 회피)
- 환율 스프레드: 플랫폼이 설정 (0.5~1% 마진)
- 조건: 양쪽 유저가 모두 다다앱에 자금 보유

P2P internal transfer vs external payment 구분:
```typescript
// Internal (DB only) — 무료, 즉시
// 두 유저가 모두 다다앱 내 지갑 보유
wallet.debit(senderId, amount);   // DB UPDATE
wallet.credit(receiverId, amount); // DB UPDATE

// External (Airwallex) — 유료, 실시간~1일
// 실제 KRW/AUD가 은행 계좌로 이동
airwallex.createTransfer({
  from: "DADA_KRW_POOL",
  to: "USER_AUD_ACCOUNT",
  amount: 1000,
  fx: "KRW_TO_AUD"
});
```

## Internal vs External: DB 원장 vs 실제 송금 구분

송금 서비스의 법적 안전성을 위해 반드시 구분해야 하는 개념:

| 구분 | Internal (DB 원장) | External (실제 송금) |
|------|-------------------|---------------------|
| 동작 | DB UPDATE balance만 | 은행/카드망 통해 실제 자금 이동 |
| 수수료 | 무료 | 유료 (0.5~2%) |
| 속도 | 즉시 (DB commit) | 실시간~3일 |
| 라이선스 | ❌ 불필요 | ✅ 필요 (또는 제휴사에 위임) |
| KYC | 플랫폼 자체 규칙 | 법적 KYC 의무 |
| 예시 | 다다 지갑 A → B | 다다 지갑 → 외부 은행 계좌 |

**법적으로 안전한 오픈소스 분류 원칙 (DADA 기준):**

✅ 안전 (UI/API 래퍼/DB 원장 — 라이선스 불필요):
- flutter_stripe (Stripe API 호출, Stripe가 규제)
- open-ledger (FastAPI 복식부기, DB 숫자만 관리)
- stripe-bookkeeper (Stripe 데이터 회계 변환)

❌ 위험 (직접 금융 서비스 실행 — 라이선스 필요):
- p2p-transfer-app (amoako-franque) — DB 원장이지만 "P2P 송금" 오해 위험
- Cross-Platform-P2P-Money-Transfer-App (Manishram-ai) — Flutter 프론트만 사용 가능

## 예상 전체 수수료 (유저 $100 결제 → 다른 유저에게 송금)

| 단계 | 수수료 | 비고 |
|------|--------|------|
| ① 결제 수취 (Airwallex Paynuri) | $2.00 (2%) | 한국 카드 |
| ② 내부 송금 (DB) | $0.00 (0%) | 즉시 |
| ③ 수취 유저 출금 (Visa Direct) | $0.50 (0.5%) | Visa 카드 |
| **총합** | **$2.50 (2.5%)** | |
| vs Stripe 단독 | $4.20 (4.2%) | 약 40% 절감 |

## 관련 링크

- Airwallex: https://www.airwallex.com/au
- Airwallex Embedded Finance: https://www.airwallex.com/hk/platform-api-and-embedded-finance/payments-for-platforms
- Paynuri (Airwallex Korea): https://www.paynuri.com (인수 완료)
- Wallester: https://wallester.com
- Wallester Pricing: https://wallester.com/business/pricing

# DADA Payment Integration Architecture

> Added: 2026-06 session — payment system planning

## Three-Layer Architecture

```
DADA App (UI/UX + 내부 DB 지갑)
  ├── Airwallex (결제 수취 IN + FX)
  │     ├─ Paynuri (한국 KRW 카드/카카오페이)
  │     └─ Airwallex AU (호주 AUD NPP)
  ├── Wallester (카드 발행 + 송금 OUT)
  │     ├─ Visa VCC 발행 (다다 브랜드)
  │     └─ SEPA/SWIFT 송금
  └── Visa Direct (Visa 카드 즉시 송금)
        ├─ Push (OCT): 유료 0.5~1%, 즉시
        └─ Pull (AFT): 유료 0.5~1%, 즉시
```

## 핵심 원칙

| 원칙 | 내용 |
|------|------|
| 내부 P2P 송금 | DB UPDATE = 무료 + 즉시 |
| 외부 출금/입금 | Airwallex/Wallester API = 유료 |
| 라이선스 | DADA 불필요 (Airwallex Embedded Finance) |
| Wallester FX | 2% — 비쌈, KRW↔AUD는 Airwallex 사용 |

## PG 라우팅 규칙

```python
ROUTING = {
    "한국_카드": "Airwallex Paynuri (1.75~2%)",
    "호주_AUD": "Airwallex AU (NPP 실시간)",
    "글로벌_Visa": "Visa Direct Pull (0.5~1%)",
    "글로벌_MC/AMEX": "Stripe (2.9%)",
    "고위험": "CCBill (3.5~5%)",
    "USDT": "Polygon (<0.1%)",
}
```

## 상세 설계

전체 결제 아키텍처 상세는 `payment-architecture` 스킬 및 `references/korea-australia-remittance.md` 참조.

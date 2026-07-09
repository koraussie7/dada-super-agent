---
name: remittance-analysis
description: >
  Multi-currency remittance analysis and arbitrage calculations. Compare
  remittance corridors (Korea↔Vietnam, Korea↔Thailand, Korea↔Myanmar),
  calculate arbitrage profit through USDT/crypto paths, and compare exchange
  rates across sources (Naver 매매기준율, Wise mid-market, bank spreads, P2P).
  Use when the user asks about 송금, 환율, 차익거래, or any multi-step currency
  conversion with profit calculation.
---

# 해외송금 & 환율 차익거래 분석

## 사용자 스타일
- 한국어 명령, 번호/표/이모지로 단계별 정리, **설명 최소화**
- 항상 시나리오 비교: 시장가 / 지정가 / P2P 브릿지 (3가지)
- 각 단계 개별 수익률 + 종합 수익률 표시

## 필수 데이터 소스

| 출처 | 용도 | 엔드포인트 |
|:---|:---|:---|
| Wise API | 중간시세 (0% markup) | `https://wise.com/rates/live?source=USD&target=KRW` |
| Naver 매매기준율 | 은행 기준환율 | `https://finance.naver.com/marketindex/` |
| CoinGecko | USDT/USD + 통화별 | `https://api.coingecko.com/api/v3/simple/price?ids=tether&vs_currencies=...` |
| ExchangeRate-API | USD→전세계 환율 | `https://api.exchangerate-api.com/v4/latest/USD` |
| Upbit API | 실시간 USDT/KRW | `https://api.upbit.com/v1/ticker?markets=KRW-USDT` |
| Bithumb API | 실시간 USDT/KRW | `https://api.bithumb.com/v1/ticker?markets=KRW-USDT` |
| kbizhub API | 통합 USDT 프리미엄 | `http://localhost:3002/api/dashboard` (225) |
| Bybit API | BTC/USDT 실거래 | `https://api.bybit.com/v5/market/tickers?category=spot&symbol=BTCUSDT` |

## 주요 수수료 (2026.06 기준)

| 항목 | 비율/금액 |
|:---|---:|
| 은행 송금보낼때 스프레드 | 1.0~1.5% |
| Wise 수수료 | 0.5% (환율마진 0%) |
| Binance P2P 스프레드 | 0.5% (매수/매도 각각) |
| TRC-20 전송비 | $0.30~$1.00 고정 |
| Bithumb 거래수수료 | 0.1% |

## 계산 공식

### 기본
```
순수익 = 최종수취액 - 투자금
수익률(%) = (순수익 / 투자금) × 100
```

### 단계별 실제환율
```
실제환율 = 기준환율 × (1 ± 스프레드)
  - 매수(살때): 기준율 × (1 + 스프레드)
  - 매도(팔때): 기준율 × (1 - 스프레드)
```

### 단계 추적
```
투자금 → [환율1] → 중간금액1 → [환율2] → 중간금액2 → ... → 최종수취액
```

## 코리더별 특성

### 한국(KRW)↔베트남(VND)
- 한국 USDT 할인: 약 -2~3% (Bithumb/Upbit)
- 베트남 USDT 프리미엄: 약 +0.5%
- **VND→USD 재환전 금물** (은행 1.5% 증발)
- 최적: 한국 USDT 매수 → 베트남 P2P 매도 → VND→KRW Wise 직환전

### 한국(KRW)↔미얀마(MMK)
- 공식환율: ~2,100 MMK/USD
- 블랙마켓/실제환율: 4,000~4,500 MMK/USD (군사정권 제재)
- P2P 유동성 낮음, USDT→THB→KRW 경로 권장
- 4,250 MMK는 블랙마켓 환율로 현실적이지만 채널 확인 필수

### 한국(KRW)↔태국(THB)
- THB/KRW ≈ 47.33 (2026.06 기준)
- DeeMoney: 150 THB 정액 (한국 송금 지원)
- Wise: 0.5% 수수료
- USDT THB 프리미엄: 약 +0.77%

## 환율 출처별 차이

| 출처 | 특성 | 용도 |
|:---|:---|:---|
| **Wise** | 중간시장 100%, 수수료 0.5% | 송금 비교 기준 |
| **Naver 매매기준율** | 은행 내부 기준, 0.05% 이내로 Wise와 유사 | 은행 송금 대비용 |
| **은행 일반** | 기준율 + 1.5% 스프레드 | 일반 고객 실제 부담 |
| **은행 우대** | 기준율 + 0.3% 스프레드 | 우대고객 (Wise보다 유리할 수 있음) |

## Wise 송금 한도
- 1회: 최대 **999,999,999 KRW** (≈$650K)
- 연간: **$100,000 USD** (개인→개인)
- ₩950,000 이상: 수취인 카카오톡 인증 필요
- 발신통화 따라 1회 $5,000 제한 있을 수 있음

## 함정 (Pitfalls)
- ❌ VND→USD 중간환전 (스프레드 1.5%로 차익 전액 소멸)
- ❌ 소액에서 TRC-20 전송비 무시 ($0.30가 ₩5만 이하에서 치명적)
- ❌ 한국 USDT 할인 방향 무시 (한국이 싸므로 한국→해외 방향만 수익)
- ❌ 공식환율만 참고 (미얀마 등 이중환율 국가는 블랙마켓 확인)
- ❌ P2P 유동성 미확인 (미얀마 MMK는 소액만 가능)

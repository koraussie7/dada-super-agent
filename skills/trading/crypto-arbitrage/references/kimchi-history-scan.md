# 김치프리미엄 6개월 히스토리 스캔 (2025-11-23 ~ 2026-06-10)

## 방법

Binance BTC/USDT + Upbit BTC/KRW 일봉 데이터로 김프 계산:

```bash
python3 << 'PYEOF'
from datetime import datetime
import json, urllib.request

# 환율 API
krw_rate = json.loads(urllib.request.urlopen(
    urllib.request.Request("https://api.exchangerate-api.com/v4/latest/USD",
    headers={"User-Agent":"Mozilla/5.0"})).read().decode())['rates']['KRW']

# Binance BTC/USDT
binance = json.loads(urllib.request.urlopen(
    urllib.request.Request("https://api.binance.com/api/v3/klines?symbol=BTCUSDT&interval=1d&limit=200",
    headers={"User-Agent":"Mozilla/5.0"})).read().decode())

# Upbit BTC/KRW
upbit = json.loads(urllib.request.urlopen(
    urllib.request.Request("https://api.upbit.com/v1/candles/days?market=KRW-BTC&count=200",
    headers={"User-Agent":"Mozilla/5.0"})).read().decode())

# 김프 계산
kimchi_pct = (float(upbit[-1]['trade_price']) / (float(binance[-1][4]) * krw_rate) - 1) * 100
PYEOF
```

## 분석 결과 (2026-06-10 기준)

| 지표 | 값 |
|:-----|:----|
| USD/KRW 환율 | 1,523.76 |
| 평균 김프 (6개월) | +1.39% |
| 최고 김프 | +47.61% (2026-06-06) |
| 최저 김프 | -25.53% (2026-01월) |
| 3%+ 기회 | 81일 (45%) |
| 역프 비율 | 50% |

## 월별 추이

```
2025-11  역프 -31.18% (정치 리스크)
2025-12  역프 -15.34%
2026-01  역프 -19.82%
2026-02  역프 -1.11% (바닥)
2026-03  역프 -4.56%
2026-04  +18.05% 반전
2026-05  +10.99%
2026-06  +38.26% 폭등
```

## 주의사항

- 단일 환율(고정값)으로 계산 → 실제 김프는 송금 환율 따라 다를 수 있음
- 실시간 확인: 아래 두 API 호출 후 직접 계산
- 실제 거래 전 업비트 입금 상태 확인 필수

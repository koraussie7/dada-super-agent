# vnstock — 베트남 주식 데이터 파이프라인

## 설치

```bash
pip3 install vnstock
```

## 사용법 (기본)

```python
from vnstock import Vnstock

stock = Vnstock().stock(symbol='HPG', source='VCI')
df = stock.quote.history(start='20200601', end='20260610')
```

## 중요: df['time'] 포맷

VCI 소스의 time 컬럼은 `"YYYY-MM-DD HH:MM:SS"` 형식. 파싱 시 split 필요:

```python
# 잘못됨:
datetime.strptime(str(r["time"]), "%Y-%m-%d")  # ❌ "unconverted data remains"

# 올바름:
t = str(r["time"]).split(" ")[0]  # "2026-06-09 00:00:00" → "2026-06-09"
datetime.strptime(t, "%Y-%m-%d")
```

## 지원 종목 (테스트 완료)

| 종목 | 설명 | 최근가 (2026-06-10) |
|:-----|:------|:--------------------|
| HPG | Hoa Phat Group (철강) | 23,600 VND |
| VIC | Vingroup (부동산) | 193,200 VND |
| FPT | FPT Corp (IT/통신) | 73,700 VND |
| VNM | Vinamilk (유제품) | 58,300 VND |
| MSN | Masan Group (소비재) | 72,400 VND |
| VCB | Vietcombank (은행) | 61,500 VND |
| SSI | SSI Securities (증권) | 26,500 VND |

## 주요 API

```python
# 일봉 데이터
df = stock.quote.history(start='20250101', end='20260610')

# 현재가
ticker = stock.quote.intraday(symbol='HPG')
```

## Deprecation 노트

`Vnstock()`.stock() 방식은 vnstock 4.0.1부터 deprecated. 마이그레이션:

```python
# Old (deprecated):
from vnstock import Vnstock
stock = Vnstock().stock(symbol='HPG', source='VCI')

# New:
from vnstock.api.quote import Quote
q = Quote(symbol='HPG', source='VCI')
```

그러나 deprecation 메시지만 나올 뿐 여전히 작동하므로 당분간 기존 방식 사용 가능.

## 관련 스크립트

- `/root/turtle-trader/vn_sim.py` — 7개 종목 터틀 듀얼필터 시그널 체크
- `/root/turtle-trader/backtest.py` — HPG 터틀 백테스트

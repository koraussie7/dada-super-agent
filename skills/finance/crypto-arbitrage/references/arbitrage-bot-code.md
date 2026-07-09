# USDT 차익거래 봇 코드 레퍼런스

## 프로젝트 구조

```
arbitrage_bot/
├── config.py               # 설정
├── data_collector.py       # 가격 수집
├── arbitrage_calculator.py # 차익 계산
├── main.py                 # 메인 루프
├── requirements.txt        # 의존성
└── .env                    # 환경변수
```

## 실행 흐름

```
main() 루프:
  1. DataCollector.get_all_prices() → prices dict
  2. ArbitrageCalculator.calculate_arbitrage(prices) → result dict
  3. result.should_trade == True → 거래 실행 (또는 알림)
  4. sleep(CHECK_INTERVAL)
```

## 핵심 계산 로직

```python
# VND → KRW 환산
vnd_to_krw = 1.0 / krw_vnd_rate
buy_krw_equiv = bybit_p2p_usdt_vnd_buy * vnd_to_krw

# USDT 1개당 차익
profit_per_usdt = bithumb_usdt_krw - buy_krw_equiv
profit_percent = (profit_per_usdt / buy_krw_equiv) * 100

# 순이익 (수수료 차감)
qty = TRADE_AMOUNT_USDT
gross = profit_per_usdt * qty
transfer_fee = 1.0 * bithumb_usdt_krw     # TRC-20 ~1 USDT
exchange_fee = gross * 0.0004             # 빗썸 0.04%
net_profit = gross - transfer_fee - exchange_fee

# 거래 결정
should_trade = profit_percent >= THRESHOLD_PERCENT
```

## 주요 API

### Bithumb USDT/KRW
```python
resp = requests.get("https://api.bithumb.com/v1/ticker?markets=KRW-USDT")
data = resp.json()
price = float(data[0]['trade_price'])
```

### Binance Spot (글로벌 USDT — CoinGecko 대체)
```python
# CoinGecko가 security scanner에 차단되는 환경에서 사용
resp = requests.get("https://api.binance.com/api/v3/ticker/price?symbol=USDTUSDT")
price = float(resp.json()['price'])
```

### Binance P2P USDT/VND
```python
# 매수가 (가장 싼 판매자)
payload = {
    "page": 1, "rows": 5, "payTypes": [],
    "asset": "USDT", "fiat": "VND", "tradeType": "BUY"
}
resp = requests.post("https://p2p.binance.com/bapi/c2c/v2/friendly/c2c/adv/search",
                     headers={"Content-Type": "application/json"},
                     json=payload)
items = resp.json()['data']
items.sort(key=lambda x: float(x['adv']['price']))
buy_price = float(items[0]['adv']['price'])

# 매도가 (가장 비싼 구매자)
payload["tradeType"] = "SELL"
resp = requests.post(...)
items.sort(key=lambda x: float(x['adv']['price']), reverse=True)
sell_price = float(items[0]['adv']['price'])
```

### Bybit P2P USDT/VND
```python
# 매수가 (가장 싼 판매자)
payload = {
    "tokenId": "USDT",
    "currencyId": "VND",
    "side": "SELL",    # 판매자 기준
    "size": "10",
    "page": 1
}
resp = requests.post("https://api.bybit.com/v5/p2p/item",
                     headers={"Content-Type": "application/json"},
                     json=payload)
items = resp.json()['result']['items']
items.sort(key=lambda x: float(x['price']))
buy_price = float(items[0]['price'])

# 매도가 (가장 비싼 구매자)
payload['side'] = "BUY"
resp = requests.post(...)
items.sort(key=lambda x: float(x['price']), reverse=True)
sell_price = float(items[0]['price'])
```

### 환율 KRW/VND
```python
# 1순위: exchangerate-api.com
resp = requests.get("https://api.exchangerate-api.com/v4/latest/KRW")
data = resp.json()
krw_to_usd = 1.0 / data['rates']['KRW']
usd_to_vnd = data['rates']['VND']
rate = usd_to_vnd * krw_to_usd  # 약 17-19

# 대체: open.er-api.com (exchangerate-api 장애 시)
resp = requests.get("https://open.er-api.com/v6/latest/KRW")
data = resp.json()
# 동일한 rates 구조
```

## 수수료 기준

| 항목 | 비용 | 비고 |
|---|---|---|
| TRC-20 전송 | ~1 USDT | 송금당 고정 |
| 빗썸 매도 | 0.04% | 테이커 기준 |
| 업비트 매도 | 0.05% | 테이커 기준 |

## 진입 조건 체크 (오늘 가격 기준)

```python
# 예: 26,904 VND / 1,518 KRW / 환율 17.73
buy_krw = 26904 / 17.73 = 1517.26
profit = 1518 - 1517.26 = 0.74 (0.05%)
# → 진입 불가 (손익분기점에도 못 미침)
```

## 크론잡 알림

```python
# 매일 09:00, 14:00, 21:00 KST
schedule: "0 9,14,21 * * *"
```

프롬프트에서:
1. 업비트 USDT 현재가 (KRW)
2. 글로벌 USDT 가격 (USD)
3. 김프 계산
4. 바이낸스 P2P USDT/VND 가격
5. VND/KRW 환율
6. 1,000만원 기준 수익 계산

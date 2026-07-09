# Turtle Trading — Implementation Details

Extracted from YouTube video "차트고 나발이고 터틀 트레이딩만 죽어라 하세요"
Based on Richard Dennis's legendary system.

## Core Entries

```python
# Entry: N-period highest high/lowest low
entry_period = 20  # 진입 기준 기간
exit_period = 10   # 청산 기준 기간

# Long entry: close > highest high of last N candles + above 200 EMA
# Short entry: close < lowest low of last N candles + below 200 EMA

# Stop loss: ATR × multiplier (typically 2)
# Position size: (account × risk%) / (ATR × multiplier)
```

## ATR Calculation

```python
def calc_atr(data, period=20):
    trs = []
    for i in range(-period, 0):
        prev_close = data[i-1]["close"]
        tr = max(
            data[i]["high"] - data[i]["low"],
            abs(data[i]["high"] - prev_close),
            abs(data[i]["low"] - prev_close)
        )
        trs.append(tr)
    # Wilder smoothing (RMA)
    alpha = 1 / period
    rma = sum(trs) / period
    for tr in trs[period:]:
        rma = (tr - rma) * alpha + rma
    return rma
```

## Position Sizing (Kelly-style)

```python
risk_amount  = account_balance × (risk_percent / 100)
stop_width   = ATR × atr_multiplier
position_qty = risk_amount / stop_width
```

## Investment Amount Caps

Apply AFTER risk-based sizing. Prevents oversized positions when ATR is large.

```python
invest_amount = position_qty × price

# Upper cap
if max_investment > 0 and invest_amount > max_investment:
    position_qty = max_investment / price

# Lower cap (minimum investment floor)
if min_investment > 0 and invest_amount < min_investment:
    position_qty = min_investment / price

# Portfolio cap
max_qty = (balance × max_position) / price
position_qty = min(position_qty, max_qty)
```

## Four Principles

1. **Max 2% loss per trade** — 한 번 거래에서 2% 이상 손해 보지 않기
2. **Cut losses quickly** — 손실은 빠르고 단호하게 끊기 (데니스는 손절을 '운영비'라고 불렀다)
3. **Let profits run** — 수익은 길게 가져가기 (추세가 터지면 끝까지)
4. **Don't predict, follow the trend** — 예측하지 말고 추세를 따라가기

## Trend Filter

- 200 EMA above price → uptrend only (long signals)
- 200 EMA below price → downtrend only (short signals)
- No signal when price oscillates around 200 EMA (choppy/sideways)

## TradingView Indicator Setup

1. Add "Highest High Lowest Low" indicator
2. Entry period: 20, Exit period: 10
3. Add ATR indicator, period: 20
4. Add 200 EMA as trend filter
5. Long: green line breakout close + above 200 EMA
6. Short: red line breakdown close + below 200 EMA
7. Stop: ATR × 2 below/above entry
8. Take profit: trailing with opposite channel line

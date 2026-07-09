# FX Hybrid Methodology — 전략별 상세 공식

## 1. Carry Trade Strategy

### Core Formula
```
Carry Score = annual_carry_rate / 5.0
Clamped to [-1.0, 1.0]

Where:
- annual_carry_rate = long_currency_rate - short_currency_rate
- AUD/JPY long: AUD 4.35% - JPY 0.50% = +3.85% → score = +0.77
- EUR/USD short: USD 5.50% - EUR 4.00% = -1.50% → score = -0.30

Daily Swap = position_size × abs(carry_rate) / 365
```

### Recommended Pairs for Carry

| Pair | Direction | Carry Rate | Score |
|:-----|:----------|:-----------|:------|
| AUD/JPY | Long | +3.85% | +0.77 |
| USD/JPY | Long | +3.35% | +0.67 |
| NZD/JPY | Long | +3.50% | +0.70 |
| EUR/USD | Short | -1.50% | -0.30 |
| GBP/USD | Short | -1.75% | -0.35 |

### Risk: FX moves >> carry
- AUD/JPY daily ATR ≈ 0.50% (~56 pips at 112)
- Daily carry = 3.85% / 365 = 0.0105%
- One bad day wipes 48 days of carry
- → **Must combine with trend/breakout for timing**

## 2. Trend Following Strategy

### Pseudo-EMA Calculation (when real data unavailable)
```python
# Direction heuristics by pair (based on 2025-2026 trend)
pair_dir = {
    "AUD/JPY": 0.35,   # Uptrend (carry demand)
    "EUR/USD": -0.15,  # Mild downtrend
    "GBP/USD": -0.10,  # Mild downtrend
    "USD/JPY": 0.30,   # Uptrend (BOJ policy)
    "XAU/USD": 0.20,   # Uptrend (inflation hedge)
}
score = strength * 2.0  # Scale to [-1, 1]
```

### When Real EMA Data Available
```python
# 50/200 EMA gap as trend strength
ema_gap_pct = (ema50 / ema200 - 1) * 100
# Normalize: ±5% gap → ±1.0 score
score = clamp(ema_gap_pct / 5.0, -1.0, 1.0)
```

## 3. Fibonacci + Pin Bar Strategy

### Retracement Levels
```
Golden Zone: 38.2% ~ 61.8% of prior move
Sweet Spot: 61.8% (golden ratio, highest probability)

fib_score = (1 - |actual_level - target_level|) × pinbar_strength

Where:
- target_level = 0.618 (preferred entry level)
- pinbar_strength = wick_ratio (lower wick / total bar range for bullish)
```

### Pin Bar Criteria
```
Bullish Pin Bar:
  - Lower wick ≥ 60% of total bar range
  - Upper wick ≤ 20% of total bar range
  - Close in upper third of bar

Bearish Pin Bar:
  - Upper wick ≥ 60% of total bar range
  - Lower wick ≤ 20% of total bar range
  - Close in lower third of bar
```

## 4. Breakout Strategy

### Volatility-Based Breakout Detection
```
breakout_score = recent_movement × 10

Where:
- recent_movement = current_volatility × 0.3
- current_volatility ≈ 20-day ATR (percentage)

Pair volatility estimates (daily):
  AUD/JPY: 0.008 (0.8%)
  EUR/USD: 0.006 (0.6%)
  GBP/USD: 0.008 (0.8%)
  USD/JPY: 0.007 (0.7%)
  XAU/USD: 0.015 (1.5%)
```

### Entry Confirmation
```
True Breakout = Price > 20-day high + (ATR × 0.5)
             AND Volume > 20-day avg volume × 1.5
             AND Price stays above breakout level for 2+ bars
```

## 5. Anti-Grid Strategy

### Rules
```
- Only activates when Carry + Trend agree on direction
- Max 5 grid levels, spaced 10 pips apart
- NO position size increase on loss (Anti-Martingale)
- Each level: 0.01 lot (micro)
- Total max exposure: 0.05 lot
```

### When to Deactivate
```
- Grid has 3+ open levels without 2 levels hitting TP
- Daily loss from grid exceeds $30
- Opposite trend signal emerges
```

## Backtest Assumptions

| Metric | Value | Notes |
|:-------|:------|:------|
| Win rate | 55% | Conservative hybrid estimate |
| Avg win | 2.5% | RR 1:2, 60% TP hit rate |
| Avg loss | 1.2% | 20pip SL, 40pip TP |
| Kelly raw | 25.0% | (0.55×0.025 - 0.45×0.012)/0.025 |
| Diversified | 6.25% | Kelly × 0.25 |
| Monthly trades | 15-25 | 5 pairs, 3-5 signals/month each |
| Max DD | 15% | Hard stop in 7-layer system |
| Annual return (est.) | 30-60% | Depends on market regime |

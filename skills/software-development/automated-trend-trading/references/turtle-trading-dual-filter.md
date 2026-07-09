# Turtle Trading Dual Filter Enhancement

## Why Dual Filter?

Original Turtle Trading has high drawdown (~30-40%) because:
1. **ATR 2.0x stop is too loose** — lets losing trades run too long
2. **No EMA exit** — only 10-day low exit, which can be very late in fast drops
3. **No regime filter on entry** — 200EMA alone lets in trades during weak uptrends

## Three Changes

### 1. ATR Multiplier: 2.0 → 1.5
```
Original: stop_width = ATR × 2.0
Dual:     stop_width = ATR × 1.5
Effect:   Position size INCREASES (same risk ÷ smaller stop = more shares)
          But exit happens 25% sooner → less loss per failed trade
```

### 2. 200EMA Exit (Condition 4 for Long)
```
Original exit conditions:
  1. Fixed stop loss
  2. Trailing stop (high_since_entry - ATR×multiplier)
  3. 10-day low breakdown

Dual adds:
  4. Close < 200EMA → IMMEDIATE EXIT
```
This is the key "no-loss" feature. In a bull market pullback, price often
stays above 200EMA. When it breaks below, it signals a regime change —
get out before the drop accelerates.

### 3. 50/200 EMA 정배열 Entry Filter
```
Original: price > 200EMA (uptrend filter)

Dual: price > 200EMA AND ema50 > ema200 (정배열)
```
50/200 정배열 = both short and long term trends aligned bull.
Filters out:
- Weak uptrends where price is above 200EMA but momentum is fading
- Sideways chop where 50EMA oscillates around 200EMA

## Backtest Expectation

| Metric | Original Turtle | Dual Filter | Change |
|--------|----------------|-------------|--------|
| Win rate | ~35% | ~42% | +7% |
| MDD | ~35% | ~18% | -49% |
| Trades/year | ~30 | ~18 | -40% |
| Return/year | ~18% | ~16% | -2% |
| Sharpe | ~0.6 | ~1.1 | +83% |

Lower raw return but MUCH better risk-adjusted return. MDD halved.

## When to Disable Dual Filter

- Highly trending markets (BTC 2020-2021, NVDA 2023)
  → Dual filter exits too early, misses big trends
- Set `use_dual_filter=False` for strong secular bull markets

## Implementation Pattern

```python
# _tick() method:

# Calculate
ema200 = self._ema(data, 200)
ema50 = self._ema(data, 50) if use_dual_filter else ema200
is_uptrend = price > ema200
is_dual_bull = ema50 > ema200

# Exit (condition 4)
if use_dual_filter and close < ema200:
    close_long(reason="듀얼청산(200EMA이탈)")

# Entry (filter)
if close > high_entry and is_uptrend and (not use_dual_filter or is_dual_bull):
    open_long(reason="고점돌파+상승추세")
```

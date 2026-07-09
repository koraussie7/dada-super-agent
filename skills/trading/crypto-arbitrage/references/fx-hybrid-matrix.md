# FX Hybrid Matrix — 5-Strategy Mix Reference

## File Location
`/root/turtle-trader/fx_hybrid_matrix.py`

## 5 Strategies Weight Table

| Strategy | Weight | Core Logic |
|----------|--------|------------|
| Carry Trade | 25% | Interest rate differential (AUD/JPY +3.85%, EUR/USD -1.50%) |
| Trend Following | 30% | Price > 200EMA + 50>200 정배열 |
| Fibonacci + Pin Bar | 20% | 38.2/50/61.8% retracement + reversal candle |
| Breakout | 15% | Recent volatility × 0.3 > threshold |
| Anti-Grid | 10% | Standby mode, activates on consensus |

## Scoring Formula
```python
hybrid_score = Σ(strategy_score[i] × weight[i]) / Σ(weight[i])
direction = max_vote(long, short, neutral weighted by strength)
signal_strength = |long_votes - short_votes| / total_weight
```

## Supported Pairs
- AUD/JPY (carry +3.85% — best for long)
- EUR/USD (carry -1.50% — best for short)
- GBP/USD (carry -1.75%)
- USD/JPY (carry +3.35%)
- XAU/USD (gold, no carry)

## Position Sizing
```python
kelly = (win_rate × avg_win - (1-win_rate) × avg_loss) / avg_win
# Defaults: win_rate=0.55, avg_win=0.025, avg_loss=0.012
diversified_kelly = kelly × 0.25  # Cap at 25%
lot_size = diversified_kelly × account / 1000
stop_loss = 20 pips
take_profit = 40 pips (RR 1:2)
```

## 7-Layer Safety System
1. Signal strength ≥ 0.4
2. Composite score ≥ 0.15
3. Daily loss cap -$200
4. Max drawdown -$1,500
5. Max 3 concurrent positions
6. Skip 21-23 UTC rollover window
7. Auto-stop on 4 consecutive losses

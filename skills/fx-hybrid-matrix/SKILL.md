---
name: fx-hybrid-matrix
description: Forex hybrid trading system combining 5 strategies (Carry, Trend, Fibonacci+Pin Bar, Breakout, Anti-Grid) with weighted scoring and 7-layer risk protection
version: 1.0.0
---

# FX Hybrid Matrix — 5-Strategy Weighted Trading System

## When to use
- User asks for FX/forex trading strategy
- User wants a "no-loss" or "max profit" combined strategy
- User wants to compare/mix multiple trading approaches
- Building an automated FX signal checker

## 5 Strategy Weights (Default)

| Strategy | Weight | Role |
|----------|--------|------|
| Carry Trade | 25% | Steady swap income |
| Trend Following (EMA) | 30% | Direction bias |
| Fibonacci + Pin Bar | 20% | Precision entries |
| Breakout | 15% | Momentum capture |
| Anti-Grid | 10% | Whipsaw buffer |

## Composite Score Formula

```
hybrid_score = Σ(strategy_score[i] × weight[i]) / Σ(weight[i])

direction = weighted_vote(long_votes, short_votes)
signal_strength = |long_votes - short_votes| / total_weight
```

## 7-Layer Risk Protection

```
1. Signal strength ≥ 0.4 required
2. Composite score |≥ 0.15| required
3. Daily loss hard cap ($200 / 2%)
4. Max total drawdown ($1,500 / 15%)
5. Max 3 concurrent positions
6. No entry during rollover (21-23 UTC)
7. Auto-stop on 4 consecutive losses
```

## Position Sizing

```
Kelly % = (win_rate × avg_win - (1-win_rate) × avg_loss) / avg_win
Diversified Kelly = Kelly × 0.25
Lot = (account × Kelly × signal_strength) / 1000
SL = 20 pips, TP = 40 pips (RR 1:2)
```

## Pairs Tracked

- AUD/JPY (carry + trend), EUR/USD, GBP/USD, USD/JPY, XAU/USD

## Key API Endpoints (Free)

```python
# Exchange rates for all pairs
GET https://api.exchangerate-api.com/v4/latest/USD
```

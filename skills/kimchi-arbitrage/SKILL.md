---
name: kimchi-arbitrage
description: Kimchi Premium (김치프리미엄) arbitrage bot — pre-positioning strategy with TRC20 replenishment, real-time spread monitoring, and automated execution
version: 1.0.0
---

# Kimchi Premium Arbitrage

## Strategy Overview

**Core principle: "보내지 말고 먼저 팔아라" (Sell first, don't send first)**

Pre-position assets on both Korean and global exchanges, then execute simultaneous opposite trades when the premium exceeds threshold. Replenish via TRC20 USDT (1-minute confirmation).

## Key Concepts

| Term | Definition |
|------|------------|
| **김프 (Kimchi Premium)** | (Upbit KRW price / Global USD price × USD/KRW rate − 1) × 100% |
| **Pre-positioning** | Keeping assets on BOTH exchanges before the arbitrage event |
| **TRC20** | Tron USDT — fastest/cheapest cross-exchange transfer (~1 min, ~$1 fee) |
| **Entry threshold** | Typically ≥ 3% for profitable trades |
| **Exit threshold** | Typically ≤ 1% to close position |

## Data Sources

```python
# Binance BTC/USDT (free, no API key)
GET https://api.binance.com/api/v3/ticker/price?symbol=BTCUSDT

# Upbit BTC/KRW (free, no API key)
GET https://api.upbit.com/v1/ticker?markets=KRW-BTC

# USD/KRW exchange rate (free)
GET https://api.exchangerate-api.com/v4/latest/USD
```

## Risk Mitigation

- **송금 시간 리스크**: Solved by pre-positioning (already have assets on both exchanges)
- **입금 정지**: Check Upbit deposit status before entering; have multiple networks ready (TRC20, SOL, BSC)
- **김프 증발**: Entry triggers simultaneous execution; profit locked at entry moment
- **송금 지연**: Use TRC20 USDT exclusively (1-min confirm, $1 fee)

## Execution Flow

```
1. Monitor: 김프 ≥ 3% + Upbit deposit OK + TRC20 normal
2. Execute (simultaneous):
   - Upbit: Sell BTC @ premium KRW price
   - Binance: Buy BTC @ global USD price
3. Profit = premium% × trade_amount (locked immediately)
4. Replenish: Binance USDT → TRC20 → Upbit (1 min)
5. Exit when 김프 ≤ 1%: reverse trades
```

## Pitfalls

- **KRW/USD rate changes** during the trade window significantly affect actual 김프. Always use real-time rate API.
- **Kimchi Premium can go NEGATIVE** (역프). When Upbit price < global price, consider reverse arbitrage (buy Upbit, sell global).
- **Upbit withdrawal limits**: Unverified: ₩1M/day. Verified: higher with banking auth.
- **Travel Rule**: ≥₩1M withdrawals between exchanges may be restricted.
- **Multiple Kimchi Premium sites** (kimpga.com, cryprice.com, cryptoquant.com) use different rate sources — 김프 % varies between them.

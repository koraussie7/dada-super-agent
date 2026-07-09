# Kimchi Premium Historical Analysis (2025-11-23 to 2026-06-10)

## Methodology
- Binance BTC/USDT daily close vs Upbit BTC/KRW daily close
- USD/KRW rate from exchangerate-api.com (fixed at query time)
- Formula: `(upbit_krw / (binance_usdt * krw_rate) - 1) * 100`

## Results

| Metric | Value |
|--------|-------|
| 180-day average | +1.39% |
| All-time high (in period) | +47.61% (2026-06-06) |
| All-time low | -25.53% (2026-01) |
| Days ≥ 3% premium | 81 / 180 (45%) |
| Days with negative premium | 90 / 180 (50%) |

## Monthly Breakdown

| Month | Avg 김프 | Max | Min |
|-------|---------|-----|-----|
| Nov 2025 | -31.18% | -28.84% | -33.49% |
| Dec 2025 | -15.34% | -9.85% | -25.13% |
| Jan 2026 | -19.82% | -13.89% | -25.53% |
| Feb 2026 | -1.11% | +7.00% | -13.92% |
| Mar 2026 | -4.56% | +12.44% | -13.39% |
| Apr 2026 | +18.05% | +26.41% | +9.28% |
| May 2026 | +10.99% | +23.71% | +3.07% |
| Jun 2026 | +38.26% | +47.61% | +24.64% |

## Key Takeaway
- High 김프 periods correlate with Korean political/economic events
- Negative 김프 (역프) is equally common — enables reverse arbitrage
- Recent spike (+40%+) is unprecedented in magnitude

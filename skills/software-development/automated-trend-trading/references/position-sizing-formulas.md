# Position Sizing Formulas

## Priority Chain (applied in order)

```
risk_amount     = balance × (risk_percent ÷ 100)
base_qty        = risk_amount ÷ (ATR × atr_multiplier)
invest_amount   = base_qty × current_price

STEP 1: INVESTMENT CAP
  IF max_investment > 0 AND invest_amount > max_investment:
      qty = max_investment ÷ current_price

STEP 2: INVESTMENT FLOOR
  IF min_investment > 0 AND invest_amount < min_investment:
      qty = min_investment ÷ current_price

STEP 3: ACCOUNT % CAP
  max_qty = (balance × max_position) ÷ current_price
  qty = min(qty, max_qty)
```

## Example (HPG @ 27,500 VND, ATR=500)

| Balance | risk% | atr_mult | Calc Invest | max_inv | Actual Invest |
|---------|-------|----------|-------------|---------|---------------|
| 100M VND | 2% | 1.5x | 73M VND | 50M VND | 50M VND (capped) |
| 50M VND | 2% | 1.5x | 37M VND | 50M VND | 37M VND (within) |
| 10M VND | 2% | 1.5x | 7.3M VND | 50M VND | 7.3M VND (within) |
| 5M VND | 2% | 1.5x | 3.7M VND | 50M VND | 3.7M VND (within) |

## The Kelly / Optimal f Variant

```python
f = optimal_f  # from historical backtest (typically 0.15~0.25)
position = (balance × f) / max_loss_per_share
```

This is NOT the default. The default uses risk_percent (simpler, safer).

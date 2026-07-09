---
name: multi-strategy-trading
description: |
  Design and operate multi-strategy trading systems that combine 3–5
  independent strategies into a single portfolio with weighted voting,
  Kelly Criterion position sizing, and multi-layer risk management.
  Covers FX hybrid matrix, carry+trend+breakout+fib+anti-grid fusion,
  and 7-layer safety guardrails.
---

# Multi-Strategy Trading System

## When to Use

- User asks to combine multiple trading strategies into one system
- User mentions "하이브리드", "혼합전략", "멀티전략", "포토폴리오"
- User wants to mix fundamental (carry) with technical (trend, breakout, fib)
- Task involves Kelly Criterion or fractional Kelly position sizing
- User asks for "무손실 이익극대화" (no-loss profit maximization)

## Architecture

```
fx_hybrid_matrix.py
│
├── Config (account, weights, pairs, risk limits)
│
├── FXData (exchange rate API layer)
│   └── get_rates_batch() — 모든 페어 동시 조회
│
├── StrategyEngine (5개 전략)
│   ├── strategy_carry()       — 이자율 차익 (25%)
│   ├── strategy_trend()       — EMA 크로스 추세추종 (30%)
│   ├── strategy_fib_pinbar()  — 피보나치+핀바 패턴 (20%)
│   ├── strategy_breakout()    — 지지/저항 돌파 (15%)
│   └── strategy_anti_grid()   — Anti-Martingale 그리드 (10%)
│
├── RiskManager (7중 안전장치)
│   └── apply_safeguards() — 모든 필터 통과 검사
│
├── PositionSizer (Kelly Criterion)
│   └── calculate() — Kelly × 0.25 분산계수 적용
│
└── FXHybridMatrix (메인 엔진)
    ├── run_analysis() — 전체 포트폴리오 분석
    └── _print_portfolio_summary() — 통합 리포트
```

## 5-Strategy Mix Formula

### Composite Score

```
하이브리드 스코어 = Σ (전략별점수 × 전략별가중치)

= (carry_score × W_carry) + (trend_score × W_trend)
  + (fib_score × W_fib) + (breakout_score × W_breakout)
  + (grid_score × W_grid)

최종방향 = 가중투표 (long : short : neutral)
진입강도 = |롱표 - 숏표| / 총가중치
```

### Default Weights

| 전략 | 가중치 | 핵심 |
|:-----|:------|:-----|
| 캐리 (Carry) | 0.25 | 금리차 스왑 수익 (AUD/JPY +3.85%) |
| 트렌드 (Trend) | 0.30 | EMA 50/200 크로스 |
| 피보핀바 (Fib+Pin) | 0.20 | 피보나치 되돌림 + 반전캔들 |
| 브레이크아웃 (Breakout) | 0.15 | 변동성 기반 돌파 |
| 안티그리드 (Anti-Grid) | 0.10 | Anti-Martingale 보조 |

### Strategy Scoring (Normalized -1 to 1)

**캐리 트레이드:**
```
score = carry_rate / 5.0
clamped to [-1.0, 1.0]
direction: long if > 0.1, short if < -0.1
```

**트렌드 포로잉:**
```
score = trend_strength × 2.0
clamped to [-1.0, 1.0]
Uses pair-direction heuristics when real EMA data unavailable
```

**피보나치+핀바:**
```
score = (1 - |fib_level - 0.618|) × pinbar_strength
Higher score = closer to golden ratio + strong reversal candle
```

**브레이크아웃:**
```
score = recent_movement × 10
Based on recent volatility relative to ATR
```

**안티그리드:**
```
score = 0.1 (보조 — 활성화 시 0)
Only active when carry + trend align
Max 5 grid levels, no position increase on loss
```

## 7-Layer Safety Guardrails

| # | Guard | Rule | Effect |
|:--|:------|:-----|:-------|
| 1 | 신호강도 | strength < 0.4 → BLOCK | 약한 신호 배제 |
| 2 | 합성점수 | |score| < 0.15 → BLOCK | 모호한 방향 배제 |
| 3 | 일손실한도 | daily PnL < -$200 → STOP | 일일 리스크 캡 |
| 4 | 총손실한도 | total PnL < -$1,500 → HALT | 계좌 MDD 15% |
| 5 | 포지션제한 | active > 3 → BLOCK | 과다분산 방지 |
| 6 | 롤오버회피 | 21~23 UTC → BLOCK | 스프레드 급증 회피 |
| 7 | 연속손실 | 4연속 손실 → STOP | 심리/전략 재점검 |

## Kelly Criterion Position Sizing

### Formula

```
kelly = (win_rate × avg_win - (1-win_rate) × avg_loss) / avg_win
fractional = kelly × 0.25   # 분산계수 — 과도한 레버리지 방지

lot_size = (account × fractional × signal_strength) / 1000
```

### Default Assumptions

| 파라미터 | 값 | 근거 |
|:---------|:---|:------|
| Win rate | 55% | 하이브리드 기대 승률 |
| Avg win | 2.5% | | 
| Avg loss | 1.2% |
| Kelly % | 25.0% | raw Kelly |
| Diversified | 6.25% | × 0.25 분산계수 |
| SL/TP | 20p / 40p | RR 1:2 |

## Weight Optimization

### Manual Adjustment Pattern

```python
# Risk-averse (MDD < 10%)
weights = {
    "carry": 0.40,     # 안정적 스왑 수익
    "trend": 0.25,     # 느린 추세만
    "fib": 0.15,       # 고확률 패턴
    "breakout": 0.10,  # 제한적
    "grid": 0.10,      # 최소화
}

# Aggressive (Max return)
weights = {
    "carry": 0.15,
    "trend": 0.35,
    "fib": 0.25,
    "breakout": 0.20,
    "grid": 0.05,
}
```

## Dealing with Real Exchange Rate Data

### Data Flow

```
FXData.get_rates_batch(pairs)
→ exchangerate-api.com/v4/latest/USD (1 call, all pairs)
→ Returns: { "AUD/JPY": 112.87, "EUR/USD": 1.154, ... }

Strategy calculations use these rates for:
1. Pair-specific indicators (ATR proxy via volatility)
2. Carry rate lookup (from Config.pairs[].carry_rate)
3. Direction heuristics (pre-set per pair)
```

### For Real Trading (MT5/MT4)

Replace the heuristics with real indicator data:
```python
# When real EMA/ATR data is available:
strategy_trend() → uses real 50/200 EMA from broker data
strategy_fib()   → uses real high/low for fib levels
strategy_breakout() → uses real daily range
```

## Files

```
~/fx-hybrid/
├── fx_hybrid_matrix.py     # 메인 엔진
├── fx_hybrid_state.json    # 상태 파일
└── fx_hybrid_log.csv       # 로그
```

## Quick Start

```bash
# 시뮬레이션 실행
cd ~/turtle-trader && python3 fx_hybrid_matrix.py

# Output: 5개 페어 × 5개 전략 분석 → 포트폴리오 리포트
```

## Pitfalls

1. **가중치 과최적화 방지**: 5개 전략 가중치를 지나치게 조정하면 overfitting. 기본 25/30/20/15/10 유지 후 천천히 조정
2. **실제 vs 시뮬레이션**: `dry_run=True` 상태로 최소 1개월 백테스트 후 실전 전환
3. **페어 선택**: carry_rate가 0에 가까운 페어(USD/CHF, EUR/GBP)는 hybrid 효과 적음
4. **시장 환경 변화**: 2025-11~2026-01은 역프/역캐리 환경 — 이때 carry 전략은 숏 방향으로 작동
5. **Kelly 분산계수 유지**: 절대 raw Kelly 사용 금지. ×0.25는 실전에서 검증된 안전 배수
6. **7중 안전장치 비활성화 금지**: 어떤 상황에서도 보호장치를 끄지 말 것. 끄면 무손실 구조 붕괴

## References

- `references/fx-hybrid-methodology.md` — 전략별 상세 공식 및 백테스트 기준
- `references/kelly-criterion-guide.md` — Kelly Criterion 상세 및 FX 적용법

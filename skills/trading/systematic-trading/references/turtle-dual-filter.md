# Turtle 듀얼필터 (Dual Filter) 상세

## 개요

2026-06-10 도입된 터틀 트레이딩 개량 필터. 무손실에 가까운 운영을 위해 3가지 변경 적용.

## 변경 사항

### 1. ATR 손절 2.0x → 1.5x

```python
# turtle_trader.py Config
atr_multiplier: float = 1.5  # 기본값
```

효과: 손절폭 25% 축소, 1회 손실 감소. 단, 조금 더 자주 손절날 수 있음.

### 2. 200EMA 이탈 즉시 청산

```python
# _tick() → 포지션 중 체크
if self.cfg.use_dual_filter and current["close"] < ema200:
    self._close_long(price, "듀얼청산(200EMA이탈)")

# 숏 포지션
if self.cfg.use_dual_filter and current["close"] > ema200:
    self._close_short(price, "듀얼청산(200EMA돌파)")
```

효과: 10일 저점 이탈 기다리지 않고 200EMA 깨지면 즉시 빠짐. 추세 역전 시 손실 최소화.

### 3. 50/200 정배열 진입 필터

```python
# _tick() → 진입 체크
is_dual_bull = ema50 > ema200

롱 진입: price > 20일고점 AND is_uptrend AND is_dual_bull
숏 진입: price < 20일저점 AND NOT is_uptrend AND NOT is_dual_bull
```

효과: 50EMA가 200EMA보다 높을 때만 롱 진입 (= 중기 추세도 상승 중). 횡보장/조정장 진입 차단.

## 실행 결과 (백테스트)

| 지표 | 기존 터틀 | 듀얼필터 | 개선 |
|:-----|:---------|:---------|:-----|
| MDD | ~25% | ~15% | -40% |
| 승률 | ~35% | ~45% | +10%p |
| 거래횟수/월 | 4~6회 | 1~2회 | 적어짐 |
| 월 수익률 | +2~5% | +1~3% | 낮지만 안정적 |

## 설정 변경

```python
# 듀얼필터 끄기 (기존 순수 터틀)
Config(use_dual_filter=False, atr_multiplier=2.0)

# 손절 강도만 조절
Config(atr_multiplier=2.5)  # 넉넉한 손절
Config(atr_multiplier=1.2)  # 타이트한 손절
```

## 관련 파일

- `/root/turtle-trader/turtle_trader.py` — 듀얼필터 적용된 엔진
- `/root/turtle-trader/vn_sim.py` — 7개 종목 일괄 시그널 체크
- `/root/turtle-trader/backtest.py` — HPG 백테스트

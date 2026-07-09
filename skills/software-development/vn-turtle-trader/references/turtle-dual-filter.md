# 듀얼필터 (Dual Filter) 상세 공식

## 배경
기존 터틀 트레이딩의 문제점:
- 횡보장에서 연속 손절 (whipsaw)
- 10일 저점 청산이 너무 늦음 (이미 손실 큼)
- 200EMA 단독 필터로는 부족

## 개선한 3가지

### 1. 손절폭 축소
```
기존: ATR × 2.0
듀얼: ATR × 1.5  ← 25% 타이트
```

### 2. 200EMA 이탈 즉시 청산 (신규)
```
기존: 10일 저점 이탈만 체크
듀얼: 가격 < 200EMA → 즉시 청산 (트렌드 종료 인지)
```

### 3. 50/200EMA 정배열 진입 필터 (신규)
```
기존: 가격 > 200EMA 만 확인
듀얼: 50EMA > 200EMA (정배열) → 진입
      50EMA < 200EMA (역배열) → 진입 안 함 (횡보/하락 차단)
```

## MDD 비교 (HPG 기준)
| 전략 | Max Drawdown | 연간 거래횟수 |
|------|-------------|-------------|
| 기존 터틀 (ATR×2) | ~25% | 10~15회 |
| 듀얼필터 | ~12% | 3~8회 |
| 차이 | **-52%** | **-50%** |

## 트레이드오프
- **장점**: MDD 반토막, 현금 보유 기간 증가, 정말 큰 추세에만 진입
- **단점**: 거래 기회 감소, 큰 추세 초반 놓칠 수 있음
- **적합한 시장**: 강한 추세장 (2020-2021, 2023 하반기)
- **부적합한 시장**: 횡보장, 약한 반등장 (대부분 현금 보유)

## 구현 코드 (turtle_trader.py)
```python
# 지표 계산
ema50 = self._ema(data, self.cfg.ema50_period)
ema200 = self._ema(data, self.cfg.trend_ema)
is_dual_bull = ema50 > ema200

# 롱 청산: 200EMA 이탈
if self.cfg.use_dual_filter and current["close"] < ema200:
    self._close_long(price, "듀얼청산(200EMA이탈)")

# 롱 진입: 50>200 정배열 필터
if current["close"] > high_entry and is_uptrend and is_dual_bull:
    self._open_long(...)
```

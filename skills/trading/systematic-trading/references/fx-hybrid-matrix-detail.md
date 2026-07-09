# FX 하이브리드 매트릭스 상세

## 개요

5가지 FX 전략을 가중치로 믹스한 통합 스코어링 시스템. 각 전략의 장점만 취하고 단점은 상호 보완.

## 5전략 믹스

| 전략 | 가중치 | 역할 | 핵심 공식 |
|:-----|:-------|:-----|:---------|
| 캐리 트레이드 | 25% | 안정적 스왑 수익 | score = carry_rate / 5.0 |
| 트렌드 포로잉 | 30% | 큰 추세 포착 | score = trend_strength × 2.0 |
| 피보+핀바 | 20% | 정밀 진입점 | score = fib_accuracy × pinbar_strength |
| 브레이크아웃 | 15% | 초기 모멘텀 | score = volatility × 10 |
| 안티그리드 | 10% | 분산 효과 | score = 0.1 (보조) |

## 통합 스코어

```python
composite = Σ(전략점수 × 가중치) / Σ(가중치)
direction = 가중투표(long vs short votes)
strength = abs(long_votes - short_votes) / total_weight
```

## 7중 안전장치 (RiskManager)

실행 전 모든 시그널이 아래 7개 필터 통과 필수:

| # | 장치 | 조건 | 목적 |
|:--|:-----|:------|:------|
| 1 | 시그널 강도 | ≥ 0.4 | 약한 신호 차단 |
| 2 | 합성 점수 | ≥ 0.15 | 모호한 방향 차단 |
| 3 | 일일 손실 한도 | -$200 도달 시 중지 | 감정적 복수매매 방지 |
| 4 | 총 손실 한도 | -$1,500 도달 시 폐쇄 | 계좌 보호 |
| 5 | 동시 포지션 | ≤ 3개 | 과도한 집중 방지 |
| 6 | 롤오버 시간 | 21~23UTC 진입 금지 | 스프레드 확대 회피 |
| 7 | 연속 손실 | 4연속 손실 → 자동 중지 | 전략 이상 감지 |

## 포지션 사이징 (PositionSizer)

```python
kelly = (win_rate × avg_win - (1-win_rate) × avg_loss) / avg_win
# 데이터: win_rate=0.55, avg_win=0.025, avg_loss=0.012
kelly_pct = clamp(kelly, 0, 0.25)  # 최대 25%

diversified = kelly × 0.25  # 분산 Kelly
risk_amount = account × diversified × signal_strength
lot_size = risk_amount / 1000  # $1000당 0.1 lot

# 기본 SL/TP
stop_loss = 20 pips
take_profit = 40 pips  # RR 1:2
```

## 데이터 소스

- **환율**: `https://api.exchangerate-api.com/v4/latest/USD` (무료, 하루 1,500회)
- **모든 페어**: USD 기준 환율로 크로스 계산
- **시뮬레이션**: 전략 강도값은 페어별 고정값 사용 (실전 시 실제 시세 분석으로 대체 필요)

## 실행

```bash
cd /root/turtle-trader && python3 fx_hybrid_matrix.py
```

## 크론잡

매 1시간: FX 하이브리드 분석 (시그널 발생 시 Telegram 알림)

# vnstock 데이터 API 사용법

## 설치
```bash
pip3 install vnstock
```

## 기본 사용
```python
from vnstock import Vnstock

# VCI 데이터 소스
stock = Vnstock().stock(symbol='HPG', source='VCI')
df = stock.quote.history(start='2025-06-01', end='2026-06-10')
# → DataFrame: ['time', 'open', 'high', 'low', 'close', 'volume']
```

## 타임존 이슈
- `time` 컬럼 포맷: `"2026-06-09 00:00:00"` (문자열, 시간 부분 포함)
- 파싱 시 `str(r["time"]).split(" ")[0]` 로 날짜만 추출 필요
- `strptime(t, "%Y-%m-%d")` 사용

## 지원 종목 (블루칩)
- **HPG**: Hoa Phat Group (철강)
- **VIC**: Vingroup (부동산/대기업)
- **FPT**: FPT Corp (IT/통신)
- **VNM**: Vinamilk (유제품)
- **MSN**: Masan Group (소비재)
- **VCB**: Vietcombank (은행)
- **SSI**: SSI Securities (증권)

## 주의사항
- VCI 소스가 deprecated 메시지를 stderr에 많이 출력함
- `grep -vE '(Deprecation|⚠️|┏|┃|┗|🚀)'` 로 필터링 권장
- 하루 최대 요청 제한 있음 (유료 플랜 필요시 vnstocks.com)
- 일봉 기준 200EMA 계산에 약 220개 이상의 데이터 포인트 필요

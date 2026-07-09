# Full USDT Arbitrage Bot Skeleton

## Directory Structure

```
arbitrage_bot/
├── main.py                 # 루프: collect → calc → log → sleep
├── config.py               # 설정 (env vars)
├── data_collector.py       # 가격 수집 (빗썸, Bybit P2P, 환율)
├── arbitrage_calculator.py # 차익 계산 + 거래 결정
├── db_manager.py           # SQLite (trades, price_checks, bot_status)
├── trade_executor.py       # 거래 실행 (스켈레톤)
├── notifier.py             # 텔레그램 알림 (스켈레톤)
├── requirements.txt
├── .env.example
├── Dockerfile
├── docker-compose.yml
├── README.md
└── tests/
    ├── __init__.py
    └── test_calculator.py
```

## db_manager.py

```python
import sqlite3
from datetime import datetime


class DBManager:
    def __init__(self, db_path):
        self.db_path = db_path
        self._create_tables()

    def _create_tables(self):
        conn = self._get_connection()
        cursor = conn.cursor()

        # 거래 로그
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS trades (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                exchange_buy TEXT NOT NULL, currency_buy TEXT NOT NULL,
                price_buy REAL NOT NULL, amount_buy REAL NOT NULL,
                exchange_sell TEXT NOT NULL, currency_sell TEXT NOT NULL,
                price_sell REAL NOT NULL, amount_sell REAL NOT NULL,
                profit_krw REAL NOT NULL, profit_percent REAL NOT NULL,
                status TEXT NOT NULL, details TEXT
            )
        """)

        # 가격 체크 로그 (히스토리)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS price_checks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                bithumb_usdt_krw REAL, bybit_buy_vnd REAL,
                bybit_sell_vnd REAL, krw_vnd_rate REAL,
                profit_percent REAL, net_profit_krw REAL,
                should_trade INTEGER, notes TEXT
            )
        """)

        # 봇 상태
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS bot_status (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                status TEXT NOT NULL,
                message TEXT
            )
        """)
        conn.commit()
        conn.close()

    def _get_connection(self):
        return sqlite3.connect(self.db_path)

    def log_trade(self, trade_data):
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO trades (...) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            datetime.now().isoformat(),
            trade_data['exchange_buy'], trade_data['currency_buy'],
            trade_data['price_buy'], trade_data['amount_buy'],
            trade_data['exchange_sell'], trade_data['currency_sell'],
            trade_data['price_sell'], trade_data['amount_sell'],
            trade_data['profit_krw'], trade_data['profit_percent'],
            trade_data['status'], trade_data.get('details', '')
        ))
        conn.commit()
        conn.close()

    def log_price_check(self, prices, calc_result):
        """가격 체크 결과 저장"""
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO price_checks (timestamp, bithumb_usdt_krw,
                bybit_buy_vnd, bybit_sell_vnd, krw_vnd_rate,
                profit_percent, net_profit_krw, should_trade, notes)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            datetime.now().isoformat(),
            prices.get('bithumb_usdt_krw'),
            prices.get('bybit_p2p_usdt_vnd_buy'),
            prices.get('bybit_p2p_usdt_vnd_sell'),
            prices.get('krw_vnd_rate'),
            calc_result.get('profit_percent') if calc_result else None,
            calc_result.get('net_profit_krw') if calc_result else None,
            1 if calc_result and calc_result.get('should_trade') else 0,
            str(calc_result) if calc_result else 'calc_failed'
        ))
        conn.commit()
        conn.close()

    def log_status(self, status, message=""):
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO bot_status (timestamp, status, message) VALUES (?, ?, ?)",
            (datetime.now().isoformat(), status, message)
        )
        conn.commit()
        conn.close()

    def get_summary(self):
        conn = self._get_connection()
        cursor = conn.cursor()
        total_checks = cursor.execute("SELECT COUNT(*) FROM price_checks").fetchone()[0]
        trade_signals = cursor.execute("SELECT COUNT(*) FROM price_checks WHERE should_trade=1").fetchone()[0]
        total_trades = cursor.execute("SELECT COUNT(*) FROM trades").fetchone()[0]
        max_profit = cursor.execute("SELECT MAX(profit_percent) FROM price_checks").fetchone()[0]
        avg_profit = cursor.execute("SELECT AVG(profit_percent) FROM price_checks WHERE profit_percent IS NOT NULL").fetchone()[0]
        last_check = cursor.execute("SELECT timestamp, profit_percent, should_trade FROM price_checks ORDER BY id DESC LIMIT 1").fetchone()
        conn.close()
        return {
            'total_checks': total_checks, 'trade_signals': trade_signals,
            'total_trades': total_trades, 'max_profit_pct': round(max_profit, 2) if max_profit else 0,
            'avg_profit_pct': round(avg_profit, 2) if avg_profit else 0,
            'last_check': last_check,
        }
```

## trade_executor.py (Skeleton)

```python
from config import Config

class TradeExecutor:
    def __init__(self, config: Config):
        self.cfg = config

    def buy_usdt_vnd(self, amount_usdt, max_price_vnd):
        """Bybit P2P에서 USDT 매수 (VND)"""
        # TODO: Bybit P2P API 연동
        print(f"[실행기] Bybit P2P 매수: {amount_usdt} USDT @ 최대 {max_price_vnd} VND")
        return None

    def sell_usdt_krw(self, amount_usdt, min_price_krw):
        """빗썸에서 USDT 매도 (KRW)"""
        # TODO: 빗썸 API 연동
        print(f"[실행기] 빗썸 매도: {amount_usdt} USDT @ 최소 {min_price_krw} KRW")
        return None

    def execute_arbitrage(self, calc_result):
        if not calc_result or not calc_result.get('should_trade'):
            print("[실행기] 조건 미달, 거래 스킵")
            return False
        print(f"[실행기] 🚀 차익거래 실행: {calc_result['net_profit_krw']:,.0f}원 예상")
        return True  # 시뮬레이션 모드
```

## notifier.py (Skeleton)

```python
from config import Config

class Notifier:
    def __init__(self, config: Config):
        self.cfg = config

    def send_message(self, text):
        print(f"[알림기] 📨 {text[:100]}...")
        # TODO: python-telegram-bot 연동
        return True

    def send_alert(self, result):
        if not result: return
        msg = (
            f"🚀 차익거래 진입 가능!\n"
            f"빗썸 USDT: {result['bithumb_usdt_krw']:,} KRW\n"
            f"Bybit P2P: {result['bybit_buy_vnd']:,} VND\n"
            f"수익률: {result['profit_percent']:.2f}%\n"
            f"순이익: {result['net_profit_krw']:,.0f}원"
        )
        self.send_message(msg)
```

## main.py (Complete Loop)

```python
import time
from datetime import datetime
from config import Config
from db_manager import DBManager
from data_collector import DataCollector
from arbitrage_calculator import ArbitrageCalculator

def main():
    cfg = Config()
    db = DBManager(cfg.DB_FILE)
    collector = DataCollector(cfg)
    calculator = ArbitrageCalculator(cfg)

    print(f"[{datetime.now():%Y-%m-%d %H:%M:%S}] 🚀 Arbitrage Bot started")
    print(f"  Interval: {cfg.CHECK_INTERVAL_SECONDS}s")
    print(f"  Threshold: {cfg.ARBITRAGE_THRESHOLD_PERCENT}%")

    while True:
        try:
            print(f"\n[{datetime.now():%H:%M:%S}] 🔍 가격 수집 중...")
            prices = collector.get_all_prices()
            if not prices:
                time.sleep(cfg.CHECK_INTERVAL_SECONDS)
                continue

            result = calculator.calculate_arbitrage(prices)
            db.log_price_check(prices, result)

            if result:
                if result['should_trade']:
                    print("⚠️ *** 차익 조건 충족! ***")
                    print(f"  순이익: {result['net_profit_krw']:,.0f}원")
                else:
                    print(f"  수익률: {result['profit_percent']:.2f}% — 대기 중")

            time.sleep(cfg.CHECK_INTERVAL_SECONDS)

        except KeyboardInterrupt:
            print(f"\n[{datetime.now():%Y-%m-%d %H:%M:%S}] 🛑 Bot stopped")
            db.log_status("stopped", "User interrupt")
            break
        except Exception as e:
            print(f"[{datetime.now():%H:%M:%S}] ❌ 오류: {e}")
            import traceback; traceback.print_exc()
            db.log_status("error", str(e))
            time.sleep(cfg.CHECK_INTERVAL_SECONDS * 2)

if __name__ == "__main__":
    main()
```

## Cron Job Workaround (when SSH is broken)

When SSH terminal is unresponsive but `write_file` reports success, use a one-shot cron job to bootstrap the project:

```python
cronjob(
    action="create",
    name="프로젝트셋업",
    prompt="Create /root/arbitrage_bot/ with all Python files...",
    schedule="1m",         # 1분 후 실행
    repeat=1,              # 1회만
    deliver="origin",      # 결과를 현재 채팅으로
    skills=["writing-plans"]
)
```

The cron job spawns an independent terminal session that can write files even when the interactive SSH is broken. Useful for initial project setup on flaky connections.

## .env Template

```env
ARBITRAGE_THRESHOLD_PERCENT=3.0
TRADE_AMOUNT_USDT=6587
CHECK_INTERVAL_SECONDS=300
DB_FILE=arbitrage.db
TELEGRAM_BOT_TOKEN=
TELEGRAM_CHAT_ID=
BITHUMB_API_KEY=
BITHUMB_SECRET_KEY=
BINANCE_API_KEY=
BINANCE_SECRET_KEY=
```

## Docker

```dockerfile
# Dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
CMD ["python", "main.py"]
```

```yaml
# docker-compose.yml
version: '3.8'
services:
  arbitrage-bot:
    build: .
    container_name: usdt-arbitrage-bot
    restart: unless-stopped
    env_file:
      - .env
    volumes:
      - ./arbitrage.db:/app/arbitrage.db
```

# MASVN (Mirae Asset Vietnam) Connector

Vietnamese securities brokerage. Web platform: https://mastrade.masvn.com

⚠️ **No public REST API.** The connector uses **Selenium WebDriver** to automate the MAStrade React SPA (login, balance check, order placement). No reverse-engineered API endpoints — the browser handles everything.

## Architecture

```
TurtleTrader → Exchange (factory)
                └── masvn → MASVNExchange
                             └── MASVNSelenium (Selenium WebDriver)
                                  ├── login()          → Chrome → mastrade.masvn.com → fill ID/PW → submit
                                  ├── get_balance()    → read balance element from DOM
                                  ├── place_order()    → navigate order page → enter symbol/price/qty → submit
                                  ├── get_positions()  → navigate portfolio page → parse table rows
                                  └── fetch_ohlcv()    → Binance API (mock for simulation only)
```

## Selenium Approach

```python
class MASVNSelenium:
    """Controls Chrome via Selenium to automate MAStrade web trading."""

    def __init__(self, cfg):
        self.driver = None
        self.logged_in = False

    def login(self):
        # Opens mastrade.masvn.com, fills username/password, clicks login button
        # Retains session cookies for subsequent calls

    def place_order(self, symbol, side, price, quantity):
        # Navigates to /trade/order
        # Inputs symbol, selects BUY/SELL, enters price+qty, clicks submit
        # Optionally enters trading password if popup appears

    def get_balance(self):
        # Reads balance from DOM element
        # Returns float VND
```

### Chrome Options (headless)

```python
options = Options()
options.add_argument("--headless=new")     # Run without visible browser
options.add_argument("--no-sandbox")
options.add_argument("--disable-dev-shm-usage")
options.add_argument("--window-size=1400,900")
```

## Prerequisites

### Python packages (MacBook or Server)
```bash
pip3 install selenium webdriver-manager
```

### Chrome browser
- **macOS**: already installed at `/Applications/Google Chrome.app`
- **Linux (server)**: install via `apt install google-chrome-stable` or chromium
- ChromeDriver auto-managed by `webdriver-manager` package

### Environment variables
```bash
export MASVN_ID="아이디"
export MASVN_PW="비밀번호"
export MASVN_ACCOUNT="123-456789-01"
export MASVN_TRADING_PW="1234"
export TURTLE_MAX_INVEST="50000000"        # optional: 투자 상한선
```
Set via `.env` file (auto-created by `setup_mac.sh`).

## Mock Mode

- `mock_mode=True`: logs every action, returns fake balances/positions, never touches real money
- `mock_mode=False`: runs real API calls (requires valid credentials)

## Important Notes

1. **Selenium approach** — the connector uses Selenium WebDriver to automate the MAStrade React SPA. No reverse-engineered API calls. The browser handles all auth and session state.
2. Vietnamese stock symbols: HPG, VIC, VNM, FPT, SSI, VCB, etc.
3. Stocks trade in integer quantities (minimum 100 shares per order for most symbols)
4. Market hours: Vietnam time (UTC+7), Mon-Fri 9:00-15:00 (morning session) with lunch break
5. The OHLCV data uses Binance API (mock for testing only — Vietnamese stock prices differ significantly)
6. **Real trade safety**: always start with `dry_run=True` + `mock_mode=True`. Only switch to real when the user explicitly confirms.

## Cross-Device Setup

Server (225): serves scripts + receives logs
```
http://185.55.243.225:8888/
  ├── /turtle_trader.py     (download)
  ├── /masvn_connector.py   (download)
  ├── /setup_mac.sh         (one-command setup for MacBook)
  ├── /status               (server status + mac log size)
  ├── /logs                 (view received mac logs)
  └── POST /log             (mac sends logs here)
```

MacBook setup:
```bash
bash <(curl -s http://185.55.243.225:8888/setup_mac.sh)
```

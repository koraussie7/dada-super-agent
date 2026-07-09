# Deployment Checklist

## MacBook Setup

### Prerequisites
- [ ] Python 3 installed (`python3 --version`)
- [ ] Chrome installed (`/Applications/Google\ Chrome.app/...`)
- [ ] Internet access (Binance API + MAStrade)

### Installation
- [ ] Run: `bash <(curl -s http://185.55.243.225:8888/setup_mac.sh)`
- [ ] Enter MASVN credentials when prompted
- [ ] Enter max investment amount
- [ ] Verify: `ls ~/turtle-trader/` has `turtle_trader.py`, `masvn_connector.py`, `.env`, `run.sh`

### Test Run (Simulation)
- [ ] `cd ~/turtle-trader && python3 turtle_trader.py`
- [ ] Verify banner shows correct params (dual filter ON/OFF, investment caps)
- [ ] Verify it doesn't crash after 1 tick
- [ ] Check `turtle_log.csv` created

### Selenium (실전)
- [ ] `pip3 install selenium webdriver-manager`
- [ ] Verify: `python3 -c "from selenium import webdriver; print('OK')"`
- [ ] Set `Config.dry_run = False` in turtle_trader.py
- [ ] Set `Config.mock_mode = False` in masvn_connector.py (or auto via dry_run)

### 실전 실행
- [ ] Verify `.env` has all 4 vars: `MASVN_ID`, `MASVN_PW`, `MASVN_ACCOUNT`, `MASVN_TRADING_PW`
- [ ] Run: `cd ~/turtle-trader && source .env && python3 turtle_trader.py`
- [ ] Check first order goes through on MAStrade web

## Server (225) Monitoring

### Caddy Setup
- [ ] Caddy serves `:8888` → `/root/turtle-trader/`
- [ ] Check: `curl http://localhost:8888/status`
- [ ] File list accessible: `curl http://185.55.243.225:8888/`

### File Updates
When files change on server:
- [ ] `cp /path/to/updated/turtle_trader.py /root/turtle-trader/`
- [ ] MacBook needs to re-download: `curl -O http://185.55.243.225:8888/turtle_trader.py`

## After Sell/Loss Event
- [ ] Check turtle_log.csv for exit reason
- [ ] If 듀얼청산(200EMA이탈): normal behavior, wait for next entry
- [ ] If 손절 3회 연속: check if market is in chop → disable dual filter temporarily
- [ ] If MAStrade login fails: check credentials, check if site structure changed

## Daily Simulation Setup (vnstock)

### Prerequisites
- [ ] `pip3 install vnstock`
- [ ] Test: `python3 -c "from vnstock import Vnstock; print('OK')"`

### Daily Morning Routine
- [ ] `cd ~/turtle-trader && python3 vn_sim.py`
- [ ] Check which stocks have signals
- [ ] If signal exists: verify with MAStrade chart before manual override or auto-trade
- [ ] If no signal: continue waiting (현금 보유)

### Troubleshooting
- vnstock deprecation notices are cosmetic — code still works on v4.0.4
- If VCI source fails, try source='FireAnt' or source='SSI'
- Time format error: `str(r["time"]).split(" ")[0]` fixes "2026-06-09 00:00:00" parsing

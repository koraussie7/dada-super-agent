#!/bin/bash
# 🐢 터틀 트레이딩 — 맥북 자동 설치 스크립트
# 사용법: bash <(curl -s http://SERVER:8888/setup_mac.sh)
# SERVER=185.55.243.225:8888

SERVER="http://185.55.243.225:8888"
DIR="$HOME/turtle-trader"

echo ""
echo "  ╔══════════════════════════════════════╗"
echo "  ║  🐢 터틀 트레이딩 맥북 설치         ║"
echo "  ╚══════════════════════════════════════╝"
echo ""

mkdir -p "$DIR" && cd "$DIR"
echo "  📁 $DIR"

echo "  📥 스크립트 다운로드..."
curl -sO "$SERVER/turtle_trader.py"
curl -sO "$SERVER/masvn_connector.py"
chmod +x *.py

echo "  🐍 Python 의존성 확인..."
python3 -c "import json, urllib.request" 2>/dev/null || echo "  ⚠ Python3 필요"

echo "  🌐 Chrome/Selenium 확인..."
python3 -c "from selenium import webdriver; print('✅ selenium OK')" 2>/dev/null || \
    echo "  ⚠ Selenium 미설치: pip3 install selenium webdriver-manager"

# 사용자 입력
echo ""
echo "  ──────────────────────────────────────"
echo "  📋 MASVN 계정 정보 입력"
echo "  ──────────────────────────────────────"
read -p "  MASVN 로그인 ID: " MASVN_ID
read -s -p "  MASVN 비밀번호: " MASVN_PW; echo ""
read -p "  MASVN 계좌번호: " MASVN_ACCOUNT
read -s -p "  거래비밀번호(4자리): " MASVN_TRADING_PW; echo ""
echo ""
echo "  ──────────────────────────────────────"
echo "  💰 투자금액 상한선"
echo "  ──────────────────────────────────────"
read -p "  1회 최대 투자금액 (VND, 기본=50,000,000): " MAX_INV
MAX_INV="${MAX_INV:-50000000}"

if [ -n "$MASVN_ID" ]; then
    cat > "$DIR/.env" << EOF
export MASVN_ID="$MASVN_ID"
export MASVN_PW="$MASVN_PW"
export MASVN_ACCOUNT="$MASVN_ACCOUNT"
export MASVN_TRADING_PW="$MASVN_TRADING_PW"
export TURTLE_MAX_INVEST="$MAX_INV"
EOF
    chmod 600 "$DIR/.env"
    echo "  ✅ .env 저장 완료"
fi

cat > "$DIR/run.sh" << 'SCRIPT'
#!/bin/bash
cd "$(dirname "$0")"
source .env 2>/dev/null
echo "  🐢 터틀 트레이딩 시작..."
python3 turtle_trader.py
SCRIPT
chmod +x "$DIR/run.sh"

echo ""
echo "  ──────────────────────────────────────"
echo "  ✅ 설치 완료!"
echo "  ──────────────────────────────────────"
echo ""
echo "  📂 위치: $DIR"
echo "  ▶ 실행: cd $DIR && python3 turtle_trader.py"
echo "  ▶ 간편: $DIR/run.sh"
echo "  ▶ Selenium: pip3 install selenium webdriver-manager"
echo "  ▶ 모니터: curl http://185.55.243.225:8888/status"
echo ""

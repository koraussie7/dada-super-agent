#!/bin/bash
# ==========================================================
# UAE (Unlimited AI Endpoint) — Full Installation Script
# 9Router + OmniRoute + UAE Server 설치
# ==========================================================
set -e

echo "🚀 UAE Installation Script"
echo "=========================="

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

# ========== Pre-flight checks ==========
echo -e "\n${YELLOW}[1/5] Pre-flight checks${NC}"

# Check node
if ! command -v node &>/dev/null; then
    echo -e "${RED}Node.js not found! Please install Node.js v18+${NC}"
    exit 1
fi
echo -e "  Node.js: $(node --version) ${GREEN}✅${NC}"

# Check npm
if ! command -v npm &>/dev/null; then
    echo -e "${RED}npm not found!${NC}"
    exit 1
fi
echo -e "  npm: $(npm --version) ${GREEN}✅${NC}"

# Check pm2
if ! command -v pm2 &>/dev/null; then
    echo -e "${YELLOW}  pm2 not found, installing...${NC}"
    npm install -g pm2
fi
echo -e "  PM2: $(pm2 --version) ${GREEN}✅${NC}"

# ========== Install 9Router ==========
echo -e "\n${YELLOW}[2/5] Installing 9Router${NC}"
if command -v 9router &>/dev/null; then
    echo -e "  9Router already installed: $(9router --version 2>/dev/null || echo 'v1.0') ${GREEN}✅${NC}"
else
    npm install -g 9router
    echo -e "  9Router installed ${GREEN}✅${NC}"
fi

# ========== Install OmniRoute ==========
echo -e "\n${YELLOW}[3/5] Installing OmniRoute${NC}"
if command -v omniroute &>/dev/null; then
    echo -e "  OmniRoute already installed $(GREEN)✅${NC}"
else
    npm install -g omniroute 2>/dev/null && echo -e "  OmniRoute installed ${GREEN}✅${NC}" || echo -e "  ${YELLOW}OmniRoute install skipped (npm package may differ)${NC}"
fi

# ========== Install UAE Server Dependencies ==========
echo -e "\n${YELLOW}[4/5] Installing UAE Server${NC}"
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
UAE_DIR="$(dirname "$SCRIPT_DIR")/uae"

if [ -f "$UAE_DIR/package.json" ]; then
    cd "$UAE_DIR"
    npm install --production
    echo -e "  UAE dependencies installed ${GREEN}✅${NC}"
else
    echo -e "  ${YELLOW}uae/package.json not found, skipping${NC}"
fi

# ========== Start Services ==========
echo -e "\n${YELLOW}[5/5] Starting Services${NC}"

# 1. 9Router
pm2 delete 9router 2>/dev/null || true
pm2 start $(which 9router) --name 9router -- start --port 20128
echo -e "  9Router started on port 20128${GREEN}✅${NC}"

# 2. OmniRoute
pm2 delete omniroute 2>/dev/null || true
pm2 start $(which omniroute) --name omniroute -- start --port 20129 2>/dev/null && echo -e "  OmniRoute started on port 20129${GREEN}✅${NC}" || echo -e "  ${YELLOW}OmniRoute start skipped${NC}"

# 3. UAE Server
pm2 delete uae 2>/dev/null || true
pm2 start "$UAE_DIR/server.js" --name uae --env UAE_PORT=3001
echo -e "  UAE Server started on port 3001 ${GREEN}✅${NC}"

# Save PM2
pm2 save

echo ""
echo -e "${GREEN}========================================${NC}"
echo -e "${GREEN}✨ UAE Installation Complete!${NC}"
echo -e "${GREEN}========================================${NC}"
echo ""
echo "  📡 9Router:    http://localhost:20128"
echo "  📡 OmniRoute:  http://localhost:20129"
echo "  🚀 UAE Server: http://localhost:3001"
echo ""
echo "  Try: curl http://localhost:3001/api/uae/status"
echo ""

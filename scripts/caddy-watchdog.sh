#!/bin/bash
# Caddy watchdog - checks every 5 min, auto-restarts if dead
# Silent when healthy, noisy when it has to fix something.

set -e

CADDY_SERVICE="caddy.service"
HOSTNAME=$(hostname)

if systemctl is-active --quiet "$CADDY_SERVICE"; then
  # All good, silent exit (watchdog pattern)
  exit 0
fi

# Caddy is down! Try to restart.
echo "🔴 Caddy watchdog: Caddy 서비스가 중단되었습니다! ($(date -u '+%Y-%m-%d %H:%M:%S UTC'))"

systemctl start "$CADDY_SERVICE" 2>&1 || true
sleep 2

if systemctl is-active --quiet "$CADDY_SERVICE"; then
  echo "✅ Caddy watchdog: Caddy 자동 재시작 성공! ($(date -u '+%Y-%m-%d %H:%M:%S UTC'))"
  echo "서버: $HOSTNAME"
else
  echo "❌ Caddy watchdog: Caddy 재시작 실패! 수동 확인이 필요합니다. ($(date -u '+%Y-%m-%d %H:%M:%S UTC'))"
  echo "서버: $HOSTNAME"
  echo ""
  echo "--- systemctl status ---"
  systemctl status "$CADDY_SERVICE" --no-pager 2>&1 || true
  echo ""
  echo "--- 최근 로그 ---"
  journalctl -u "$CADDY_SERVICE" -n 20 --no-pager 2>&1 || true
fi

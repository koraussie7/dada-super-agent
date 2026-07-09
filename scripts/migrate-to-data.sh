#!/bin/bash
# Migrate large directories to /data (new SATA disk)
# Run AFTER setup-new-disk.sh has mounted /data
# Usage: bash ~/.hermes/scripts/migrate-to-data.sh

set -e

DATA="/data"
mkdir -p "$DATA"

# Helper: move and symlink
move_and_link() {
  local SRC="$1"
  local DST="$2"
  local NAME="$3"
  
  if [ ! -e "$SRC" ]; then
    echo "  ⏭️  $NAME — $SRC 없음, 스킵"
    return
  fi
  
  local SIZE=$(du -sh "$SRC" 2>/dev/null | cut -f1)
  
  if [ -L "$SRC" ]; then
    echo "  ⏭️  $NAME — 이미 심볼릭 링크됨 ($(readlink $SRC))"
    return
  fi
  
  mkdir -p "$(dirname "$DST")"
  echo "  📦 $NAME ($SIZE) 이동 중..."
  mv "$SRC" "$DST"
  ln -s "$DST" "$SRC"
  echo "  ✅ $NAME → $DST ($SIZE 확보!)"
}

echo "=============================="
echo "  /data로 디렉토리 이전"
echo "=============================="
echo ""

echo "1) UV 캐시 (현재 ~5.6G)"
move_and_link "/root/.cache/uv" "$DATA/cache/uv" "UV Cache"

echo ""
echo "2) NPM 캐시 (현재 ~1.4G)"
move_and_link "/root/.npm" "$DATA/cache/npm" "NPM Cache"

echo ""
echo "3) Gradle 캐시 (현재 ~11G)"
move_and_link "/root/.gradle" "$DATA/cache/gradle" "Gradle Cache"

echo ""
echo "4) Pub 캐시 (현재 ~2.5G)"
move_and_link "/root/.pub-cache" "$DATA/cache/pub-cache" "Pub Cache"

echo ""
echo "5) Hermes DB (현재 ~4.7G)"
move_and_link "/root/.hermes" "$DATA/hermes" "Hermes DB"

echo ""
echo "6) Hyperspace (현재 ~8.2G)"
move_and_link "/root/.hyperspace" "$DATA/hyperspace" "Hyperspace"

echo ""
echo "7) Ollama 모델 (현재 ~4.4G)"
if [ -d "/root/.ollama" ] && [ ! -L "/root/.ollama" ]; then
  OLLAMA_SIZE=$(du -sh "/root/.ollama" 2>/dev/null | cut -f1)
  echo "  📦 Ollama ($OLLAMA_SIZE) 이동 중..."
  systemctl stop ollama 2>/dev/null || true
  pkill ollama 2>/dev/null || true
  sleep 1
  mv /root/.ollama "$DATA/ollama"
  ln -s "$DATA/ollama" /root/.ollama
  systemctl start ollama 2>/dev/null || true
  echo "  ✅ Ollama → $DATA/ollama"
else
  echo "  ⏭️  Ollama — 없음 또는 이미 링크됨"
fi

echo ""
echo "8) Rustup (현재 ~1.8G)"
move_and_link "/root/.rustup" "$DATA/cache/rustup" "Rustup"

echo ""
echo "=============================="
echo "  이전 완료! 결과 확인"
echo "=============================="
echo ""
echo "=== /data 사용량 ==="
du -sh "$DATA"/*/ 2>/dev/null | sort -rh
echo ""
echo "=== 디스크 상태 ==="
df -h /
df -h /data
echo ""
echo "🎉 완료! 이제 NVMe 공간이 한결 여유로워집니다."

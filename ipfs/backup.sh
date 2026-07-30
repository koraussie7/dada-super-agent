#!/bin/bash
# UAE IPFS Eternal Memory — 백업 스크립트
# 9Router + OmniRoute 설정도 IPFS에 영구 보관

set -e

# 설정
IPFS_DIR="/root/ipfs-uae"
BACKUP_DIR="/tmp/uae-ipfs-backup"
DATE=$(date +%Y%m%d)

echo "🌐 UAE IPFS Backup - $DATE"
echo "============================"

# 1. UAE 설정 백업
echo "[1/3] Collecting UAE configs..."
mkdir -p "$BACKUP_DIR/configs"
cp -r /root/.openclaw/dada-agent/workspace/zeroclaw/dada-super-agent/routers "$BACKUP_DIR/configs/" 2>/dev/null || true
cp /root/.openclaw/dada-agent/workspace/zeroclaw/dada-super-agent/uae/server.js "$BACKUP_DIR/configs/" 2>/dev/null || true

# 2. 9Router + OmniRoute 설정
echo "[2/3] Collecting router configs..."
9router config export > "$BACKUP_DIR/9router-config.json" 2>/dev/null || echo "  (9Router config not available)"
omniroute config export > "$BACKUP_DIR/omniroute-config.json" 2>/dev/null || echo "  (OmniRoute config not available)"

# 3. IPFS 업로드
echo "[3/3] Uploading to IPFS..."
if command -v ipfs &>/dev/null; then
    HASH=$(ipfs add -r -Q "$BACKUP_DIR" 2>/dev/null)
    if [ -n "$HASH" ]; then
        echo "  ✅ IPFS Hash: $HASH"
        echo "$DATE:$HASH" >> "$IPFS_DIR/backup-history.txt"
        echo "  ✅ Backed up!"
    else
        echo "  ❌ IPFS add failed"
    fi
else
    echo "  ⚠️ IPFS not installed. Saving locally."
    mkdir -p "$IPFS_DIR"
    tar -czf "$IPFS_DIR/uae-backup-$DATE.tar.gz" -C "$BACKUP_DIR" .
    echo "  ✅ Local backup: $IPFS_DIR/uae-backup-$DATE.tar.gz"
fi

# Cleanup
rm -rf "$BACKUP_DIR"
echo "✅ Done!"

# 히스토리 보기
if [ -f "$IPFS_DIR/backup-history.txt" ]; then
    echo ""
    echo "📜 Backup History:"
    tail -5 "$IPFS_DIR/backup-history.txt"
fi

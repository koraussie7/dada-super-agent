#!/bin/bash
# Hermes 세션 대화록 → Obsidian Vault 백업 스크립트
# Incremental copy: 새로 생긴 .jsonl 파일만 복사함

SESSIONS_DIR="/root/.hermes/sessions"
VAULT_DIR="/root/obsidian-vault/Hermes Sessions"
TIMESTAMP=$(date '+%Y-%m-%d %H:%M:%S')

mkdir -p "$VAULT_DIR"

NEW_FILES=0
for f in "$SESSIONS_DIR"/*.jsonl; do
    [ -f "$f" ] || continue

    BASENAME=$(basename "$f")
    DEST="$VAULT_DIR/$BASENAME"

    # 파일이 없거나 크기가 다르면 복사
    if [ ! -f "$DEST" ] || [ "$(stat -c%s "$f" 2>/dev/null)" != "$(stat -c%s "$DEST" 2>/dev/null)" ]; then
        cp "$f" "$DEST"
        NEW_FILES=$((NEW_FILES + 1))
    fi
done

# 전체 세션 목록 인덱스 업데이트
{
    echo "# 📜 Hermes 세션 아카이브"
    echo ""
    echo "> 마지막 업데이트: $TIMESTAMP"
    echo ""
    echo "| 세션 ID | 날짜 | 용량 |"
    echo "|---------|------|------|"
    ls -lh "$VAULT_DIR"/*.jsonl 2>/dev/null | while read -r line; do
        SIZE=$(echo "$line" | awk '{print $5}')
        FILE=$(echo "$line" | awk '{print $NF}')
        NAME=$(basename "$FILE" .jsonl | sed 's/session_//')
        echo "| \`$NAME\` | — | $SIZE |"
    done
} > "$VAULT_DIR/_INDEX.md"

if [ "$NEW_FILES" -gt 0 ]; then
    echo "✅ $NEW_FILES개 새 세션 파일이 옵시디언에 백업됨"
else
    echo ""  # silent — nothing new
fi

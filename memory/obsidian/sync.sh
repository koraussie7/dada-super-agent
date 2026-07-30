#!/bin/bash
# =======================================================
# Obsidian ↔ UAE Sync Script
# 옵시디언 볼트(UAE 문서)를 UAE 레포와 동기화
# =======================================================
set -e

OBSIDIAN_VAULT="/root/obsidian-vault"
UAE_MEMORY_DIR="$(cd "$(dirname "$0")/.." && pwd)/memory/obsidian"

echo "📓 UAE ↔ Obsidian Sync"
echo "======================="

# 1. Copy Obsidian UAE docs to repo
echo "[1/3] Copying Obsidian UAE docs → repo..."
mkdir -p "$UAE_MEMORY_DIR/docs"
rsync -av --include="UAE-*.md" --include="*/" --exclude="*" \
  "$OBSIDIAN_VAULT/" "$UAE_MEMORY_DIR/docs/" 2>/dev/null || \
cp "$OBSIDIAN_VAULT"/UAE-*.md "$UAE_MEMORY_DIR/docs/" 2>/dev/null
echo "  Done: $(ls "$UAE_MEMORY_DIR/docs/"*.md 2>/dev/null | wc -l) files"

# 2. Generate index
echo "[2/3] Generating Obsidian index..."
cat > "$UAE_MEMORY_DIR/INDEX.md" << 'IDX'
# Obsidian Vault — UAE Knowledge Base

> 자동 생성된 인덱스 — `/root/obsidian-vault/`의 UAE 문서

| 문서 | 설명 | 
|------|------|
IDX

for f in "$UAE_MEMORY_DIR/docs/"*.md; do
  name=$(basename "$f" .md)
  desc=$(head -1 "$f" 2>/dev/null | sed 's/^# //')
  echo "| [$name](docs/$name.md) | $desc |" >> "$UAE_MEMORY_DIR/INDEX.md"
done

# 3. Git commit if changes
echo "[3/3] Committing changes..."
cd "$(dirname "$0")/.."
if ! git diff --quiet -- memory/obsidian/; then
  git add memory/obsidian/
  git commit -m "sync: Obsidian vault UAE docs $(date +%Y%m%d)"
  echo "  ✅ Committed"
else
  echo "  ✅ No changes"
fi

echo ""
echo "📋 Sync complete!"

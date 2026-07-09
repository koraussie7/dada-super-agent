#!/usr/bin/env bash
# Memory Backup Script — reads Hermes agent memory files and writes dashboard data
# Runs via cron, outputs JSON for the dashboard data.json

set -e

HERMES_DIR="/root/.hermes/profiles/agent-1/memories"
MEMORY_FILE="$HERMES_DIR/MEMORY.md"
USER_FILE="$HERMES_DIR/USER.md"
BACKUP_DIR="/var/www/privseai/puter-apps/progress-dashboard"
DATA_JSON="$BACKUP_DIR/data.json"

# Read memory files
MEMORY_CONTENT=""
USER_CONTENT=""
MEMORY_SIZE=0
USER_SIZE=0

if [ -f "$MEMORY_FILE" ]; then
  MEMORY_CONTENT=$(cat "$MEMORY_FILE" 2>/dev/null)
  MEMORY_SIZE=$(wc -c < "$MEMORY_FILE" 2>/dev/null || echo 0)
fi

if [ -f "$USER_FILE" ]; then
  USER_CONTENT=$(cat "$USER_FILE" 2>/dev/null)
  USER_SIZE=$(wc -c < "$USER_FILE" 2>/dev/null || echo 0)
fi

# Memory usage calculation (memory limit is ~1400 chars for each)
MEMORY_LIMIT=1375
MEMORY_CHARS=${#MEMORY_CONTENT}
USER_CHARS=${#USER_CONTENT}
TOTAL_CHARS=$((MEMORY_CHARS + USER_CHARS))
TOTAL_LIMIT=$((MEMORY_LIMIT * 2))
MEMORY_USAGE_PCT=$((TOTAL_CHARS * 100 / TOTAL_LIMIT))

# Count entries (separated by §§ or §)
MEMORY_ENTRIES=$(echo "$MEMORY_CONTENT" | grep -c "§" 2>/dev/null || echo 0)
USER_ENTRIES=$(echo "$USER_CONTENT" | grep -c "§" 2>/dev/null || echo 0)

# Extract key data from the files — grab first 3 lines of each
MEMORY_PREVIEW=$(echo "$MEMORY_CONTENT" | head -c 200 2>/dev/null)
USER_PREVIEW=$(echo "$USER_CONTENT" | head -c 200 2>/dev/null)

# Check last backup time
BACKUP_FILE="$BACKUP_DIR/memory-backup.json"
LAST_BACKUP="never"
BACKUP_AGE=""
if [ -f "$BACKUP_FILE" ]; then
  LAST_BACKUP=$(stat -c '%y' "$BACKUP_FILE" 2>/dev/null | cut -d'.' -f1)
  BACKUP_AGE=$(stat -c '%Y' "$BACKUP_FILE" 2>/dev/null)
fi

# Save backup
cat > "$BACKUP_FILE" << 'EOF'
{
  "timestamp": "'$(date -u +"%Y-%m-%dT%H:%M:%SZ")'",
  "memory": "'$(echo "$MEMORY_CONTENT" | python3 -c "import sys,json; print(json.dumps(sys.stdin.read()))" 2>/dev/null || echo "")'",
  "user": "'$(echo "$USER_CONTENT" | python3 -c "import sys,json; print(json.dumps(sys.stdin.read()))" 2>/dev/null || echo "")'"
}
EOF

# Save to a compact memory-status.json for the dashboard
cat > "$BACKUP_DIR/memory-status.json" << MEMEOF
{
  "timestamp": "$(date -u +"%Y-%m-%dT%H:%M:%SZ")",
  "memory_file": {
    "path": "$MEMORY_FILE",
    "size_bytes": $MEMORY_SIZE,
    "chars": $MEMORY_CHARS,
    "entries": $MEMORY_ENTRIES,
    "usage_pct": $MEMORY_USAGE_PCT
  },
  "user_file": {
    "path": "$USER_FILE",
    "size_bytes": $USER_SIZE,
    "chars": $USER_CHARS,
    "entries": $USER_ENTRIES
  },
  "summary": {
    "total_chars": $TOTAL_CHARS,
    "total_limit": $TOTAL_LIMIT,
    "usage_pct": $MEMORY_USAGE_PCT,
    "last_backup": "$LAST_BACKUP"
  },
  "preview": {
    "memory": $(echo "$MEMORY_CONTENT" | head -c 200 | python3 -c "import sys,json; print(json.dumps(sys.stdin.read()))" 2>/dev/null),
    "user": $(echo "$USER_CONTENT" | head -c 200 | python3 -c "import sys,json; print(json.dumps(sys.stdin.read()))" 2>/dev/null)
  }
}
MEMEOF

echo "MEMORY_BACKUP_OK|usage=${MEMORY_USAGE_PCT}%|chars=${TOTAL_CHARS}/${TOTAL_LIMIT}"

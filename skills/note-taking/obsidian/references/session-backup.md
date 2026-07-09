# 📜 세션 대화록 옵시디언 백업

Hermes Agent의 대화 기록(session JSONL 파일)을 Obsidian Vault에 백업하는 패턴.

## When to Use

- 사용자가 "대화 기록 백업", "옵시디언에 대화 저장", "session backup" 요청
- Hermes 서버의 세션 파일을 장기 보존하고 싶을 때
- Syncthing/WebDAV로 노트북과 동기화되는 옵시디언 볼트에 접근 가능할 때

## Architecture

```
~/.hermes/sessions/*.jsonl  ──[cron + bash script]──▶  ~/obsidian-vault/Hermes Sessions/
                                                              └── _INDEX.md (auto-generated)
```

- **no_agent=true** cron job: script stdout이 그대로 전달됨
- **Incremental copy**: 크기/존재 여부 비교 → 새 파일만 복사
- **Auto-index**: `_INDEX.md`에 세션 목록 + 용량 표시

## Setup Script

`~/.hermes/scripts/backup-sessions-to-obsidian.sh`:

```bash
#!/bin/bash
SESSIONS_DIR="/root/.hermes/sessions"
VAULT_DIR="/root/obsidian-vault/Hermes Sessions"
TIMESTAMP=$(date '+%Y-%m-%d %H:%M:%S')

mkdir -p "$VAULT_DIR"

NEW_FILES=0
for f in "$SESSIONS_DIR"/*.jsonl; do
    [ -f "$f" ] || continue
    BASENAME=$(basename "$f")
    DEST="$VAULT_DIR/$BASENAME"
    if [ ! -f "$DEST" ] || [ "$(stat -c%s "$f" 2>/dev/null)" != "$(stat -c%s "$DEST" 2>/dev/null)" ]; then
        cp "$f" "$DEST"
        NEW_FILES=$((NEW_FILES + 1))
    fi
done

# Auto-generate index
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

[ "$NEW_FILES" -gt 0 ] && echo "✅ $NEW_FILES개 새 세션 파일이 옵시디언에 백업됨" || echo ""
```

## Cron Job Setup

```bash
hermes cron create \
  --name "세션 대화록 옵시디언 백업" \
  --schedule "0 2 * * *" \
  --script backup-sessions-to-obsidian.sh \
  --no-agent \
  --deliver local
```

**Key parameters:**
- `--no-agent`: script 호출만 하고 LLM 안 씀 (토큰 0)
- `--deliver local`: 결과를 사용자에게 보내지 않고 로그만 기록
- Script 경로가 상대경로면 `~/.hermes/scripts/`에서 찾음

## Pitfalls

- ⚠️ **파일명 패턴 확인**: 세션 파일이 `session_*.jsonl`인지 `*.jsonl`인지 실제 디렉토리를 보고 결정할 것. (내부 세션은 `20260513_*.jsonl` — `session_` prefix 없음)
- ⚠️ **처음 실행 시에는 반드시 수동 검증**: 스크립트 만들고 `bash script.sh`로 테스트한 다음 크론잡 등록
- ⚠️ **용량**: 큰 세션 파일(>1MB)은 옵시디언 볼트의 Syncthing 동기화에 부하를 줄 수 있음. 필요한 경우 `_INDEX.md`에 모든 항목 요약만 보관하고 원본은 별도 스토리지로
- ⚠️ **Index 형식**: Obsidian은 `|` 테이블을 렌더링하므로 _INDEX.md는 사람이 읽기 좋은 형태로 유지
- ⚠️ **Session pruning**: Hermes가 자동으로 오래된 세션을 삭제할 수 있음. 백업이 유실되지 않도록 주기적으로 확인

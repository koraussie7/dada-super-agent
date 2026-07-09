# 📝 텔레그램 대화 옵시디언 자동 저장 (SQLite 기반)

Hermes의 `state.db` SQLite 데이터베이스에서 `source='telegram'` 세션을 읽어
가독성 좋은 마크다운 대화록으로 변환하여 Obsidian vault에 저장한다.

## 기존 방법과의 차이점

| 항목 | session-backup.md | telegram-to-obsidian.py |
|------|------------------|------------------------|
| 데이터 원천 | `~/.hermes/sessions/*.jsonl` (파일) | `~/.hermes/state.db` (SQLite) |
| 출력 포맷 | 원본 JSONL + _INDEX.md | 포맷팅된 마크다운 (🤖👤 이모지) |
| 소스 필터 | 전체 세션 | `source='telegram'` 만 |
| 사람 가독성 | 낮음 (기계용 JSON) | 높음 (대화록) |
| 옵시디언 검색 | 불가 (jsonl) | 가능 (.md 파일) |
| 툴 출력 | 포함 | 자동 제외 |

## 데이터 흐름

```
텔레그램 봇 → Hermes 세션 → state.db (SQLite, messages 테이블)
                                   ↓
                   telegram-to-obsidian.py (크론 매시 정각)
                                   ↓
                   ~/obsidian-vault/Chat History/YYYY-MM-DD 제목.md
```

## state.db 스키마 (핵심 부분)

```sql
-- 세션 메타
CREATE TABLE sessions (
    id TEXT PRIMARY KEY,
    source TEXT,                -- 'telegram', 'cli', 'api_server', 'cron', 'acp'
    model TEXT,
    started_at REAL,
    ended_at REAL,
    message_count INTEGER,
    title TEXT
);

-- 대화 메시지
CREATE TABLE messages (
    session_id TEXT REFERENCES sessions(id),
    role TEXT,                  -- 'user', 'assistant', 'tool'
    content TEXT,
    timestamp REAL
);
```

## 스크립트 동작 방식

1. `state.db`에서 `source='telegram'` 세션을 최신순으로 조회
2. 트래킹 파일(`.telegram_obsidian_tracker.json`)로 이미 저장된 세션 제외
3. 각 세션의 메시지를 조회하여 포맷팅
4. 첫 사용자 메시지 첫 줄을 파일명/제목으로 사용
5. `Chat History/` 폴더에 `YYYY-MM-DD 제목.md` 형식으로 저장
6. 파일명 중복 시 `(2)`, `(3)` 접미사 자동 추가

## 포맷 규칙

- **프론트매터**: date, platform, model, session, messages, tags
- **👤 사용자 메시지**: 원본 그대로
- **🤖 AI 응답**: 연속된 assistant 메시지는 하나로 병합
- **툴 출력**: 완전히 제외
- 빈 assistant 메시지(구분용 메시지)도 제외

## 환경변수

- `HERMES_STATE_DB`: state.db 경로 (기본: `~/.hermes/state.db`)
- `OBSIDIAN_VAULT`: 출력 디렉토리 (기본: `~/obsidian-vault/Chat History`)
- `TRACKING_FILE`: 트래킹 파일 경로 (기본: `~/.hermes/conf/.telegram_obsidian_tracker.json`)

## 첫 실행 시 고려사항

- 첫 실행 시 **모든 과거 세션**이 일괄 저장됨 (수백 개 가능)
- 완료까지 수 초~수십 초 소요
- 이후 매 실행은 신규 세션만 처리 (빠름)
- `--force` 플래그로 전체 재저장 가능

## 크론 설정 참고

매시 정각 실행. 로그는 `/var/log/telegram-obsidian.log`:
```
0 * * * * cd /root && python3 /root/.hermes/skills/note-taking/obsidian/scripts/telegram-to-obsidian.py >> /var/log/telegram-obsidian.log 2>&1
```

> ⚠️ **크론 경로 주의:** 두 버전의 스크립트가 존재할 수 있음:
> - `/root/scripts/telegram-to-obsidian.py` (사용자 크론에서 직접 실행)
> - `/root/.hermes/skills/note-taking/obsidian/scripts/telegram-to-obsidian.py` (스킬 번들, 항상 최신)
>
> 크론은 **스킬 번들 버전**을 참조하는 것이 유지보수에 좋음. 환경변수(`HERMES_STATE_DB`, `OBSIDIAN_VAULT`)를 활용해 경로 하드코딩 없이 사용 가능.

## 장기 유지보수

- 저장된 대화는 `tags: [chat-history, telegram]` 으로 옵시디언에서 검색 가능
- 트래킹 파일은 최근 100개 세션만 보관 (메모리 효율)

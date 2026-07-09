#!/usr/bin/env python3
"""
텔레그램 대화 → Obsidian 자동 저장 스크립트

Hermes state.db SQLite에서 telegram source 세션을 읽어
Obsidian vault의 Chat History/ 폴더에 깔끔한 마크다운으로 저장.

사용법:
  python3 telegram-to-obsidian.py                 # 모든 미저장 세션 저장
  python3 telegram-to-obsidian.py --force         # 전체 다시 저장 (트래커 리셋)

크론 등록 (매 1시간):
  0 * * * * cd /root && python3 /root/scripts/telegram-to-obsidian.py >> /var/log/telegram-obsidian.log 2>&1

의존성: Python 표준 라이브러리만 사용 (sqlite3, json, datetime, os, re, sys)
"""

import sqlite3
import json
import os
import re
import sys
from datetime import datetime

STATE_DB = os.environ.get('HERMES_STATE_DB',
    os.path.expanduser('~/.hermes/state.db'))
OBSIDIAN_DIR = os.environ.get('OBSIDIAN_VAULT',
    os.path.expanduser('~/obsidian-vault/Chat History'))
TRACKING_FILE = os.environ.get('TRACKING_FILE',
    os.path.expanduser('~/.hermes/conf/.telegram_obsidian_tracker.json'))

UNKNOWN_CHAT = "UAE(Unlimited AI endpoint)"

os.makedirs(OBSIDIAN_DIR, exist_ok=True)
os.makedirs(os.path.dirname(TRACKING_FILE) or '.', exist_ok=True)


def load_tracker():
    if os.path.exists(TRACKING_FILE):
        try:
            with open(TRACKING_FILE, 'r') as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError):
            return {}
    return {}


def save_tracker(tracked):
    items = sorted(tracked.items(), key=lambda x: x[1].get('date', ''), reverse=True)
    tracked = dict(items[:100])  # 최근 100개만 유지
    with open(TRACKING_FILE, 'w', encoding='utf-8') as f:
        json.dump(tracked, f, ensure_ascii=False, indent=2)


def get_username(messages):
    """첫 사용자 메시지에서 대화명 추출 (최대 40자)"""
    for m in messages:
        if m.get('role') == 'user' and m.get('content', '').strip():
            content = m['content'].strip()
            first_line = content.split('\n')[0]
            return re.sub(r'[<>:"/\\|?*]', '', first_line)[:40]
    return UNKNOWN_CHAT


def format_messages(messages):
    """메시지를 마크다운 대화록으로 변환 (툴 출력 제외, 연속 assistant 병합)"""
    lines = []
    assistant_buffer = []

    for m in messages:
        role = m.get('role', '')
        content = (m.get('content') or '').strip()
        ts = m.get('timestamp', 0)

        if role == 'tool':
            continue  # raw tool output 은닉

        if role == 'assistant':
            if content:
                assistant_buffer.append(content)
            continue

        # 플러시 assistant 버퍼
        if assistant_buffer:
            combined = '\n\n'.join(assistant_buffer)
            lines.append(f"### 🤖\n\n{combined}\n")
            assistant_buffer = []

        if role == 'user' and content:
            lines.append(f"### 👤\n\n{content}\n")

    # 마지막 assistant 버퍼 플러시
    if assistant_buffer:
        combined = '\n\n'.join(assistant_buffer)
        lines.append(f"### 🤖\n\n{combined}\n")

    return '\n---\n'.join(lines) if lines else '*(대화 내용 없음)*'


def process_session(conn, tracked, sid):
    """단일 세션을 읽어 Obsidian에 저장. 이미 저장된 세션이면 None 반환."""
    if sid in tracked and not '--force' in sys.argv:
        return None

    cur = conn.cursor()
    cur.execute("""
        SELECT s.source, s.started_at, s.ended_at, s.message_count,
               s.model, s.title
        FROM sessions s
        WHERE s.id = ?
    """, (sid,))
    row = cur.fetchone()
    if not row:
        cur.close()
        return None
    cur.close()

    # 메시지 조회
    cur2 = conn.cursor()
    cur2.execute("""
        SELECT role, content, timestamp
        FROM messages
        WHERE session_id = ?
        ORDER BY timestamp
    """, (sid,))
    msgs_raw = cur2.fetchall()
    cur2.close()

    if not msgs_raw:
        return None

    messages = [
        {'role': r['role'], 'content': r['content'], 'timestamp': r['timestamp']}
        for r in msgs_raw
    ]

    username = get_username(messages)
    if username == UNKNOWN_CHAT:
        return None

    model = row['model'] or 'unknown'

    try:
        dt = datetime.fromtimestamp(row['started_at'])
        date_str = dt.strftime('%Y-%m-%d')
    except:
        date_str = 'unknown'

    safe_name = re.sub(r'[<>:"/\\|?*]', '', username)[:30]
    filename = f"{date_str} {safe_name}.md"
    filepath = os.path.join(OBSIDIAN_DIR, filename)

    counter = 1
    while os.path.exists(filepath):
        counter += 1
        base = filename.replace('.md', '')
        filepath = os.path.join(OBSIDIAN_DIR, f"{base} ({counter}).md")

    body = format_messages(messages)

    content = f"""---
date: {date_str}
platform: telegram
model: {model}
session: {sid}
messages: {len(messages)}
tags: [chat-history, telegram]
---

# {username}

> **날짜**: {date_str} \
> **플랫폼**: telegram \
> **모델**: {model} \
> **메시지**: {len(messages)}개

---

{body}
"""

    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(content)

    return {'file': filename, 'date': date_str, 'messages': len(messages)}


def main():
    tracked = load_tracker()
    if '--force' in sys.argv:
        tracked = {}

    if not os.path.exists(STATE_DB):
        print(f"❌ state.db 없음: {STATE_DB}")
        sys.exit(1)

    conn = sqlite3.connect(STATE_DB)
    conn.row_factory = sqlite3.Row
    saved = 0

    try:
        cur = conn.cursor()
        cur.execute("""
            SELECT id FROM sessions
            WHERE source = 'telegram'
            ORDER BY started_at DESC
        """)

        for row in cur.fetchall():
            result = process_session(conn, tracked, row['id'])
            if result:
                tracked[row['id']] = result
                saved += 1
                print(f"✅ 저장: {result['file']} ({result['messages']}개 메시지)")

        cur.close()
    finally:
        conn.close()

    save_tracker(tracked)
    total = len(tracked)
    if saved > 0:
        print(f"📊 총 {total}개 세션 추적 중 (이번에 {saved}개 신규)")
    else:
        print(f"📊 총 {total}개 세션 추적 중 (신규 없음)")


if __name__ == '__main__':
    main()

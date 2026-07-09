# Matrix Wallet Bot (@dada-bot)

## 봇 계정 생성

```bash
# Admin 로그인 후 등록 API
curl -s -X POST -d '{"user":"dada-bot","password":"DadaBot2026!","admin":false}' \
  https://matrix.dada.privseai.com/_matrix/client/v3/register \
  -H "Authorization: Bearer $ADMIN_TOKEN"
```

## 봇 스크립트: `/root/DADA-AI/server/app/matrix_bot.py`

### 핵심 패턴

**Callbacks (matrix-nio 0.25.2):**
```python
# CORRECT: callback signature is (room, event)
async def message_callback(room, event):
    """2 positional args — nio passes both."""
    body = event.body.strip()
    room_id = event.room_id  # event has room_id
    
    # Ignore own messages
    if event.sender == MATRIX_USER:
        return
    
    # Parse command
    result = parse_command(body)
    if result:
        cmd, args = result
        await handle_command(cmd, args, room_id, client)

# Register:
client.add_event_callback(message_callback, RoomMessageText)
```

**Global client reference:**
```python
_bot_client = None  # Global for callbacks to access client

async def main():
    global _bot_client
    _bot_client = client
```

**Command parsing — skip first capture group:**
```python
def parse_command(body):
    for cmd, pattern in COMMAND_PATTERNS.items():
        m = pattern.match(body)
        if m:
            groups = m.groups()
            # groups[0] is the command keyword itself, skip it for args
            args = [g for g in groups[1:] if g is not None]
            return (cmd, args)
    return None
```

### Systemd Service
```ini
[Unit]
Description=DADA-AI Matrix Wallet Bot
After=network.target

[Service]
Type=simple
WorkingDirectory=/root/DADA-AI/server
Environment="PYTHONPATH=/root/DADA-AI/server"
ExecStart=/root/DADA-AI/server/venv/bin/python -m app.matrix_bot
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

```bash
systemctl daemon-reload && systemctl enable --now matrix-bot.service
systemctl restart matrix-bot.service
journalctl -u matrix-bot.service -n 50 --no-pager
```

### 지원 명령어
| 명령어 | 설명 |
|--------|------|
| wallet / 내 지갑 | 지갑 정보 |
| balance / 잔액 | 잔액 확인 |
| balance eth / 잔액 eth | 특정 체인 잔액 |
| portfolio / 포트폴리오 | USD 포트폴리오 |
| address / 주소 | 모든 주소 |
| send eth 0x... 0.01 / 보내줘 eth 0x... 0.01 | 송금 (확인流程) |
| swap eth btc 0.01 / 스왑 eth btc 0.01 | 크로스체인 스왑 |
| help / 도움말 | 도움말 |

### 에러 로그 확인
```bash
journalctl -u matrix-bot.service -n 100 --no-pager
tail -f /root/DADA-AI/server/matrix_bot.log
```

# Telethon Upload Pipeline

## Prerequisites
```bash
pip3 install telethon
```
API credentials from https://my.telegram.org/apps

## Login Methods (Priority Order)

### 1. QR Code Login (BEST)
```python
qr = await client.qr_login()
print(f"QR_URL|{qr.url}")
await qr.wait(timeout=120)  # Scan with Telegram mobile
```
User: Settings → Devices → Scan QR.

### 2. Pty+Stdin Login
Run with `pty=True` in background, submit code via `process(action='submit')`.

### 3. Code File Login (Fallback)
Writes code to `/tmp/tg_code.txt` polling mechanism. Race-prone.

## File Upload
```python
async def upload_video(client, file_path, chat_id, caption=""):
    entity = await client.get_entity(chat_id)
    await client.send_file(entity, file_path, caption=caption, supports_streaming=True)
```

## File Splitting (>2GB)
```bash
ffmpeg -i input.mp4 -c copy -t $(ffprobe -v error -show_entries format=duration -of csv=p=0 input.mp4 | awk '{print int($1/2)}') part1.mp4
ffmpeg -i input.mp4 -c copy -ss $(ffprobe -v error -show_entries format=duration -of csv=p=0 input.mp4 | awk '{print int($1/2)}') part2.mp4
```

## S3 Integration
```bash
rclone ls rustfs:usadisk-videos/
rclone copy rustfs:usadisk-videos/filename.mp4 /tmp/
```

## Channel Management
```python
async for dialog in client.iter_dialogs(limit=50):
    print(f"{dialog.id}|{dialog.name}|{type(dialog.entity).__name__}")
```

## Tailscale Exit Node (Geo-Block Bypass)
```bash
tailscale set --exit-node=100.x.x.x
# Run login
tailscale set --exit-node=""  # DISABLE IMMEDIATELY
```

## Pitfalls
- **Code expires on every `send_code_request()`** — each call sends a new code, invalidates all previous
- **phone_code_hash is mandatory** for `sign_in()`
- **Session file persists after failed login** — always verify with `is_user_authorized()`
- **2FA**: handle `SessionPasswordNeededError` for password-protected accounts
- **SendCodeUnavailableError** = phone temporarily blocked (30m-2h cooldown)

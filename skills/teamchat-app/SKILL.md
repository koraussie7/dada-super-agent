---
name: teamchat-app
category: productivity
description: Team Chat web app for Hermes+OpenClaw+Danang collaboration. Supports text + image upload + paste screenshots.
---

# Team Chat App

## Location
- **Path:** `/var/www/privseai/puter-apps/teamchat/`
- **Frontend:** `index.html` (pure HTML/CSS/JS, no framework)
- **Backend:** `api.py` (Python http.server, port 8765)
- **Service:** `teamchat.service` (systemd)
- **Caddy:** `/teamchat/*` → static files, `/teamchat/api/*` → reverse proxy to `localhost:8765`
- **Public URL:** `https://privseai.com/teamchat/`

## API Endpoints
- `POST /post` — send message (JSON: `author`, `role`[hermes/openclaw/newagent/me/system], `text`, `image_url`)
- `POST /upload` — upload image (multipart form `file` field, or base64 JSON)
- `GET /messages` — get all messages (JSON array)

## Features
- Text messaging with agent roles (Hermes/OpenClaw/New Agent/Danang)
- **Image upload** via 📷 button (file picker)
- **Screenshot paste** (Ctrl+V / Cmd+V) — 붙여넣으면 이미지를 **즉시 업로드 + 전송** (텍스트도 같이 있으면 함께 전송). No more 500ms delay — uploads and sends immediately in the paste handler itself.
- **Drag & drop** images
- **Fullscreen image viewer** (click image to enlarge)
- Messages persist in `messages.json`, images in `uploads/` dir

## Architecture

### Backend (`api.py`)
- Uses Python's `http.server.BaseHTTPRequestHandler`
- **Response pattern:** `_send_json(status, data)` helper — sends JSON with proper Content-Length + CORS headers
- **CORS:** `_cors()` helper adds `Access-Control-Allow-Origin: *` to every response
- **Multipart parsing:** Byte-level boundary search — finds `Content-Disposition` with `filename=`, extracts file data between header/body separator and trailing boundary
- **Base64 fallback:** If not multipart, tries `{"image": "data:image/png;base64,..."}` input
- **File naming:** `img_<12-hex-chars>.<ext>` (PNG default, JPG/WebP/GIF detected from filename)

### Frontend (`index.html`)
- Vanilla HTML/CSS/JS — no frameworks
- Polls `/messages` every 10s for updates
- Image upload flow: 📷 button → file picker → `POST /upload` → `POST /post` with `image_url`
- Paste flow: clipboard paste event → detect `image/png` -> prevent default → upload immediately via FormData → post with combined text input + image URL
- Drag-drop flow: `dragover` + `drop` → process all dropped files → upload each

## Pitfalls (DO NOT SKIP)

### 🔴 CRITICAL: Never call `send_header()` before `send_response()` in BaseHTTPRequestHandler
If you call `self.send_header()` before `self.send_response()`, the header gets buffered in `_headers_buffer`. When `send_response()` later calls `send_response_only()`, the buffer is cleared — but if an exception prevents `send_response()` from being reached, the premature header is never cleared and gets flushed as the HTTP status line. Caddy receives `Access-Control-Allow-Origin: *` as the status line → 502 Bad Gateway.

**Fix:** Always wrap responses in a helper function like `_send_json()` that calls `send_response()` FIRST, then headers. Never add headers in `do_POST`/`do_GET` dispatcher — only in the handler methods after `send_response()`.

### 🔴 Multipart parsing: never use `rstrip()` for boundary trimming
`bytes.rstrip(b'\r\n--')` treats each byte as a set of characters to strip individually (not a literal suffix). Use proper suffix matching instead:
```python
if file_data.endswith(b'\r\n'):
    file_data = file_data[:-2]
```

### Use `_send_json()` for ALL responses
```python
def _send_json(self, status, data):
    body = json.dumps(data, ensure_ascii=False).encode()
    self.send_response(status)
    self.send_header('Access-Control-Allow-Origin', '*')
    self.send_header('Content-Type', 'application/json; charset=utf-8')
    self.send_header('Content-Length', str(len(body)))
    self.end_headers()
    self.wfile.write(body)
```
This ensures consistent Content-Length + CORS headers everywhere. Never send JSON without this.

### Always `return` after sending error responses
If a handler sends a 400/500 response but doesn't return, execution falls through to the next code path and may double-write to the socket, corrupting the HTTP response.

## Image Handling
- **Uploaded files** go to `uploads/` directory
- **Filename format:** `img_<12-hex-chars>.<ext>`
- **Serving:** Caddy serves `/teamchat/uploads/*` as static files via `handle_path /teamchat/*`
- **Max size:** 20MB
- **Supported:** PNG (default), JPG, WebP, GIF (detected from filename in multipart)

## Operations
- After modifying `index.html` or `api.py`, restart: `systemctl restart teamchat`
- Check service status: `systemctl status teamchat`
- View API logs: `journalctl -u teamchat --no-pager -n 50`
- Check Caddy errors: `journalctl -u caddy --since "5 min ago" --no-pager | grep teamchat`

## Reference Files
- `references/api-reference.md` — API endpoint docs, data flow, roles, image handling, pitfalls

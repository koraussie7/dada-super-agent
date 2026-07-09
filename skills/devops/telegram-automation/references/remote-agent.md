# Telegram Remote Agent Pattern

Build lightweight remote agents controlled via Telegram bots for cross-platform file sync, shell execution, and machine management.

## Architecture
```
Target Machine (Windows/Linux/macOS) ↔ Telegram Bot API (commands) ↔ Controller (server via HTTP)
```

## Components

### Server Receiver (`receiver.py`)
Runs on the controller machine. Python HTTP server with:
- `POST /upload` — HMAC-signed file upload
- `GET /list` — File inventory
- `GET /health` — Status check

### Client Agent (`agent.py`)
Runs on the target machine. Telegram bot listening for admin commands:
- **Sync**: Walk directory, upload each file via HTTP POST
- **Shell**: Execute arbitrary commands
- **File ops**: ls, cd, download
- **Status**: System info, vault path

### Setup Wizard (`setup.bat`)
Windows batch script that installs Python deps, prompts for Bot Token + Server IP.

## File Transfer (HMAC-Signed)
```
POST /upload
Headers: X-Sync-Signature: sha256_hmac(body, SYNC_SECRET)
Body: {"path": "notes/daily.md", "content": "<base64>"}
```

## Security
- HMAC auth prevents unauthorized uploads
- Admin ID check prevents non-admin control
- File path validation prevents directory traversal
- Telegram encryption for messages in transit

## Pitfalls
- PM2 + Python bot needs `if __name__ == "__main__"` block for async entry point
- `server.py` shadows `server/` directory — rename or adjust sys.path
- Windows path separators: normalize to `/` when sending paths
- Telegram file size limit (~50MB): use HTTP for large files

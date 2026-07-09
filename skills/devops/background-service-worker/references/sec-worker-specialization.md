# SecWorker: Security & Code Review Worker Specialization

## Overview

SecWorker is a specialized background worker for continuous server security scanning and automated Flutter/Dart code review. It extends the base `background-service-worker` pattern.

## What It Monitors

### Server Security (every 10 min)
| Check | What It Finds |
|-------|--------------|
| Open Ports | Lists all listening ports, flags unknown ports >1024 |
| File Permissions | World-readable `.env` files, weak SSH key perms, world-writable scripts |
| Failed Logins | Counts SSH failed password attempts in last 24h via journalctl |
| Docker Exposure | Checks for publicly exposed container ports |
| Disk Security | Flags mounts over 85% usage |

### Code Review (every 15 min)
| Check | What It Finds |
|-------|--------------|
| Hardcoded Secrets | API keys, tokens, passwords in Dart code |
| Debug Prints | `print()` statements left in production code |
| Deprecated Widgets | `FlatButton`, `RaisedButton`, `OutlineButton` |
| Empty Catches | `catch(e){}` blocks that swallow errors |
| Large Files | Files over 500 lines needing refactoring |
| Hardcoded Strings | Non-localized Korean/English string literals |
| .env in Git | `.env` files tracked in version control |

### Auto-Fix (every 30 min)
| Fix | What It Does |
|-----|-------------|
| Remove debug prints | Deletes `print(...)` lines from all `.dart` files |
| Add .env to gitignore | Ensures `.env` patterns are in `.gitignore` |

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/status` | GET | Full worker status JSON |
| `/health` | GET | Simple health check |
| `/scan` | GET | Trigger on-demand security scan |
| `/review` | GET | Trigger on-demand code review |
| `/task/scan` | POST | Run security scan |
| `/task/review` | POST | Run code review |
| `/task/fix` | POST | Apply auto-fixes |

Port: **9878**

## Known Ports Reference

The worker tracks known ports to avoid false positives:

```
22=SSH, 53=DNS, 80=HTTP, 111=RPC, 443=HTTPS,
3000=Storefront, 3001=Admin, 3306=MySQL, 5432=PostgreSQL,
5572=Rclone, 5573=Obsidian, 5984=CouchDB, 8000=FastAPI,
8080=LocalAI, 8081=Alt HTTP, 8501=Upload, 8502=Importer,
4100=Puter, 9876=OmniWorkerAPI, 9877=UIWorkerAPI, 9878=SecWorkerAPI,
18789=OpenClaw, 2049=NFS
```

Ports ≤1024 are system ports and not flagged as unknown even if not in this list.

## Dashboard Panel

The dashboard card shows:
- **Left**: Service status, uptime, version
- **Mid-Left**: Server security score %, open ports count, perm issues, failed logins
- **Mid-Right**: Code review score %, files scanned, critical/warning counts
- **Right**: Tasks done, auto-fixes applied, current task

Design warnings box appears when issues are found (yellow background).

## Implementation Details

### Scoring
- Security starts at 100, deducts per issue type
- Code review starts at 100, deducts per issue category
- Scores can go below 0 if many issues exist (shows as 0 on dashboard)

### Signal Handling
Graceful shutdown via SIGINT/SIGTERM:
```python
def handle_signal(sig, frame):
    state.running = False
    write_status()  # Save final state before exit
    sys.exit(0)
```

### Logging
Logs to both file and stdout:
- File: `/var/log/sec-worker/worker.log`
- Service: `/var/log/sec-worker/service.log`

## Pitfalls (Specific to SecWorker)

- **Security score goes negative** when many unknown ports are detected >1024. This is by design — the score reflects raw issue count. The dashboard renders negative scores as 0.
- **Scanning 112 dart files** takes ~50ms. The regex-based scanning is fast but may miss dynamically constructed patterns.
- **`systemctl` not available in Hermes terminal** — the Hermes agent's subprocess shell may lack `systemctl` in PATH or run in a container. Use `execute_code` with `subprocess.run(["systemctl", "restart", "sec-worker"])` as a workaround.
- **`mkdir -p /var/log/<name>` required before systemd start** — otherwise systemd fails with exit code 209/STDOUT because the log directory doesn't exist.

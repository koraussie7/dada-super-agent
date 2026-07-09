# Data-to-Content Pipeline — Absorbed Content

The `data-to-content-pipeline` skill was absorbed into this umbrella.

## Unique content absorbed

### Web App Generation (gen_html.py)
- Reads SQLite DB → outputs single self-contained HTML file
- Embeds all data as JSON in a `DATA` JS variable
- **CRITICAL**: declare DATA with `let` not `const` — `const` prevents reassignment

### MySQL Docker Query Pattern
```python
DB_CMD = ["docker", "exec", "loops-db", "mysql", "-u", "USER", "-pPASS", "DATABASE", "--batch", "--raw", "-e"]
def query(sql):
    result = subprocess.run(DB_CMD + [sql], capture_output=True, text=True, timeout=15)
    lines = result.stdout.strip().split('\n')
    headers = lines[0].split('\t')
    return [dict(zip(headers, line.split('\t'))) for line in lines[1:]]
```

### Static HTML Gallery from MySQL
Python script queries DB → generates self-contained HTML → Caddy serves via `file_server`. Refreshed by cron every 30 min.

**System cron vs Hermes cron decision guide:**
| Scenario | Use |
|----------|-----|
| Raw Python script (no LLM) | System cron (`crontab -e`) |
| Script needs LLM reasoning | Hermes cron (`cronjob tool`) |
| Output should be delivered as chat | Hermes cron with `deliver=origin` |
| Silent write to disk | System cron or Hermes cron with `deliver=local` |

### CSS Grid for Video Cards
```css
.video-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(260px, 1fr)); gap: 16px; }
.video-card { border-radius: 12px; overflow: hidden; background: #1a1a1a; }
.video-thumb { aspect-ratio: 9/16; background: #2a2a2a; }
```

### PIL Emoji Rendering
PIL `ImageFont.truetype()` does NOT render Unicode emoji. Use text alternatives (★ instead of ⭐).

### ffmpeg Concat Quirk
The LAST frame needs TWO entries in the concat file — one with duration, one without.

### Dailymotion Scope Issue
Must call `set_grant_type()` twice — first with `upload_videos` for upload, then re-auth with `manage_videos` for metadata.

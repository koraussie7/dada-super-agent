# Time-Windowed Cron Pattern

Run a cron job at high frequency (e.g. `every 1m`) but only execute the body during
a specific time window — useful for broadcast-dependent media pipelines, office-hours
processing, or any task that should only run when relevant data is being produced.

## Pattern

The cron schedule stays simple (`every 1m`) — the time gate lives in the script:

```python
from datetime import datetime, timezone, timedelta

KST = timezone(timedelta(hours=9))

# Window: 19:50 ~ 02:59 KST (Korean broadcast end times)
START_H, START_M = 19, 50
END_H, END_M = 3, 0

def is_active_window() -> bool:
    now = datetime.now(KST)
    cur = now.hour * 60 + now.minute
    start = START_H * 60 + START_M
    end = END_H * 60 + END_M
    # Cross-midnight: active if after start OR before end
    return cur >= start or cur < end

def main():
    if not is_active_window():
        print(f"⏰ Outside active window ({datetime.now(KST).strftime('%H:%M')} KST)")
        return
    # ... real work ...

if __name__ == "__main__":
    main()
```

## Why Not Use Cron Schedule Directly?

| Approach | Problem |
|----------|---------|
| `every 1m` | Runs 24/7, wastes API calls during quiet hours |
| `0 20-23,0-2 * * *` | Complex, error-prone for cross-midnight ranges, can't handle KST offset easily |
| Script-gated `every 1m` | **Best** — cron runs every minute, script exits fast outside window |

## Days-of-Week Filtering

Combine time-window with weekday checks when dramas only air certain days:

```python
# Check if a drama airs today
WEEKDAY_AIRING = {0, 1, 2, 3, 4}  # Mon-Fri

def airs_today() -> bool:
    return datetime.now(KST).weekday() in WEEKDAY_AIRING
```

## Daemon Alternative (no cron)

For 7×24 monitoring that needs sub-minute responsiveness, use a foreground loop
instead of cron. Run as a background terminal process or systemd service:

```python
import time

while True:
    if is_active_window():
        check_and_download()
    time.sleep(60)
```

But cron is preferred — it's Hermes-native, survives restarts, and has
built-in logging / error reporting.

## Real-World Example

The daily drama download pipeline (`daily_drama_download.py`) uses this pattern:

- **Cron**: `every 1m` (no_agent=True, deliver=local)
- **Script gate**: 19:50~02:59 KST
- **Outside window**: logs single line and exits (no API call)
- **Inside window**: queries USADISK GraphQL, filters by yesterday/today, downloads

The `usadisk-tv-pipeline` skill has the full implementation.

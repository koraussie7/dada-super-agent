```python
#!/usr/bin/env python3
"""
USADISK → Dailymotion Upload Pipeline
Uploads downloaded Korean drama/episodes to Dailymotion
Supports 3-server IP rotation: 225 (main), 110, VPS3
"""
import asyncio
import json
import os
import sys
import time
import re
from pathlib import Path

sys.path.insert(0, str(Path("/root/ott-project").resolve()))

UPLOAD_STATE = os.path.expanduser("~/ott-project/data/dm_uploaded.json")
DOWNLOAD_DIR = os.path.expanduser("~/usadisk_downloads")

def load_upload_state():
    try:
        with open(UPLOAD_STATE, "r") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {"uploaded": [], "last_run": None, "today_count": 0, "today_date": time.strftime("%Y-%m-%d")}

def save_upload_state(state):
    Path(UPLOAD_STATE).parent.mkdir(parents=True, exist_ok=True)
    with open(UPLOAD_STATE, "w", encoding="utf-8") as f:
        json.dump(state, f, indent=2, ensure_ascii=False)
        f.write("\n")

def get_category(filename):
    """Determine if file is drama, entertainment, etc."""
    name = filename.lower()
    if "드라마" in name or "drama" in name:
        return "드라마"
    elif "예능" in name or any(x in name for x in ["런닝맨", "놀면", "1박2일", "라디오스타"]):
        return "예능"
    elif "뉴스" in name:
        return "뉴스"
    elif "시사" in name or "교양" in name:
        return "시사교양"
    elif "웹드라마" in name:
        return "웹드라마"
    return "기타"

# Full upload implementation at:
# /root/ott-project/usadisk_upload.py
```

For the full upload script implementation, see `/root/ott-project/usadisk_upload.py` on the 225 server.

## Architecture

```
USADISK 225 Server
  pipeline225.py → ~/usadisk_downloads/ (720p Korean TV)
       ↓
  usadisk_upload.py → Dailymotion API → ontvkorea.com
       ↓
  dm_uploaded.json (state tracking)
```

## Key Files
- `/root/ott-project/usadisk_upload.py` — Main upload script
- `/root/ott-project/data/dm_uploaded.json` — Upload state tracking
- `/root/ott-project/app/dailymotion.py` — DM API client
- `/root/ott-project/app/config.py` — DM credentials

## Rate Limit Handling
When Dailymotion returns 403 "upload_limit_exceeded", switch to the next account from the pool. Each free DM account allows ~35 uploads/day.

# Daily Drama Download Workflow

## Overview
GraphQL API (no auth) → detect new 720p+ episodes → Playwright browser download → /data/videos/

## Scripts

| Script | Path | Purpose |
|--------|------|---------|
| daily_drama_download.py | `/root/ott-project/` | Orchestrator: detects episodes + calls browser download |
| usadisk_browser_download.py | `/root/ott-project/` | Playwright-based downloader (kooz/1234 → aria2c) |

## Cron

`585a7625a90c` — every 1m (`every 120m` outdated — 현재는 매 1분), no_agent, local delivery

> ⚠️ **Browser download timeout trap:** Playwright browser download takes 30-600s. With `every 1m` cron, multiple browser processes can overlap. No lockfile mechanism exists yet — if the download consistently times out, switch to `every 5m` or add `flock -n /tmp/daily_drama.lock` wrapper.
```bash
cd /root/ott-project && source venv/bin/activate && python3 daily_drama_download.py 2>&1
```

## Manual Run
```bash
cd /root/ott-project && source venv/bin/activate && python3 daily_drama_download.py
```

## Single Episode Download
```bash
python3 /root/ott-project/usadisk_browser_download.py "KBS1.기쁜우리좋은날-45" /data/videos/KBS1_기쁜우리좋은날_E45_720p.mp4
```

## TARGET_DRAMAS
- 기쁜 우리 좋은 날 (KBS1)
- 붉은 진주 (KBS2)
- 첫 번째 남자 (MBC)
- 오늘도 매진했습니다 (SBS)
- 사랑을 처방해 드립니다 (KBS2)
- 멋진 신세계 (SBS)
- 아주르 스프링 (MBN)
- 허수아비 (ENA)
- 오십프로 (MBC)

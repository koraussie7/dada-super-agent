# DM (DailyMotion) Setup — buldak747 Channel

## Account
- **Channel**: buldak747 (ID: `x2zpwdc`)
- **Email**: buldak747@gmail.com
- **Password**: Interpia_3337
- **Videos**: 24 (before batch upload), 26,853 views
- **Secondary channel**: koraussie/ontv1 (ID: `x2zperu`, 3 videos)

## API Credentials (Current)
- **API Key**: `b130f5908701ed71bf96`
- **API Secret**: `a2dc857a67aa8e6c11cf1df2f013e55ade29bbf3`
- **Old API Key**: `218c6f92adb957144f34` / `e1f6924c62a84c25b3a9eae8f7b5da781595b71a` (ONT-사용자앱)

## Servers
- **225 server** (185.55.243.225): Main app server, USADISK download dir at ~/usadisk_downloads/
- **110 server** (185.55.240.110, SSH port 2222, pass Zu4rtnfsv): Video hosting, nginx on port 8082, serves /var/www/videos/ at http://185.55.240.110:8082/videos/

## Pipeline Files
- **Upload script**: `/root/.hermes/scripts/dm_uploader.py` (cron job, no_agent, every 30min)
- **Pipeline**: `/root/ott-project/pipeline_usadisk.py` (USADISK→DM full pipeline, --local flag for 110-local mode)
- **State tracking**: `~/ott-project/data/dm_uploaded.json`
- **OTA project DM client**: `/root/ott-project/app/dailymotion.py`
- **Config**: `/root/ott-project/app/config.py`

## SDK Patch Applied
- **File**: `/root/ott-project/venv/lib/python3.11/site-packages/dailymotion.py`
- **Fix**: In `get_access_token()` (around line 301-310), make `username` conditional instead of always reading `self._grant_info['username']`
- **Before**: `'username': self._grant_info['username']` (crashes on client_credentials)
- **After**: Only include `username` when grant_type is 'password' or when key exists

## Upload Stats (at time of writing)
- 70 pending MP4 files in ~/usadisk_downloads/ (67.4 GB total)
  - 29 drama, 20 entertainment, 20 news, 1 other
- DM rate limit: ~10/day — takes ~1 week to upload all
- Cron job runs every 30min, processes silently, notifies only on successful upload

## Successful Test Uploads
- `xabank2` (test, deleted)
- `xabao5e` — KBS1 장애인의날특집드라마 알라르간도
  - https://www.dailymotion.com/video/xabao5e

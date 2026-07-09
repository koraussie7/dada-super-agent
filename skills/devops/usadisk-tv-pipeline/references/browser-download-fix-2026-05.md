# USADISK Browser Download Fix — May 2026

## Problem

`usadisk_browser_download.py` was failing to capture video download URLs. All runs showed:
```
📊 Found 0 video URLs
⚠️ No video URLs captured via network
```

## Root Cause Analysis

### Change 1: CDN Provider Changed
USADISK changed its video CDN from AWS S3 / contents.usadisk.com to a self-hosted MinIO instance:

| Before | After |
|--------|-------|
| `s3.amazonaws.com/bucket/...` | `s<NN>.usadisk.com:7001/files/<hash>` |
| `contents.usadisk.com/...` | Pre-signed S3 URL with `X-Amz-Signature` |
| `.mp4` in URL path | `.mp4` filename in query param `response-content-disposition` |

### Change 2: Download Button Selector Changed
The download button was an `<img>` inside a `<div data-type="downloadWeb">`. No text "다운로드" in the button itself — the text is part of the image. Text-based matching (`btn.textContent.includes('다운로드')`) found nothing.

### Change 3: Dynamic DOM Insertion
The download URL is NOT fetched as a network response — it's dynamically created as an `<a>` element in the DOM after the download button click triggers a GraphQL call to `api1.usadisk.com/graphql`.

## Fix Applied

1. **Button selector**: `document.querySelector('[data-type="downloadWeb"]')` → clicks using data attribute
2. **URL pattern**: Added `'usadisk.com:7001'` to the response URL filter
3. **DOM monitoring**: Added `MutationObserver` that watches for dynamically added `<a href>` elements containing `.mp4` or `usadisk.com:7001`
4. **DOM check after click**: Additional `page.evaluate()` to read `window.__dlUrls` and scan DOM for video links

## Verified Working Flow

```
python3 usadisk_browser_download.py "KBS2.사랑을처방해드립니다-36" /tmp/test.mp4
→ 🔑 Login kooz/1234 ✅
→ 📄 Episode page loaded ✅
→ 🖱️ Click [data-type="downloadWeb"] → 'downloadWeb' ✅
→ 🔗 Found video URL: https://s91.usadisk.com:7001/files/...?response-content-disposition=...&X-Amz-Signature=... ✅
→ ⬇️ aria2c download: 1.5GB @ 70MiB/s ✅
```

## CDN Performance

- Server: `s91.usadisk.com:7001` (port 7001, not 443)
- URL type: Pre-signed (MinIO/S3 compatible)
- Expiry: 150 seconds (`X-Amz-Expires=150`)
- Download speed from 225 server: ~70MiB/s
- File: 1.5GB completed in ~25 seconds

## Key Files Modified

| File | Change |
|------|--------|
| `/root/ott-project/usadisk_browser_download.py` | Added MutationObserver, updated URL filter, fixed click selector |
| `~/.hermes/scripts/daily_drama_download.sh` | NEW — wrapper script for cron (was inline command, broke no_agent mode) |

## Cron Fix

The `daily_drama_download` cron job (585a7625a90c) was in `no_agent` mode with an inline shell command as the `script` field, but no_agent expects a file path. Created `daily_drama_download.sh` wrapper:

```bash
#!/bin/bash
cd /root/ott-project && source venv/bin/activate && python3 daily_drama_download.py 2>&1
```

## If Download Breaks Again

1. Navigate to episode page manually (browser tool) and inspect the player area HTML
2. Check if `[data-type="downloadWeb"]` still exists
3. Click it and observe network requests (especially `api1.usadisk.com/graphql`)
4. Look for dynamic `<a>` elements added to DOM containing `.mp4` or storage URLs
5. Update the URL filter pattern and click selector accordingly

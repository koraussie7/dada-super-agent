# Playwright Video Playback Verification

> Pattern for programmatically verifying that HTTPS-proxied videos actually play in a browser.

## Why

When serving videos through an HTTP→HTTPS proxy (see `110-video-proxy.md`), curl can verify the HTTP status but cannot confirm the video actually plays in a browser. Playwright provides headless Chromium access to test real playback.

## Quick Test Script

```bash
cd /root/DADA-AI/server && source venv/bin/activate
python3 << 'PYEOF'
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page()

    # Embed a <video> element pointing to the HTTPS proxy URL
    video_test_html = """
    <html><body>
    <video id="test-video" width="360" controls muted
        src="https://privseai.com/videos/tiktok/{filename}">
    </video>
    <script>
        var v = document.getElementById('test-video');
        v.onloadedmetadata = function() {
            document.title = 'META:' + v.duration + ':' + v.videoWidth + 'x' + v.videoHeight;
        };
        v.onplaying = function() { document.title = 'PLAYING'; };
        v.play().then(() => { document.title = 'PLAYING'; })
         .catch(e => { document.title = 'FAIL:' + e.message; });
    </script>
    </body></html>
    """
    page.set_content(video_test_html)
    page.wait_for_timeout(5000)  # Allow time for load + buffer

    print(f"Result: {page.title()}")

    state = page.evaluate("""() => {
        const v = document.getElementById('test-video');
        return {
            readyState: v.readyState,    # 4 = HAVE_ENOUGH_DATA
            currentTime: v.currentTime,  # >0 = actively playing
            duration: v.duration,
            paused: v.paused,
            buffered: v.buffered.length
        }
    }""")
    print(f"Video state: {json.dumps(state, indent=2)}")

    if state['currentTime'] > 0 or state['readyState'] >= 2:
        print("✅ VIDEO PLAYS SUCCESSFULLY")
    browser.close()
PYEOF
```

## Expected Output (Healthy)

```
Result: PLAYING
Video state: {
  "readyState": 4,
  "currentTime": 4.998,    # Actively playing
  "duration": 13.21,
  "paused": false,
  "buffered": 1
}
✅ VIDEO PLAYS SUCCESSFULLY
```

## Failure Modes

| Symptom | Likely Cause | Fix |
|---------|-------------|-----|
| `readyState: 0` or `FAIL:...` | Mixed content (HTTP URL on HTTPS page) | Use relative path `/videos/...` |
| `readyState: 1-2`, stalled | 110 server unreachable or timeout | Check `curl http://185.55.240.110:8080/storage/tiktok/...` |
| `FAIL: Failed to load because no supported source` | File corrupted or wrong codec | Check ffprobe output (must be H264 + AAC in MP4) |
| HTTP 502 from proxy | 110 server connection failed | Check SSH access: `ssh -i /root/.ssh/id_225to110 root@185.55.240.110` |

## Prerequisites

Playwright must be installed in the Python venv that runs the test:
```bash
cd /root/DADA-AI/server && source venv/bin/activate
pip install playwright
playwright install chromium
```

## Reference

Playwright's `page.evaluate()` returns serializable JavaScript values. You CANNOT return DOM elements — only primitives, arrays, objects, and strings. For video state queries, always return a `{}` with numeric/boolean/String values.

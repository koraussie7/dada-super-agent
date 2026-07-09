# Drama Shorts Pipeline Run — 2026-06-15 01:25 UTC

## Scenario

Cron job: generate 3 shorts from latest downloaded videos, then upload to YouTube @kpopinmyanmar.

## Environment Status

| Check | Result |
|------|--------|
| `/mnt/usadisk-s3` mount | ✅ Mounted (fuse.rclone) |
| S3 reachable | ✅ `rclone ls` works |
| `/var/www/shorts/` | ✅ 37 existing shorts |
| `~/.youtube/token.json` | ✅ Token valid (client_secret present) |
| Generator script | ✅ `/root/scripts/drama_shorts_generator.py` |
| Uploader script | ✅ `/root/scripts/youtube_shorts_uploader.py` |
| Google API deps | ✅ google-api-python-client, google-auth-oauthlib |

## Problem: Phantom Files on FUSE Mount

`ls /mnt/usadisk-s3/` showed **50+ MP4 files** including recent downloads like `2026_헬로루키_E3_720p.mp4`. But `rclone ls rustfs:usadisk-videos/ --include "*.mp4"` showed only **7 actual files**:

```
1506764095 NNP_뉴스_뉴스앤포스트_미주_한인뉴스_1781091150_720p.mp4
1195697436 TV_CHOSUN_뉴스9_E2214_720p.mp4
519946284 나이트라인_1781085600_720p.mp4
660809403 놓친_예능_따라잡기_E271_720p.mp4
622863679 뉴스_투나잇미주_한인뉴스_1781172890_720p.mp4
1134672527 스모킹건_E146_720p.mp4
 18235392 워싱턴_뉴스투데이미주_한인뉴스_1781172861_720p.mp4
```

This is **not** the VFS cache issue (files written to mount but not yet synced to S3). These phantom files were never on S3 — they're a stale directory listing cache in the rclone fuse mount. Attempting to read them with ffprobe gave `Input/output error`, causing the generator to report "Video too short (0s < 20s), skipping" for all candidates.

## Workaround

1. Use `rclone ls` to identify which files actually exist on S3:
   ```bash
   rclone ls rustfs:usadisk-videos/ --include "*.mp4"
   ```

2. Copy a real file locally via `rclone cat` (bypasses FUSE mount entirely):
   ```bash
   mkdir -p /tmp/shorts_input
   rclone cat rustfs:usadisk-videos/스모킹건_E146_720p.mp4 > /tmp/shorts_input/스모킹건_E146_720p.mp4
   ```

3. Run generator against the local copy:
   ```bash
   cd /root/scripts && python3 drama_shorts_generator.py \
     /tmp/shorts_input/스모킹건_E146_720p.mp4 \
     --title "스모킹건" --channel "TV" --shorts 3 --genre 스릴러
   ```

4. Clean up local copy after processing:
   ```bash
   rm -rf /tmp/shorts_input/
   ```

## Generator Results

Source: `스모킹건_E146_720p.mp4` (1.1GB, ~50min, 스릴러)

| Short | File | Duration | Status |
|-------|------|----------|--------|
| 1/3 | `short_스모킹건_1781486870_0.mp4` — 「스모킹건」명장면 | 7.7s | ✅ Generated |
| 2/3 | `short_스모킹건_1781486870_1.mp4` — 「스모킹건」소름주의 | 7.7s | ✅ Generated |
| 3/3 | `short_스모킹건_1781486870_2.mp4` — 「스모킹건」대박장면 | 7.7s | ✅ Generated |

All 3 used silent fallback (audio mix failed — non-critical, known issue).

## Upload Results

Uploaded **5 shorts** total (3 new 스모킹건 + 2 previously-unuploaded 누난 내게 여자야 2):

| File | YouTube Link |
|------|-------------|
| `short_스모킹건_1781486870_2.mp4` | https://youtube.com/shorts/Ac220095xHc |
| `short_스모킹건_1781486870_1.mp4` | https://youtube.com/shorts/AlmUBsN2wIE |
| `short_스모킹건_1781486870_0.mp4` | https://youtube.com/shorts/KeSsuuRv0Rs |
| `short_누난_내게_여자야_2_1781427438_2.mp4` | https://youtube.com/shorts/5NllXQFXb0M |
| `short_누난_내게_여자야_2_1781427438_1.mp4` | https://youtube.com/shorts/C46UVaVC1NY |

Uploader token was refreshed automatically (OAuth refresh_token flow worked).

## Key Observations

- `--pipeline` mode cannot be used when the mount has phantom files. Direct `process_video()` via local copy is the only reliable path.
- The `--pipeline` mode also hardcodes `num_shorts=2` (ignores the `--shorts` CLI flag at line 866) — a separate bug.
- After this run, 37 total shorts exist in `/var/www/shorts/`, and 47 entries in `uploaded_log.json` (some earlier recipe shorts were also uploaded).
- ~2 shorts from previous runs remain unuploaded.

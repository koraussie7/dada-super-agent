# Pipeline Execution: 2026-06-19

## Context

Scheduled cron run of drama shorts automation pipeline. Ran `drama_shorts_generator.py --pipeline --shorts 3` → `youtube_shorts_uploader.py --batch`.

## State at Execution Time

| Check | Status |
|-------|--------|
| S3 mount (`/mnt/usadisk-s3`) | ⚠️ Not a mountpoint — files on local `/dev/vda1` (disk 80% full: 184G/232G) |
| Shorts dir (`/var/www/shorts/`) | ✅ Exists with 56 shorts + gallery files |
| YouTube token (`~/.youtube/token.json`) | ✅ Valid, auto-refreshed on upload |

## Generator Results

**Videos processed** (3 newest by mtime): 취사병_전설이_되다_E12, KBS_뉴스_9, 뉴스_퍼레이드_E1547

| Source | Duration | Shorts | Audio Mix | Notes |
|--------|----------|--------|-----------|-------|
| 취사병_전설이_되다_E12_720p.mp4 | 3175s | 2 (7.7s each) | ❌ Failed → silent | Drama, all 5 clips extracted ok |
| KBS_뉴스_9_1781604000_720p.mp4 | 3492s | 2 (3.1s each) | ❌ Failed → silent | News, not drama — only 2 clips found |
| 뉴스_퍼레이드_E1547_720p.mp4 | 2890s | 2 (7.7s each) | ❌ Failed → silent | News, not drama — 5 clips each |

**Total generated**: 6 shorts (requested `--shorts 3`, but pipeline_mode() hardcodes 2 per video — see Pitfall #13)

### Genre Misclassification

Generator classified all 3 videos as `Genre: 드라마`. KBS_뉴스_9 and 뉴스_퍼레이드 are news programs, not dramas. The genre metadata comes from the USADISK download process and is not filtered by the generator. Impact:
- News videos have fewer dramatic/audio-peak scenes → fewer valid clips extracted (KBS: only 2 clips per short out of 5)
- Shorter shorts (3.1s vs target 7.7s)
- Narration text sounds nonsensical for news content ("드라마 팬들 사이에서 입소문 난 명장면")

**Pattern**: This happens regularly when news content is the newest in the S3 directory. No genre filtering exists in pipeline_mode() — it processes the 3 newest MP4s regardless.

### Audio Mix Failure (100% Rate in This Run)

All 6 shorts failed audio composition:
```
⚠️ Audio mix failed, using silent video as fallback
```

The BGM + narration audio + subtitles burn-in step consistently fails. Key observations:
- `🎙️ Narration audio ready` appeared before every short's mix step → edge-tts succeeded
- BGM file `/root/shorts_bgm.mp3` existed and was reported as ready
- The mix step uses a single ffmpeg filter complex combining `[bgm][nar]amix` + subtitles burn-in
- As of this date, **no pipeline-mode shorts have succeeded audio mixing in any recorded run**

The mix failure is NOT intermittent — it is deterministic in pipeline mode on this server. The standalone `--no-narration` path has not been tested recently enough to confirm whether BGM-only mixing works.

## Upload Results

| Metric | Value |
|--------|-------|
| Pending before batch | 10 shorts (5 from earlier runs + 5 new) |
| Batch limit | 5 per `--batch` call (Pitfall #11) |
| Uploaded this run | 5 shorts |
| Left pending | 5 shorts (4 old + 1 new: short_취사병_1781856937_0.mp4) |
| Token refresh | ✅ Auto-refreshed on upload start |
| Channel total | 62 videos |

**Upload batch order** (by mtime, newest first):
1. short_뉴스_1781857008_1.mp4 → https://youtube.com/shorts/AF5AnEZMyQw
2. short_뉴스_1781857008_0.mp4 → https://youtube.com/shorts/zrbC0zEjrGw
3. short_KBS_1781856982_1.mp4 → https://youtube.com/shorts/k53hU7KPJe4
4. short_KBS_1781856982_0.mp4 → https://youtube.com/shorts/WxxnFrG_cvU
5. short_취사병_1781856937_1.mp4 → https://youtube.com/shorts/6Amyl0l8vd4

## Recommendations

1. **Add genre filter** to pipeline_mode() — skip files whose title contains "뉴스", "KBS", "MBN" if they lack drama keywords, or check actual metadata
2. **Diagnose audio mix** — test standalone with reduced filter complex to isolate the failing component
3. **Check disk space** — /dev/vda1 at 80% (184G/232G); growing shorts directory may eventually cause ffmpeg temp file failures
4. **Consider double batch** — after first `--batch`, check pending count and run again if > 0

# Drama-Only Download + DM Upload Config

> User preference established 2026-06-12: only drama/webdrama content should be downloaded and uploaded to Dailymotion.

## Pipeline v3 Modification

In `/root/usadisk_pipeline_225_v3.py`:

1. **CATEGORY_SEARCHES** — keep only drama categories:
   ```python
   CATEGORY_SEARCHES = {
       "드라마": ["드라마"],
       "웹드라마": ["웹드라마"],
   }
   ```

2. **`categories` list** in `main()` — same two categories only.

3. **Effect:** The pipeline no longer searches/processes 예능, 뉴스, or 시사교양 episodes. These categories are skipped entirely (no download → no S3 upload → no DM upload).

## Drama-Only Script (unchanged)

`usadisk_drama_download.py` already targets only drama channels (tvN, KBS Joy, XtvN, 웹드라마) — no modification needed.

## Verification

```bash
grep "CATEGORY_SEARCHES" /root/usadisk_pipeline_225_v3.py -A 6
# Should show only 드라마 + 웹드라마
```

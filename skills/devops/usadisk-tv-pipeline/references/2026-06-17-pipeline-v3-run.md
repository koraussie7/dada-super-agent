# USADISK 225 Pipeline v3 Run — 2026-06-17

**Started:** 2026-06-17 00:26:26 UTC
**Script:** `/root/usadisk_pipeline_225_v3.py`
**Timeout:** 600s (terminal foreground) — killed before 시사교양 category

## Search Results (48h window: 2026-06-15 ~ 2026-06-17)

| Category | Found | New 720p | Processed |
|----------|:-----:|:--------:|:---------:|
| 드라마   | 50    | 2        | 2 ✅      |
| 예능     | 50    | 6        | 5 ✅      |
| 뉴스     | 50    | 37       | 5 ✅      |
| 시사교양 | 50    | 8        | 0 ❌ (timeout) |
| 웹드라마 | 50    | 0        | 0         |
| **Total**| **250**| **17**   | **12**    |

## Successfully Processed (9 → DM + S3)

1. **킬잇: 스타일 크리에이터 대전쟁 Ep.6** (tvN, 드라마) — 2188MB → [xag945q](https://www.dailymotion.com/video/xag945q)
2. **취사병 전설이 되다 Ep.12** (tvN, 드라마) — 1167MB → [xag94ey](https://www.dailymotion.com/video/xag94ey)
3. **나이트라인** (SBS, 예능) — 507MB → [xag94hm](https://www.dailymotion.com/video/xag94hm)
4. **동상이몽 2 - 너는 내 운명 Ep.443** (SBS, 예능) — 1871MB → [xag94pi](https://www.dailymotion.com/video/xag94pi)
5. **셀럽병사의 비밀 Ep.61** (KBS2, 예능) — 1345MB → [xag9506](https://www.dailymotion.com/video/xag9506)
6. **법륜로드: 스님과 손님 Ep.5** (SBS, 예능) — 1841MB → [xag955m](https://www.dailymotion.com/video/xag955m)
7. **SBS 8 뉴스** (SBS, 뉴스) — 1222MB → [xag958q](https://www.dailymotion.com/video/xag958q)
8. **TV CHOSUN 뉴스9 Ep.2218** (TV CHOSUN, 뉴스) — 1138MB → [xag95c2](https://www.dailymotion.com/video/xag95c2)
9. **MBN 뉴스와이드 Ep.1712** (MBN, 뉴스) — 1979MB → [xag95kq](https://www.dailymotion.com/video/xag95kq)

## Issues

### 1. State file corruption (truncated JSON)
The pipeline state at `~/ott-project/data/pipeline225_state.json` was left truncated when the 600s timeout killed the process mid-`save_state()`. The file ended at `s3://usadi` — an incomplete S3 path string in the last entry. **Fix applied:** appended proper JSON closing (`\n  }\n}\n`).

### 2. 시사교양 category unprocessed (8 items)
600s timeout hit while still working on 뉴스 (37 candidates, 5 processed). 시사교양's 8 new 720p episodes were never reached. These will be picked up by the next cron run.

### 3. Local files not auto-deleted
Despite the docstring claiming "Deletes local file after successful upload", all 9 video files remain in both `/mnt/usadisk-s3/` (download dir) and `/data/universe-videos/` (serving dir). Total ~14GB. Disk at 84% (193G/232G).

## Disk Usage
- `/` — 84% (193G / 232G)
- All filesystem on single `/dev/vda1` partition

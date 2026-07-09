# USADISK Download Pipeline

Download Korean TV content (드라마/예능/뉴스/시사교양) from USADISK webhard service via GraphQL API. Used as the input side of the Dailymotion publishing pipeline.

## Architecture

```
USADISK GraphQL API → pipeline225.py → ~/usadisk_downloads/*.mp4
                                          │
                                          ▼
                                  Dailymotion upload (via youtube-publishing skill)
```

## Setup

### API Token
- JWT token stored in `~/.usadisk_api_token.json`
- Login via `usadisk-api-dl.py` (uses email/password)
- Token has resolution limit (e.g., 720p for basic member)

### State File
- `~/ott-project/data/pipeline225_state.json`
- Tracks processed episodes by ID to avoid re-downloads
- Structure: `{processed: {episode_id: {program, file, status, timestamp}}, stats: {runs, downloaded, errors}, last_run}`

### Download Directory
- `~/usadisk_downloads/` — unsorted flat directory
- Filename format: `ProgramName_EpisodeNum_720p.mp4` or `ProgramName_timestamp_720p.mp4`

## Category Searches

The pipeline searches USADISK by keyword per category:

| Category | Keyword | Default Limit |
|----------|---------|:-------------:|
| 드라마 (Drama) | `드라마` | 30 |
| 예능 (Variety) | `예능` | 30 |
| 뉴스 (News) | `뉴스` | 30 |
| 시사교양 (Current Affairs) | `시사` | 30 |
| 웹드라마 (Web Drama) | `웹드라마` | 30 |

## Pipeline Script

Main script: `/root/ott-project/pipeline225.py`

Key steps:
1. Load JWT token from file
2. For each category, search episodes (releasedAt DESC)
3. Skip if `ep_id` already in `processed` state
4. Find 720p resolution file from episode's files
5. Get download URL via `purchaseItem` GraphQL mutation
6. Download with progress bar (requests stream)
7. Update state file

### Date-filtered variant
- `/root/usadisk_pipeline_225_v2.py` — limits to last 48h, max 5 per category

## Cron Schedule

- Auto-pipeline runs every ~30 minutes (cron job for 225 server)
- Only downloads content not yet in state file
- Cron ID: `cron_688f721876df_20260527_...`

## Pitfalls

1. **Duplicate files**: Same content can appear under different filenames (e.g., `KBSJOY_연애의참견시즌3THE드라마_44_E44_720p.mp4` vs `연애의_참견_시즌3_THE_드라마_E44_720p.mp4` — same file, different name). Dedup by size+first 4KB content signature.
2. **720p only**: Basic accounts are limited to 720p. Files tagged with other resolutions (480p, 1080p) are skipped.
3. **GraphQL endpoint**: Uses `api1.usadisk.com/graphql` with operationName + variables pattern.
4. **Download auth**: JWT must be in Authorization header. The download URL from `purchaseItem` also requires a specific User-Agent string.
5. **State growth**: State file grows unbounded (~2000+ entries). Consider archiving old entries past 90 days.

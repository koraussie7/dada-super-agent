# Torrent-Based Drama Download Pipeline

## Overview

The torrent drama pipeline (`drama_torrent_pipeline.py`) is a separate mechanism from the USADISK GraphQL API pipeline. It uses **EZTV API + aria2c** to search and download Korean drama torrents.

## Script Location

`/root/scripts/drama_torrent_pipeline.py`

## Storage Paths (all S3)

| Path | Purpose |
|------|---------|
| `/mnt/usadisk-s3/dramas/torrents/` | Torrent/magnet files |
| `/mnt/usadisk-s3/dramas/downloads/` | Downloaded drama video files |

*Changed 2026-06-16: All drama torrent downloads now save directly to S3 mount. Old local paths (`/data/drama_torrent_downloads`, `/root/drama_torrents`) are deprecated.*

## Usage

```bash
# Search drama on EZTV
python3 /root/scripts/drama_torrent_pipeline.py --search "queen of tears"

# Search + download best result
python3 /root/scripts/drama_torrent_pipeline.py --download "queen of tears"

# Download specific magnet link
python3 /root/scripts/drama_torrent_pipeline.py --magnet "magnet:?xt=urn:btih:..."

# Show popular drama list
python3 /root/scripts/drama_torrent_pipeline.py --popular

# Process all downloaded files
python3 /root/scripts/drama_torrent_pipeline.py --process-all
```

## How It Works

1. **Search**: Queries EZTV API (`eztvx.to/api/get-torrents?search=...`) for drama torrents
2. **Select**: Picks the best-seeded result
3. **Download**: Uses `aria2c` (pre-installed) with `--seed-time=0` (no seeding) and `--continue=true` (resumable)
4. **Store**: Saves to S3 mount at `/mnt/usadisk-s3/dramas/downloads/<drama_name>/`
5. **State**: Tracks downloaded files in `/root/.drama_torrent_state.json`

## Known Issues

- **EZTV API may be slow or down**: The EZTV API endpoint (`eztvx.to`) can be unreliable. Fall back to Nyaa.si or direct magnet links.
- **aria2c timeout on large files**: 2h timeout (7200s). For very large multi-episode packs, the download may timeout. Use `--magnet` mode for manual retry.
- **No automatic shorts generation**: The torrent pipeline only downloads. For shorts generation from downloaded drama videos, use `drama_shorts_generator.py --pipeline` separately.
- **Disk space**: S3 mount has unlimited space but local disk is 99% full. All downloads go directly to S3 — no local staging.

## EZTV API Response Format

```json
{
  "torrents": [
    {
      "title": "Drama.Name.S01E01.1080p.WEB.x264",
      "magnet_url": "magnet:?...",
      "seeds": 42,
      "size_bytes": 1073741824,
      "season": "1",
      "episode": "1"
    }
  ]
}
```

## Related Scripts

| Script | Purpose |
|--------|---------|
| `/root/scripts/drama_torrent_pipeline.py` | Search + download torrents |
| `/root/scripts/drama_shorts_generator.py` | Generate shorts from downloaded videos |

## June 2026 Drama Torrent Availability

| Drama | Nyaa | EZTV | Notes |
|-------|------|------|-------|
| Pavane (2026) | ✅ 2.4 GiB | ? | Netflix WEB-DL, magnet available |
| Humint (2026) | ✅ | ? | WEBRip |
| Doctor on the Edge | ❌ | ? | Premiered June 1 |
| Agent Kim Reactivated | ❌ | ? | Premieres June 16 |
| Notes from the Last Row | ❌ | ? | Premieres June 9 |
| See You at Work Tomorrow! | ❌ | ? | Premieres June 2 |
| Teach You a Lesson | ❌ | ? | Premieres June |

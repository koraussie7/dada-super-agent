# tikwm.com API Reference

## Search Endpoint

```
POST https://www.tikwm.com/api/feed/search
Content-Type: application/x-www-form-urlencoded
```

### Params
| Param | Type | Description |
|-------|------|-------------|
| `keywords` | string | Search query (hashtag, phrase) |
| `count` | int | Results per page (max ~30) |
| `cursor` | int | Pagination cursor (0 = first page) |

### Response Structure
```json
{
  "code": 0,
  "msg": "success",
  "data": {
    "videos": [
      {
        "video_id": "7640120725193493792",
        "region": "KR",
        "title": "#kpop #fyp",
        "cover": "https://...",
        "origin_cover": "https://...",
        "duration": 15,
        "play": "https://...",           // video URL (may be watermarked from search)
        "wmplay": "https://...",         // watermark video URL
        "size": 26568704,                // file size in bytes
        "wm_size": 27197440,
        "music": "https://...",
        "music_info": {
          "id": "...",
          "title": "...",
          "author": "..."
        },
        "play_count": 123456,
        "digg_count": 21133,             // likes
        "comment_count": 456,
        "share_count": 789,
        "download_count": 123,
        "create_time": 1715912345,
        "author": {
          "id": "...",
          "unique_id": "username",
          "nickname": "Display Name",
          "avatar": "https://..."
        },
        "images": []                     // for image posts (slideshows)
      }
    ],
    "cursor": 10,
    "hasMore": true
  }
}
```

## Download Endpoint

```
POST https://www.tikwm.com/api/
Content-Type: application/x-www-form-urlencoded
```

### Params
| Param | Type | Description |
|-------|------|-------------|
| `url` | string | Full TikTok video URL (e.g. `https://www.tiktok.com/@kpop/video/7640120725193493792`) |
| `hd` | int | 1 for HD, 0 for standard |

### Response Structure
```json
{
  "code": 0,
  "msg": "success",
  "data": {
    "play": "https://...",               // no watermark video URL (preferred)
    "wmplay": "https://...",             // with watermark video URL (fallback)
    "hdplay": "https://...",             // HD version if available
    "size": 26568704,
    "wm_size": 27197440,
    "hd_size": 32123456,
    "title": "...",
    "author": "...",
    "music": "...",
    "cover": "...",
    "duration": 15
  }
}
```

### Error Response
```json
{
  "code": 1,
  "msg": "video not found"
}
```

## Common Errors
- `"No working app info is available"` — The video ID is invalid or the video was deleted
- Empty `play` field — HD unavailable, try `hd=0` or fall back to `wmplay`
- HTTP 503 — tikwm.com is rate-limited or temporarily down; retry after a delay (10-30s)

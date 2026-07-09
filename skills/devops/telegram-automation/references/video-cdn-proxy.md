# Telegram Video CDN

Use Telegram as free video storage/CDN with token-secure proxy server.

## Architecture
```
Video File → Telegram CDN (free, global) → Proxy Server → HTTP Range streaming → Web/Android/iOS player
```

## Telethon Upload (>50MB files)
```python
from telethon import TelegramClient
client = TelegramClient('session', API_ID, API_HASH)
await client.start(phone="...")
entity = await client.get_entity('@channel')
await client.send_file(entity, '/path/to/video.mp4', caption='Title', supports_streaming=True)
```

## Proxy Server (Node.js)
Token-secure proxy that streams Telegram CDN content without exposing bot token:
```javascript
const tgUrl = `https://api.telegram.org/file/bot${TOKEN}/${filePath}`;
const tgRes = await fetch(tgUrl, { headers: range ? { Range: range } : {} });
tgRes.body.pipe(res);
```

## HLS Generation
```bash
ffmpeg -i tg_proxy_url -vf "scale=-2:720" -c:v libx264 -b:v 5M -g 60 \
  -hls_time 2 -hls_playlist_type vod -hls_segment_filename "hls/720p/seg_%03d.ts" hls/720p/playlist.m3u8
```

## Caddy HLS MIME Type Fix
```caddy
handle_path /hls/* {
    @ts-file { path *.ts }
    header @ts-file Content-Type "video/mp2t"
    @m3u8-file { path *.m3u8 }
    header @m3u8-file Content-Type "application/vnd.apple.mpegurl"
    file_server
}
```

## Pitfalls
- CDN URL contains bot token — always proxy through server
- getUpdates only returns messages after bot starts polling
- Telegram CDN URLs expire — re-request getFile for fresh URL
- Max upload: 50MB via Bot API, 2GB via Telethon
- #EXTM3U MUST be first line in HLS playlists
- Cache-Control: no-store for HLS playlists (Chrome caches aggressively)

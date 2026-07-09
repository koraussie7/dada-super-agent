# Batch Injection Pipeline — OnlyFans → PeerTube

Python script for batch-uploading media files from a directory (e.g. scraped by UltimaScraper) into the OnlyFans Service as PeerTube posts.

## Location

`/root/UltimaScraper/injector.py`

## Usage

```bash
# Single file as PPV
python3 injector.py \
  --file /path/to/video.mp4 \
  --title "My Content" \
  --desc "Exclusive content" \
  --price 9.99 \
  --creator "CreatorName"

# Directory batch (1st file = free preview, rest = PPV)
python3 injector.py \
  --dir /path/to/scraped/videos \
  --creator "CreatorName" \
  --price 4.99

# All files free
python3 injector.py \
  --dir /path/to/videos \
  --creator "CreatorName" \
  --all-free

# All files PPV (no free preview)
python3 injector.py \
  --dir /path/to/videos \
  --creator "CreatorName" \
  --price 6.99 \
  --no-preview
```

## How It Works

1. Logs into OnlyFans Service API (`POST /auth/signin`)
2. Checks/registers creator role (`POST /creators/register`)
3. For each video file:
   - Creates post with `POST /posts` (type=VIDEO, isPpv, ppvPrice, videoPath)
   - The NestJS backend handles PeerTube upload automatically
   - 2-second delay between uploads to avoid rate limiting
4. Supports: `.mp4`, `.webm`, `.mov`, `.avi`, `.mkv`, `.m4v`

## Key Pattern — Direct API Upload

The injector sends a file `videoPath` to the NestJS API, which then:
1. Reads the file from disk via `fs.createReadStream`
2. Authenticates with PeerTube via OAuth
3. Uploads via `multipart/form-data` with correct `channelId`
4. Sets privacy=3 (private) for PPV, privacy=1 (public) for free
5. Returns the PeerTube video ID linked to the post

This two-hop pattern (client → NestJS → PeerTube) allows the NestJS access control layer to gate content while delegating storage/streaming to PeerTube.

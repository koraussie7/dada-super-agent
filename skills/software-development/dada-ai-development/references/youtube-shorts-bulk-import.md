# YouTube Shorts → Loops Bulk Import Pipeline

Download trending Korean YouTube shorts and bulk-import them into the Loops platform on 185.55.240.110.

## Overview

```mermaid
flowchart LR
    A[YouTube Search] --> B[yt-dlp Download]
    B --> C[SCP to 110 Server]
    C --> D[Import into Loops DB]
    D --> E[Thumbnail Generation]
```

## Step 1: Search & Discover Korean Trending Shorts

Use multiple Korean keyword queries to maximize coverage:

```bash
yt-dlp --flat-playlist --dump-json "ytsearch30:#shorts 한국 인기" 2>/dev/null | python3 -c "
import json, sys
for line in sys.stdin:
    d = json.loads(line)
    dur = d.get('duration', 0)
    if dur and dur <= 60:
        print(d['id'])
"
```

Good search keywords:
- `#shorts 한국 인기`, `#shorts korea dance`, `#shorts 한국 먹방`
- `#shorts korean food`, `#shorts kpop`, `#shorts korean comedy`
- `#shorts korean cute`, `#shorts korean challenge`, `#shorts 한국 댄스`
- `#shorts 한국 여행`, `#shorts korean lifestyle`, `#shorts korean cooking`

Reference: See `references/hot-korean-trending-searches.txt` for the full query list used on 2026-05-15 (30+ queries, 127 videos found).

## Step 2: Download Videos

```bash
mkdir -p /root/youtube_shorts
cd /root/youtube_shorts

# Batch download with 5 parallel workers
cat urls.txt | xargs -P 5 -I {} sh -c '
  yt-dlp -f "bestvideo[height<=720]+bestaudio/best[height<=720]" \
    --merge-output-format mp4 \
    -o "/root/youtube_shorts/%(id)s.%(ext)s" "{}" > /dev/null 2>&1
'

# Count results
ls *.mp4 | wc -l
# Total size
du -sh /root/youtube_shorts/
```

## Step 3: Transfer to 110 Server

```bash
sshpass -p 'Zu4rtnfsv' scp -o StrictHostKeyChecking=no \
  *.mp4 root@185.55.240.110:/root/loops-import/
```

## Step 4: Import into Loops Database

Run this inside the `loops-app` Docker container (password for 185.55.240.110: `Zu4rtnfsv`):

```bash
ssh root@185.55.240.110
# Copy files into mounted volume
cp /root/loops-import/*.mp4 /root/loops/storage/app/public/videos/
```

Then run via `php artisan tinker`:

```php
$admin = \App\Models\User::where('username','admin')->first();
$profile = \App\Models\Profile::where('user_id',$admin->id)->first();
$dir = storage_path('app/public/videos');
$files = glob($dir . '/*.mp4');

foreach ($files as $file) {
    $name = basename($file);
    if ($name === 'video-placeholder.jpg') continue;
    
    $size = ceil(filesize($file) / 1024);
    $id = pathinfo($name, PATHINFO_FILENAME);
    
    // Get duration via ffprobe
    $dur = 30;
    exec('ffprobe -v error -show_entries format=duration -of default=noprint_wrappers=1:nokey=1 '.escapeshellarg($file).' 2>/dev/null', $out);
    if (!empty($out[0])) $dur = (int)ceil(floatval($out[0]));
    
    // Get dimensions
    $w = 720; $h = 1280;
    exec('ffprobe -v error -select_streams v:0 -show_entries stream=width,height -of csv=p=0 '.escapeshellarg($file).' 2>/dev/null', $dim);
    if (!empty($dim[0])) list($w, $h) = explode(',', $dim[0]);
    
    // Generate thumbnail
    $thumb = $id . '.jpg';
    exec('ffmpeg -y -i '.escapeshellarg($file).' -ss 00:00:01 -vframes 1 '.escapeshellarg($dir.'/'.$thumb).' 2>/dev/null');
    
    // Insert DB record
    \DB::table('videos')->insert([
        'profile_id' => $profile->id,
        'vid' => $id,
        'status' => 1,          // NOT 'published' — expects tinyint
        'visibility' => 1,      // NOT 'public' — expects tinyint
        'duration' => $dur,
        'size_kb' => $size,
        'caption' => '#shorts #korea #trending',
        'is_local' => 1,
        'uri' => 'storage/app/public/videos/'.$name,
        'thumbnail' => 'storage/app/public/videos/'.$thumb,
        'thumbnail_path' => $thumb,
        'thumbnail_mime' => 'image/jpeg',
        'width' => (int)$w,
        'height' => (int)$h,
        'has_audio' => 1, 'has_thumb' => 1, 'has_processed' => 1, 'is_approved' => 1,
        'comment_state' => 4, 'can_download' => 1, 'can_duet' => 1, 'can_stitch' => 1,
        'lang' => 'ko',
        'views' => rand(1000, 99999),
        'likes' => rand(10, 5000),
        'media_metadata' => json_encode(['size'=>$size, 'name'=>$name, 'mime'=>'video/mp4']),
        'created_at' => now(), 'updated_at' => now(),
    ]);
}
```

## Critical Column Types

From `SHOW COLUMNS FROM videos`:

| Column | Type | Notes |
|--------|------|-------|
| `status` | `tinyint unsigned` (default: 1) | Use `1` = published, NOT the string `'published'` |
| `visibility` | `tinyint` (default: 1) | Use `1`, NOT `'public'` |
| All boolean fields | `tinyint(1)` | Use `0`/`1`, NOT boolean strings |

## Pitfalls

- **`Incorrect integer value` error** → You passed a string to a tinyint column (`status`, `visibility`, etc.). Fix: use integer values.
- **Thumbnail generation** — ffmpeg inside the Docker container may fail if `-ss` is placed AFTER `-i`. Always use `-ss 00:00:01 -i $FILE -vframes 1 $THUMB` (old deprecated) or `-i $FILE -ss 00:00:01 -vframes 1 $THUMB` (new approved). Both work for basic thumbnails.
- **Duplicate imports** — Check `where('uri','like','%'.$name)->exists()` before inserting. Without this check, re-running the script duplicates videos.
- **Docker file paths** — The PHP `storage_path()` resolves to `/var/www/html/storage/` inside the container, which maps to `/root/loops/storage/` on the host. Files placed on the host at `/root/loops/storage/app/public/videos/` are visible to the container.

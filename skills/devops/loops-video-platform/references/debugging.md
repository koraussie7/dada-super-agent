# Loops Debugging Reference (Step-by-Step Flow)

## Video Upload Debug Flow

### Step 1: Check DB record
```bash
docker exec -w /var/www/html loops-app php artisan tinker --execute="
\$v = App\Models\Video::find('{ID}');
echo 'status: '.\$v->status.'\n';
echo 'is_sensitive: '.(string)\$v->is_sensitive.'\n';
echo 'vid: '.\$v->vid.'\n';
echo 'vid_optimized: '.\$v->vid_optimized.'\n';
echo 'has_thumb: '.(string)\$v->has_thumb.'\n';
echo 'thumbnail_path: '.\$v->thumbnail_path.'\n';
echo 'file exists: '.(file_exists(storage_path('app/public/'.\$v->vid.'.mp4')) ? 'YES' : 'NO').'\n';
"
```

### Step 2: Check API
```bash
curl -s "https://loops.privseai.com/api/v1/video/{ID}" -H "Accept: application/json"
```

### Step 3: Check media URLs
```bash
curl -s -o /dev/null -w "%{http_code}" "https://loops.privseai.com/storage/{vid}.mp4"
```

### Step 4: Check page in browser (Puppeteer)
```bash
node -e "
const p = require('/usr/lib/node_modules/puppeteer');
(async () => {
  const b = await p.launch({headless:true, executablePath:'/usr/bin/google-chrome', args:['--no-sandbox']});
  const page = await b.newPage();
  await page.goto('https://loops.privseai.com/v/{shortcode}', {waitUntil:'load'});
  await new Promise(r => setTimeout(r, 5000));
  const v = await page.evaluate(() =>
    Array.from(document.querySelectorAll('video')).map(v => ({
      readyState: v.readyState, error: v.error?.message || null
    }))
  );
  console.log(JSON.stringify(v));
  await b.close();
})();
"
```

## Common Errors & Fixes

### "Invalid key supplied" (500 on API)
**Cause:** Missing OAuth passport keys.
**Fix:** `docker exec -w /var/www/html loops-app php artisan passport:keys --force`

### "Server Error" on video API
**Cause:** `vid_optimized` is null → `Storage::disk('s3')->url(null)` throws.
**Fix:** Set `vid_optimized` to same as `vid`, then clear cache.

### 404 page on /videos/{id}
**Cause:** Vue SPA router only has route `/v/:id` (shortcode). The `/videos/` prefix isn't handled.
**Fix:** Use `/v/{shortcode}` format.

### Video src_url points to S3 but file is local
**Cause:** `VideoService.php` always uses `Storage::disk('s3')->url()`.
**Fix:** Patch to use local URL when `\$video->is_local`.

### Video file 500 on MinIO
**Cause:** File not uploaded to S3/MinIO bucket.
**Fix:** Either upload to S3, or patch VideoService to serve from local storage.

## Storage Path Convention
- Flat files in `storage/app/public/` (no subdirectories per video)
- Short random 9-char ID as filename (no extension in `vid` field)
- Thumbnail: same filename with `.jpg`
- `vid` field = filename only (no extension, no path)
- `uri` field = `videos/{vid}.mp4`
- `vid_optimized` = same as `vid` for local videos
- `thumbnail_path` = `{vid}.jpg`

# PHP + s3fs: FUSE Mount Operations from PHP-FPM (www-data)

## Problem

PHP-FPM (running as `www-data`) cannot reliably delete files on an s3fs FUSE mount, even though the mount shows `rw` permissions. Two separate issues:

1. **`realpath()` returns false** for files at deep directory paths (2+ levels) on s3fs, breaking path-traversal validation.
2. **`unlink()` returns "Is a directory"** — s3fs shows some mp4 files as directories on the FUSE layer when the S3 key is a **common prefix** with child objects (e.g., `video.mp4/` → has children like `video.mp4/uuid/`).

The **definitive fix** is to bypass s3fs entirely and use the S3 API directly via boto3 for any write/delete operations from PHP-FPM.

---

## s3fs Mount Setup (Prerequisite)

### Enable non-root access

Edit `/etc/fuse.conf` — uncomment `user_allow_other`:

```bash
sed -i 's/^#user_allow_other/user_allow_other/' /etc/fuse.conf
```

### Mount s3fs with www-data permissions

```bash
umount /mnt/loops-s3 2>/dev/null
s3fs <bucket> /mnt/loops-s3 \
  -o url=http://127.0.0.1:9000 \
  -o use_path_request_style \
  -o allow_other \
  -o umask=000 \
  -o uid=33 \
  -o gid=33
```

| Flag | Purpose |
|------|---------|
| `allow_other` | Non-root users (www-data) can access the mount |
| `umask=000` | All files/dirs created get 777 perms |
| `uid=33, gid=33` | File ownership shown as www-data:www-data |

**Verify:**
```bash
sudo -u www-data touch /mnt/loops-s3/test_write.txt && echo "write OK"
sudo -u www-data rm /mnt/loops-s3/test_write.txt
```

### s3fs Quick Reference

```bash
# Check current mount
mount | grep s3fs

# The s3fs process
ps aux | grep s3fs

# Check /etc/fuse.conf
grep user_allow_other /etc/fuse.conf
```

---

## Issue 1: `realpath()` Fails for Deep Paths

### Why

`s3fs` implements the FUSE filesystem in user space. `realpath()` resolves symbolic links and normalizes `.`/`..` components — FUSE handles this at the VFS layer, but s3fs's implementation may return `false` for files more than one directory deep from the mount point. Directories (even deeply nested) work fine with `realpath()`.

### Fix — realpath on dirname only

Instead of calling `realpath()` on the **full file path**, call it only on the **parent directory**, then append `basename()`:

```php
// BROKEN — realpath returns false for s3fs files
$target = realpath($baseDir . '/' . $fname);
if ($target && str_starts_with($target, $realBase) && is_file($target)) {
    unlink($target);
}

// FIXED — only realpath the directory, append basename
$target = $baseDir . '/' . $fname;  // direct path, no realpath
$normalized = realpath(dirname($target)) . DIRECTORY_SEPARATOR . basename($target);
if ($normalized && str_starts_with($normalized, $realBase) && is_file($target)) {
    unlink($target);
}
```

### Caveat

Even this workaround may fail for some files on s3fs if `realpath(dirname($target))` itself returns `false`. In that case, the S3 API approach (below) is the only reliable option.

---

## Issue 2: `unlink()` Fails with "Is a directory" for www-data

### Root Cause A: Missing `user_allow_other` in fuse.conf

**Symptom:** `mount | grep s3fs` shows `allow_other`, but `sudo -u www-data` can't read/write files.

**Check:** `grep user_allow_other /etc/fuse.conf` — if commented out, non-root users can't access the FUSE mount properly.

**Fix:** See [s3fs Mount Setup](#s3fs-mount-setup-prerequisite) above.

### Root Cause B: MP4 files stored as S3 Common Prefixes

**Symptom:** `ls -la` shows the `.mp4` file as a **directory** (`drwxr-x---`) with 0 size, containing child objects inside. `is_file()` returns `false`. `unlink()` says `"Is a directory"`.

**Why:** When Loops (or other apps) uploads videos to S3, the object key may be `uuid/video.mp4/some-child-uuid/` — a **common prefix** that S3 treats as a directory when there are child objects. s3fs faithfully represents this as a directory.

**Detection:** Compare s3fs output with direct S3 API listing:

```bash
# s3fs shows it as directory:
ls -la /mnt/loops-s3/.../video.mp4
# drwxr-x--- ... video.mp4/

# S3 API shows the actual structure:
mc ls -r localminio/<bucket>/.../
# [date]    0B STANDARD .../video.mp4/uuid/file
```

---

## Definitive Fix: Direct S3 API via boto3

For any PHP web backend that needs to **delete files on s3fs**, bypass s3fs entirely and use the S3 API directly. This handles both issues above.

### Python Helper Script

Create a boto3 script at a web-accessible path (e.g., `/var/www/html/upload/s3_delete.py`):

```python
#!/usr/bin/env python3
"""Delete objects from MinIO S3.

Usage: s3_delete.py <key_prefix>
If the key is a prefix with children (directory), deletes all recursively.
"""
import sys, boto3
from botocore.exceptions import ClientError

BUCKET = "loops"  # your bucket name
ENDPOINT = "http://127.0.0.1:9000"  # local MinIO
ACCESS_KEY = "loops-app"
SECRET_KEY = "..."  # from /etc/passwd-s3fs or credentials file

def delete_s3(key):
    client = boto3.client('s3', endpoint_url=ENDPOINT,
        aws_access_key_id=ACCESS_KEY, aws_secret_access_key=SECRET_KEY,
        region_name='us-east-1',
        config=boto3.session.Config(signature_version='s3v4'))
    deleted = 0
    # Try deleting as a single object
    try:
        client.delete_object(Bucket=BUCKET, Key=key)
        deleted += 1
    except ClientError:
        pass
    # Try deleting as a prefix (directory) — delete all children
    prefix = key if key.endswith('/') else key + '/'
    try:
        is_truncated = True; ct = None
        while is_truncated:
            kwargs = {'Bucket': BUCKET, 'Prefix': prefix}
            if ct: kwargs['ContinuationToken'] = ct
            resp = client.list_objects_v2(**kwargs)
            objects = [{'Key': o['Key']} for o in resp.get('Contents', [])
                       if o['Key'] != key]
            if objects:
                client.delete_objects(Bucket=BUCKET, Delete={'Objects': objects})
                deleted += len(objects)
            is_truncated = resp.get('IsTruncated', False)
            ct = resp.get('NextContinuationToken')
    except ClientError:
        pass
    return deleted

if __name__ == '__main__':
    key = sys.argv[1].lstrip('/')
    count = delete_s3(key)
    print(f'{{"success": true, "deleted_count": {count}}}')
```

**Make executable by www-data:**
```bash
chmod 755 /var/www/html/upload/s3_delete.py
```

### PHP Integration

Call the script via `shell_exec()`:

```php
$s3key = 'videos/' . ltrim($fname, '/');
$cmd = escapeshellcmd("/var/www/html/upload/s3_delete.py") . " " . escapeshellarg($s3key);
$output = shell_exec($cmd);
if ($output) {
    $result = json_decode($output, true);
    if ($result && !empty($result['success'])) {
        $deleted += intval($result['deleted_count'] ?? 0);
    }
}
```

**Dynamic S3 prefix derivation** (avoid hardcoding the prefix):

```php
// Derive S3 key prefix from s3fs mount path
// dir = '/mnt/loops-s3/app/public/videos/' → prefix = 'app/public/videos'
$s3prefix = ltrim(str_replace('/mnt/loops-s3/', '', $r['dir']), '/');
$s3key = $s3prefix . '/' . ltrim($fname, '/');
```

**Prerequisites check — ensure `shell_exec` is not disabled:**

```bash
grep disable_functions /etc/php/*/fpm/php.ini
# If "shell_exec" or "exec" appears, remove it and restart php-fpm
```

---

## PHP Multi-Storage File Manager Pattern

A PHP file manager that handles multiple storage backends (filesystem + S3) should dispatch delete operations based on scope:

```php
$roots = [
    'uploads'      => ['dir' => '/mnt/loops-s3/uploads/',     'type' => 's3'],
    'loops_videos' => ['dir' => '/mnt/loops-s3/videos/',      'type' => 's3'],
    'loops_s3'     => ['dir' => '/mnt/loops-s3/app/public/videos/', 'type' => 's3'],
    'local_videos' => ['dir' => '/root/loops/storage/public/', 'type' => 'fs'],
];

// Delete dispatch
if ($scope_type === 's3') {
    // Use Python/boto3 S3 API
} else {
    // Use filesystem unlink() with dirname+basename workaround
}
```

### List operation (s3fs is fine for reads)

`s3fs` works reliably for **listing** files. `scandir()`, `is_file()`, `is_dir()` all return correct results for reads from PHP-FPM. Only **write/delete** operations have issues.

---

## Loops S3 Directory Structure

The Loops video platform stores content in S3 with two possible structures:

| Storage | S3 Prefix | s3fs Mount | Purpose |
|---------|-----------|------------|---------|
| New uploads | `videos/` | `/mnt/loops-s3/videos/` | Direct upload files |
| Loops app videos | `app/public/videos/` | `/mnt/loops-s3/app/public/videos/` | Platform video content (138+ videos) |

**File naming:** Loops uses random string IDs without file extension in S3 paths. Each video has a corresponding `.jpg` thumbnail with the same base name.

---

---

## Additional Issue 3: ffmpeg/ffprobe Read Failure on s3fs

### Symptom

Running `ffmpeg` or `ffprobe` on a file located on an s3fs mount returns exit code **251** and prints `"Conversion failed!"` even though the file is accessible (same size as origin, `is_file()` returns true).

```
# ffmpeg exit code 251 when reading s3fs file
frame=    1 fps=0.0 q=2.0 Lsize=N/A time=00:00:00.00 bitrate=N/A speed=   0x    
Conversion failed!
```

Copying the same file to `/tmp/` first and running ffmpeg on the local copy works perfectly (exit code 0).

### Root Cause

s3fs's FUSE implementation uses a **lazy read** strategy — data is fetched from S3 on demand as the file is read. ffmpeg's I/O pattern (seeking, partial reads at arbitrary offsets) triggers edge cases in this lazy-loading behavior, causing read failures at the FUSE level or timeouts in the s3fs process.

### Fix — Copy to Local Temp First

Always copy the file from the s3fs mount to a local temp directory before running ffmpeg/ffprobe:

```python
import shutil, os, subprocess

tmp_dir = '/tmp/s3fs_workaround'
os.makedirs(tmp_dir, exist_ok=True)

# Copy from s3fs to local
local_copy = os.path.join(tmp_dir, 'input.mp4')
shutil.copy2(s3fs_filepath, local_copy)

# Run ffmpeg on the local copy
result = subprocess.run(
    ['ffmpeg', '-i', local_copy, '-vframes', '1', '-q:v', '2', output_path, '-y'],
    capture_output=True, text=True, timeout=30
)

# Clean up local copy
os.remove(local_copy)
```

### Affected Tools

| Tool | Behavior on s3fs | Workaround |
|------|-----------------|------------|
| `ffmpeg` | Exit code 251, "Conversion failed!" | Copy to local temp |
| `ffprobe` | Exit code 251 or garbled output | Copy to local temp |
| `ffplay` | Not applicable (interactive) | — |

---

## Docker exec DB Access Pattern (No Exposed Port)

When MySQL/MariaDB runs in a Docker container **without a published port** (`docker port <container> 3306` → "no public port"), neither PHP nor Python can connect via TCP. Use `docker exec` to run MySQL commands instead:

### Python

```python
import subprocess

result = subprocess.run(
    ['docker', 'exec', '-i', 'loops-db', 'mysql',
     '-uloops_admin', '-ploops_admin_pass', 'loops_server',
     '-e', sql],
    capture_output=True, text=True
)
```

**Prerequisites — www-data must be in the docker group:**

```bash
usermod -aG docker www-data
# Verify
sudo -u www-data docker ps
```

Without this, PHP-FPM's `shell_exec('docker exec ...')` fails with `permission denied while trying to connect to the docker API`.

### PHP (Alternative for simple queries)

```php
$sql = "SELECT COUNT(*) FROM videos";
$output = shell_exec("docker exec loops-db mysql -uloops_admin -ploops_admin_pass loops_server -e " . escapeshellarg($sql));
```

---

## Loops Upload Pipeline (End-to-End)

When uploading a video that should appear on `loops.privseai.com`, three steps are needed beyond just saving the file to S3:

### Pipeline

```
File Upload → Save to s3fs mount → Copy to local temp → ffmpeg thumbnail → 
Upload thumbnail to S3 → INSERT into MySQL videos table → Cleanup temp
```

### Key Requirements

| Requirement | Why | Implementation |
|------------|-----|----------------|
| File goes to `app/public/videos/` | The Loops `getMediaData()` constructs S3 URL from this prefix | Save to `/mnt/loops-s3/app/public/videos/{vid}.mp4` |
| Thumbnail at `app/public/videos/{vid}.jpg` | Blade template shows poster from this path | Copy video locally → ffmpeg → upload .jpg |
| DB record with `status=2` (published) | `FeedService::getPublicVideoFeed()` uses `Video::published()` scope which requires `status = 2` | INSERT with status=2 |
| DB record with `profile_id=280817193543094273` | The admin profile (id=1, username=admin) | Set in INSERT |
| `vid` = unique 11-char string | Used as filename (`{vid}.mp4` + `{vid}.jpg`) | Generate random alphanumeric |
| Docker exec for DB access | MySQL container has no published port | `docker exec loops-db mysql ...` |

### DB Fields Required

Minimal INSERT for a functional video on the feed:

```sql
INSERT INTO videos 
  (profile_id, vid, status, visibility, duration, size_kb, 
   caption, is_local, has_thumb, has_processed, is_approved, 
   has_audio, is_sensitive, height, width, thumbnail_path,
   created_at, updated_at, processing_status)
VALUES 
  (280817193543094273, 'AbCdEfGhIjK', 2, 1, 63, 5539, 
   '#shorts #korea', 1, 1, 1, 1, 
   1, 0, 1024, 576, 'videos/AbCdEfGhIjK.jpg',
   NOW(), NOW(), 'finished');
```

### Upload Script Flow (Python)

The helper script at `/var/www/html/upload/loops_upload.py` performs:

1. Copy video from s3fs to `/tmp/loops_upload/` (avoid ffmpeg s3fs read bug)
2. Get video metadata: duration, width, height, size, has_audio (via ffprobe on local copy)
3. Generate thumbnail JPEG from first frame (via ffmpeg on local copy)
4. Upload thumbnail to S3 at `app/public/videos/{vid}.jpg`
5. Insert DB record via `docker exec loops-db mysql ...`
6. Clean up temp files

**Ensure the temp directory is writable by www-data:**

```bash
rm -rf /tmp/loops_upload
sudo -u www-data mkdir -p /tmp/loops_upload
```

---

## Pitfalls Checklist

| Issue | Symptom | Root Cause | Fix |
|-------|---------|------------|-----|
| `realpath` fails | `deleted_count: 0` from PHP | s3fs doesn't support `realpath()` for deep files | Use `dirname`+`basename` workaround |
| `unlink` fails with "Is a directory" | `deleted_count: 0` from PHP | mp4 file is an S3 common prefix | Use boto3 S3 API |
| Permission denied from PHP-FPM | 403 / unlink fails for www-data | `user_allow_other` not in fuse.conf | Uncomment + remount with uid=33,gid=33 |
| www-data can't read config | mc/aws CLI fails | Config in `/root/.mc/` owned by root | Use boto3 with inline credentials |
| `shell_exec` returns null | Script doesn't run | `shell_exec` in `disable_functions` | Remove from php.ini `disable_functions` |
| Script permission denied | `shell_exec` returns null | Script not executable by www-data | `chmod 755 /path/to/script.py` |

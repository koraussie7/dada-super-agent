# Upload Page + Loops Storage Integration

## Architecture

The DADA upload page at `privseai.com/upload/` serves files from multiple storage roots via a PHP file manager (`manage.php`). The Loops video platform (running as Docker `loops-app` on the same server, port 225) stores video files in `/root/loops-fork/storage/app/public/`.

## Storage Roots (manage.php)

```php
$roots = [
    'uploads' => [
        'dir' => '/var/www/html/uploads/',
        'label' => '📤 Uploads',
        'url_prefix' => '/uploads/',
    ],
    'loops_all' => [
        'dir' => '/root/loops-fork/storage/app/public/',
        'label' => '🎬 Loops (전체)',
        'url_prefix' => '/loops/storage/',
        'recursive' => true,
    ],
    'loops_videos' => [
        'dir' => '/root/loops-fork/storage/app/public/videos/',
        'label' => '🎬 Loops Videos',
        'url_prefix' => '/loops/storage/videos/',
    ],
    'loops_avatars' => [
        'dir' => '/root/loops-fork/storage/app/public/avatars/',
        'label' => '👤 Loops Avatars',
        'url_prefix' => '/loops/storage/avatars/',
    ],
];
```

## Caddy Configuration

The `/loops/storage/*` path must serve LOCAL files (not proxy to a remote server) since Loops runs locally:

```caddyfile
# Loops storage — local file serving (Docker /root/loops-fork/storage/app/public)
handle_path /loops/storage/* {
    root * /root/loops-fork/storage/app/public
    file_server
}
```

### Before (broken — proxied to wrong server):
```caddyfile
# ❌ Proxied to 110 server that doesn't have the files anymore
handle_path /loops/storage/* {
    rewrite * /storage{path}
    reverse_proxy http://185.55.240.110:8080
}
```

## Permissions

The loops storage directories have `drwxrwxrwx` permissions (777), so `www-data` (PHP-FPM) can read them even though the files are owned by `openclaude` user.

## Loops Storage Structure

```
/root/loops-fork/storage/
├── app/
│   ├── public/
│   │   ├── avatars/            ← profile avatars
│   │   ├── videos/
│   │   │   └── dada_import/    ← imported videos
│   │   │       └── thumbs/     ← video thumbnails
│   │   └── software-logos/
│   ├── private/
│   └── ...
├── framework/
└── logs/
```

## S3 Object Storage Layer (MinIO / rustfs)

Loops uses an **S3-compatible object store** (MinIO) running as Docker container `rustfs` on port 9000 (API) / 9002 (console). The video files are stored in S3, NOT on the local filesystem.

### S3 Configuration

```
AWS_ACCESS_KEY_ID=loops-app
AWS_SECRET_ACCESS_KEY=fe52e40bdd93e737fe511e81daf45bbd
AWS_DEFAULT_REGION=us-east-1
AWS_BUCKET=loops
AWS_ENDPOINT=http://rustfs:9000          # Docker internal network
AWS_URL=https://api.privseai.com/s3/loops
AWS_USE_PATH_STYLE_ENDPOINT=true
```

### S3 API Python Helper (boto3)

For operations that fail via s3fs FUSE (deletion, deep-path realpath), use Python/boto3 to call MinIO directly:

```python
import boto3

client = boto3.client(
    's3',
    endpoint_url='http://127.0.0.1:9000',
    aws_access_key_id='loops-app',
    aws_secret_access_key='fe52e40bdd93e737fe511e81daf45bbd',
    region_name='us-east-1',
    config=boto3.session.Config(signature_version='s3v4')
)

# Delete single object
client.delete_object(Bucket='loops', Key='videos/.../file.mp4')

# Delete all objects under a prefix (recursive)
resp = client.list_objects_v2(Bucket='loops', Prefix='videos/.../')
objects = [{'Key': obj['Key']} for obj in resp.get('Contents', [])]
if objects:
    client.delete_objects(Bucket='loops', Delete={'Objects': objects})
```

The helper script is at `/var/www/html/upload/s3_delete.py` — called by `manage.php` for `loops_s3` scope.

The `mediaUrl()` method in the Video model uses `Storage::disk('s3')->url($this->vid)`, so the `vid` field in the DB (e.g. `0GNICYjMxJQ`) is the S3 object key — not a local file path.

### S3 Object Structure

```
s3://loops/
├── videos/
│   └── {profile_id}/
│       └── {video_id}/
│           ├── {random_string}.mp4           ← video file
│           └── {random_string}_thumb_xxx.jpg  ← thumbnail
├── app/
├── framework/
├── logs/
├── oauth-private.key
└── oauth-public.key
```

### Listing S3 Objects via AWS CLI

```bash
AWS_ACCESS_KEY_ID=loops-app AWS_SECRET_ACCESS_KEY=fe52e40bdd93e737fe511e81daf45bbd \
  aws --endpoint-url http://127.0.0.1:9000 s3 ls s3://loops/videos/ --recursive
```

### MinIO Client (mc)

The `mc` CLI is available at `/usr/local/bin/mc`:

```bash
mc alias set local http://127.0.0.1:9000 loops-app fe52e40bdd93e737fe511e81daf45bbd
mc ls local/loops/videos/
```

### Mounting S3 Locally with s3fs-fuse

To make S3 files accessible as a local directory (for PHP file manager, etc.):

```bash
apt-get install -y s3fs
mkdir -p /mnt/loops-s3
echo "loops-app:fe52e40bdd93e737fe511e81daf45bbd" > /etc/passwd-s3fs
chmod 600 /etc/passwd-s3fs
```

**⚠️ Critical FUSE config — `user_allow_other` must be uncommented:**

```bash
# /etc/fuse.conf — uncomment this line:
user_allow_other
```

**⚠️ Mount flags for PHP-FPM (www-data) write access:**

```bash
s3fs loops /mnt/loops-s3 \
  -o url=http://127.0.0.1:9000 \
  -o use_path_request_style \
  -o allow_other \
  -o umask=000 \
  -o uid=33 -o gid=33
```

- `umask=000` — ensures www-data can read/write files
- `uid=33,gid=33` — www-data user/group ID
- Without `user_allow_other` in `/etc/fuse.conf`, `allow_other` fails silently for non-root users

The mount is accessible at `/mnt/loops-s3/` with the same structure as S3.

### Caddy Static File Server for S3 Mount

To serve S3 files via Caddy with proper Content-Type detection:

```caddyfile
# Loops S3 storage — mounted via s3fs at /mnt/loops-s3
handle_path /loops/s3/videos/* {
    root * /mnt/loops-s3/videos
    file_server
}
```

Note: s3fs is a FUSE filesystem — `chmod` on the mount root will fail with "Input/output error". Override permissions at mount time with `-o allow_other` or `-o umask=022`.

### ⚠️ s3fs FUSE Limitations for PHP-FPM Operations

Even with `allow_other + umask=000 + uid=33,gid=33`, s3fs has two critical failures from PHP-FPM (www-data):

1. **`realpath()` returns `false`** for deep nested file paths — breaks PHP path traversal security checks that rely on `realpath()`.
2. **`unlink()` returns "Is a directory"** for mp4 files stored as S3 Common Prefixes (objects with child keys like `video.mp4/uuid/chunk`). s3fs shows these as directories — `is_file()` returns `false`, `unlink()` fails.

**Fix: Use S3 API directly via Python/boto3 for S3 storage operations.**

`manage.php` handles the `loops_s3` scope separately — instead of filesystem unlink, it calls the Python helper:

```php
if ($scope === 'loops_s3') {
    foreach ($filenames as $fname) {
        $s3key = 'videos/' . ltrim($fname, '/');
        $cmd = escapeshellcmd("/var/www/html/upload/s3_delete.py")
             . " " . escapeshellarg($s3key);
        $output = shell_exec($cmd);
        if ($output) {
            $result = json_decode($output, true);
            if ($result && !empty($result['success'])) {
                $deleted += intval($result['deleted_count'] ?? 0);
            }
        }
    }
    echo json_encode(['success' => true, 'deleted_count' => $deleted]);
    break;
}
```

The helper (`s3_delete.py`) deletes both single objects and recursively deletes all objects under a Common Prefix.

**Upload to S3 via server.php:** `move_uploaded_file()` works across s3fs FUSE for new files (they have no child objects). The upload directory is `/mnt/loops-s3/videos/` and URL prefix becomes `/loops/s3/videos/`.

```php
$uploadDir = '/mnt/loops-s3/videos/';
$safeName = date('Ymd_His') . '_' . substr(md5(uniqid()), 0, 8) . '_' . $originalName;
$destPath = $uploadDir . $safeName;
if (move_uploaded_file($file['tmp_name'], $destPath)) {
    echo json_encode(['url' => '/loops/s3/videos/' . $safeName]);
}
```

### PHP File Manager Integration (manage.php)

Add an S3 storage root to `manage.php`:

```php
'loops_s3' => [
    'dir' => '/mnt/loops-s3/videos/',
    'label' => '🎬 Loops S3 Videos',
    'url_prefix' => '/loops/s3/videos/',
    'recursive' => true,
],
```

And add the corresponding `<option>` in `index.html` dropdown.

### DB: videos table (local vs remote)

The `videos` table key columns:

| Column | Type | Purpose |
|--------|------|---------|
| `id` | bigint | Primary key (large IDs, e.g. 287371597746401333) |
| `profile_id` | bigint | Owner profile FK |
| `vid` | varchar(255) | S3 object key (local), YouTube ID (remote), or filename |
| `vid_optimized` | text | Path to transcoded/optimized version |
| `is_local` | tinyint | 1 = stored in S3, 0 = remote/federated |
| `has_processed` | tinyint | 0 = not yet transcoded |
| `remote_media_url` | text | External URL (YouTube/Dailymotion etc.) |
| `uri` | varchar(500) | ActivityPub URI (federation) |
| `ipfs_cid` | varchar(128) | IPFS content identifier |

### Full Loop Stack

```
Browser → Cloudflare → Caddy (225:443)
  ├── /loops/storage/*     → Caddy file_server (/root/loops-fork/storage/app/public)
  ├── /loops/s3/videos/*   → Caddy file_server (/mnt/loops-s3/videos — s3fs mount)
  └── /loops/*             → reverse_proxy localhost:8009 (FastAPI)
                              └── Laravel → DB (MariaDB) + S3 (rustfs:9000)
```

## Caddy Proxy for Loops API

```caddyfile
# Loops API — preserve prefix (FastAPI expects /loops/feed)
handle /loops/* {
    header {
        Content-Type text/javascript .js
        Content-Type application/wasm .wasm
    }
    reverse_proxy localhost:8009
}
```

Note: Loops API uses `handle` (not `handle_path`) — preserves the `/loops/` prefix since the backend (FastAPI) expects it.

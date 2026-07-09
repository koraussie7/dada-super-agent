# RustFS S3 Recovery Procedure

After container recreation or credential loss, restore the `loops` user, bucket, and pipeline connectivity.

## Pre-flight Checks

```bash
# Container alive?
docker ps --filter name=rustfs --format '{{.Names}} {{.Status}} {{.CreatedAt}}'

# Volume data present?
ls -la /var/lib/docker/volumes/rustfs-data/_data/
# Expected: usadisk-videos/ directory with .mp4 files
# Bad: only .rustfs.sys/ (metadata only — data lost)

# Pip install mc if not present
which mc || (apt-get update && apt-get install -y mc) 2>/dev/null
# mc is at /usr/local/bin/mc on this server
```

## Step 1 — Connect to RustFS via `mc` + `nsenter`

**Docker-proxy is broken on this server** — localhost:9000 times out on HTTP even though TCP connects. Always use `nsenter` to run `mc` inside the container's network namespace:

```bash
PID=$(docker inspect rustfs-container --format '{{.State.Pid}}')
nsenter -t $PID -n mc alias set local http://localhost:9000 rustfsadmin rustfsadmin --api s3v4
# → Added `local` successfully.
```

The default root credentials for rustfs are `rustfsadmin:rustfsadmin` (no env vars required).

## Step 2 — Create the `loops` User

The pipeline rclone config uses `loops` / `RustFS_Loops_59074cc7c773`:

```bash
PID=$(docker inspect rustfs-container --format '{{.State.Pid}}')

# Create user with the known access key + secret
nsenter -t $PID -n mc admin user add local loops RustFS_Loops_59074cc7c773
# → Added user `loops` successfully.

# Verify
nsenter -t $PID -n mc admin user list local
# → enabled    loops

# Attach readwrite policy (required for bucket operations)
nsenter -t $PID -n mc admin policy attach local readwrite --user loops
# → Attached Policies: [readwrite] to User: loops
```

## Step 3 — Recreate the Bucket

```bash
PID=$(docker inspect rustfs-container --format '{{.State.Pid}}')

nsenter -t $PID -n mc mb local/usadisk-videos
# → Bucket created successfully `local/usadisk-videos`.

# Verify
nsenter -t $PID -n mc ls local/usadisk-videos/
# → (empty, but no error)
```

## Step 4 — Verify Pipeline Connectivity

### Via nsenter + rclone (bypasses broken docker-proxy):

```bash
PID=$(docker inspect rustfs-container --format '{{.State.Pid}}')
nsenter -t $PID -n rclone lsjson rustfs:usadisk-videos
# → []  (empty array = connection OK, credentials valid)
```

### Via nsenter + boto3 Python:

```bash
PID=$(docker inspect rustfs-container --format '{{.State.Pid}}')
nsenter -t $PID -n python3 -c "
import boto3, botocore
client = boto3.client('s3',
    endpoint_url='http://localhost:9000',
    aws_access_key_id='loops',
    aws_secret_access_key='RustFS_Loops_59074cc7c773',
    region_name='us-east-1',
    config=botocore.config.Config(signature_version='s3v4'))
print([b['Name'] for b in client.list_buckets()['Buckets']])
"
# → ['usadisk-videos']
```

## Step 5 — Fix rclone Config (if endpoint drifted)

Some scripts/rclones may have drifted to use `rustfs-container:9000` as endpoint (unresolvable from host):

```bash
rclone config update rustfs endpoint http://127.0.0.1:9000
rclone config show rustfs | grep endpoint
```

Note: Even with the correct endpoint, `rclone` from the host still hangs due to the docker-proxy bug. All rclone operations from cron scripts must be wrapped with `nsenter`.

## Full Script — One-Shot Recovery

```bash
#!/usr/bin/env bash
# Run this after confirming container is Up but credentials/bucket are missing
set -euo pipefail

PID=$(docker inspect rustfs-container --format '{{.State.Pid}}')
echo "Container PID: $PID"

# Step 1: Connect mc
nsenter -t $PID -n mc alias set local http://localhost:9000 rustfsadmin rustfsadmin --api s3v4

# Step 2: Create user
nsenter -t $PID -n mc admin user add local loops RustFS_Loops_59074cc7c773 2>/dev/null || echo "User may already exist"

# Step 3: Attach policy
nsenter -t $PID -n mc admin policy attach local readwrite --user loops

# Step 4: Create bucket
nsenter -t $PID -n mc mb local/usadisk-videos 2>/dev/null || echo "Bucket may already exist"

# Verify
echo "=== Users ==="
nsenter -t $PID -n mc admin user list local
echo "=== Buckets ==="
nsenter -t $PID -n mc ls local/
echo "=== rclone test ==="
nsenter -t $PID -n rclone lsjson rustfs:usadisk-videos 2>&1
echo "=== Done ==="
```

## Why nsenter Is Needed

All Docker containers on this server suffer from broken docker-proxy forwarding. Connecting to any published port via `localhost` or `127.0.0.1` results in:
- TCP SYN → SYN-ACK → ACK (connection established)
- HTTP GET sent → **no response** (connection stalls forever)

This affects ALL containers: rustfs, flaresolverr, phantom, etc. — it's not service-specific.

**The fix is using `nsenter` to enter the target container's network namespace**, which bypasses docker-proxy entirely:

```
Host curl → localhost:9000 → docker-proxy → [STALLED]   ❌
Host nsenter+curl → rustfs netns → localhost:9000 → rustfs  ✅
```

For `rclone`, `mc`, `curl`, or any tool that needs to reach a Docker container's service port, wrap with:

```bash
PID=$(docker inspect <container> --format '{{.State.Pid}}')
nsenter -t $PID -n <command>
```

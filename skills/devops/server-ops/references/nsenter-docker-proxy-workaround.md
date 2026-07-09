# nsenter Docker Proxy Workaround

When Docker port mapping fails (TCP connects, HTTP request sent, no response returned), the most reliable workaround is running client commands inside the container's network namespace using `nsenter`.

## Canonical Pattern

### S3 Access via Container Network Namespace

```python
import boto3, subprocess, json

def get_container_pid(container_name="rustfs-container") -> str:
    """Get the current PID of the target container."""
    r = subprocess.run(
        ["docker", "inspect", "--format", "{{.State.Pid}}", container_name],
        capture_output=True, text=True, timeout=10
    )
    return r.stdout.strip()

def nsenter_code(pid: str, code: str, timeout=120) -> str:
    """Run Python code inside the container's network namespace."""
    cmd = ["nsenter", "-t", pid, "-n", "python3", "-c", code]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    if r.returncode != 0:
        raise RuntimeError(f"nsenter (pid={pid}) exit {r.returncode}: {r.stderr[:500]}")
    return r.stdout.strip()

# List S3 objects
s3_code = '''
import json, boto3, botocore
c = boto3.client("s3",
    endpoint_url="http://localhost:9000",
    aws_access_key_id="loops",
    aws_secret_access_key="RustFS_Loops_59074cc7c773",
    config=botocore.client.Config(signature_version="s3v4"),
    region_name="us-east-1")
objs = c.list_objects_v2(Bucket="usadisk-videos")
files = [(o["Key"], c.head_object(Bucket="usadisk-videos", Key=o["Key"])["ContentLength"])
         for o in objs.get("Contents", [])]
print(json.dumps(files))
'''

out = nsenter_code(get_container_pid(), s3_code, timeout=60)
files = json.loads(out)
```

### Download S3 Object via nsenter

```python
def s3_download(pid: str, s3_name: str, local_path: Path) -> bool:
    """Download file from S3 through container's network namespace."""
    escaped_name = json.dumps(s3_name)
    code = (
        "import sys, boto3, botocore\n"
        "c = boto3.client('s3',\n"
        "    endpoint_url='http://localhost:9000',\n"
        "    aws_access_key_id='loops',\n"
        "    aws_secret_access_key='RustFS_Loops_59074cc7c773',\n"
        "    config=botocore.client.Config(signature_version='s3v4'),\n"
        "    region_name='us-east-1')\n"
        f"body = c.get_object(Bucket='usadisk-videos', Key={escaped_name})['Body'].read()\n"
        "sys.stdout.buffer.write(body)\n"
    )
    r = subprocess.run(
        ["nsenter", "-t", pid, "-n", "python3", "-c", code],
        capture_output=True, timeout=900  # large files need long timeout
    )
    if r.returncode != 0:
        return False
    local_path.write_bytes(r.stdout)
    return local_path.exists() and local_path.stat().st_size > 0
```

### Delete S3 Object via nsenter

```python
def s3_delete(pid: str, s3_name: str) -> bool:
    escaped_name = json.dumps(s3_name)
    code = (
        "import boto3, botocore\n"
        "c = boto3.client('s3',\n"
        "    endpoint_url='http://localhost:9000',\n"
        "    aws_access_key_id='loops',\n"
        "    aws_secret_access_key='RustFS_Loops_59074cc7c773',\n"
        "    config=botocore.client.Config(signature_version='s3v4'),\n"
        "    region_name='us-east-1')\n"
        f"c.delete_object(Bucket='usadisk-videos', Key={escaped_name})\n"
        "print('OK')\n"
    )
    out = nsenter_code(pid, code, timeout=30)
    return 'OK' in out
```

## Critical: PID Staleness

The container's PID changes after any restart (`docker restart`, crash, systemd restart). Always re-query the PID immediately before each `nsenter` call. Do NOT cache the PID across operations that have a significant time gap between them.

```python
# WRONG — stale PID after long operation
pid = get_container_pid()
s3_download(pid, file1, tmp_path)    # may take 10+ minutes
s3_delete(pid, file1)                # MAY FAIL — container could have restarted

# RIGHT — fresh PID before each call
s3_download(get_container_pid(), file1, tmp_path)
# ... wait for upload ...
s3_delete(get_container_pid(), file1)
```

## When to Use vs Other Fixes

| Fix | Restart Required | Reliability | Use Case |
|-----|-----------------|-------------|----------|
| `docker restart <container>` | Yes — loses container state | Sometimes works | Quick test |
| `systemctl restart docker` | Yes — all containers restart | Usually works | Last resort |
| Container IP direct access | No | Depends on iptables | When docker bridge routing works |
| **nsenter** | **No** | **Always works** | **Best for automated pipelines** |

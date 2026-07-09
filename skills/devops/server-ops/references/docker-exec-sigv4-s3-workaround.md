# Docker Exec + AWS SigV4 S3 Workaround

When docker-proxy is broken (TCP connects, HTTP hangs) and the container only has `curl` (no Python/boto3), you can still access S3 by running `curl` inside the container via `docker exec` with AWS Signature V4 headers computed on the host.

## Pattern

Python on the host computes the SigV4 authorization header, then passes it to `docker exec curl` targeting `http://127.0.0.1:9000` (inside the container).

```
Host Python (SigV4 sign) → docker exec → Container curl → http://127.0.0.1:9000 → RustFS S3
```

## Advantages vs nsenter

| Approach | Requires | PID Staleness | Dependencies |
|----------|----------|---------------|--------------|
| nsenter | Host Python + boto3 | Must re-query PID each call | boto3 on host |
| **docker-exec SigV4** | **Host Python + stdlib** | **None** (PID queried once per `docker exec`) | **curl inside container, no Python needed** |

## Implementation

### S3 List Objects (AWS SigV4)

```python
import hmac, hashlib, json, subprocess, sys
from datetime import datetime, timezone
from urllib.parse import quote

ACCESS_KEY = "loops"
SECRET_KEY = "RustFS_Loops_59074cc7c773"
REGION = "us-east-1"
BUCKET = "usadisk-videos"
S3_ENDPOINT = "http://127.0.0.1:9000"
CONTAINER = "rustfs-container"

def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()

def hmac_sha256(key: bytes, msg: str) -> bytes:
    return hmac.new(key, msg.encode(), hashlib.sha256).digest()

def get_signing_key(secret_key: str, date_short: str) -> bytes:
    k = hmac_sha256(f"AWS4{secret_key}".encode(), date_short)
    k = hmac_sha256(k, REGION)
    k = hmac_sha256(k, "s3")
    return hmac_sha256(k, "aws4_request")

def sign_v4(method, path, qs, headers, payload_hash, date_short, amz_date):
    sorted_hdrs = sorted(headers.items(), key=lambda x: x[0].lower())
    canonical_hdrs = "".join(f"{k.lower()}:{v.strip()}\n" for k, v in sorted_hdrs)
    signed_hdrs = ";".join(k.lower() for k, _ in sorted_hdrs)
    cr = f"{method}\n{path}\n{qs}\n{canonical_hdrs}\n{signed_hdrs}\n{payload_hash}"
    scope = f"{date_short}/{REGION}/s3/aws4_request"
    sts = f"AWS4-HMAC-SHA256\n{amz_date}\n{scope}\n{sha256_hex(cr.encode())}"
    sig = hmac_sha256(get_signing_key(SECRET_KEY, date_short), sts).hex()
    return f"AWS4-HMAC-SHA256 Credential={ACCESS_KEY}/{scope}, SignedHeaders={signed_hdrs}, Signature={sig}"

def docker_curl(url, method="GET", headers=None, body=None, timeout=30):
    """Run curl via docker exec inside the container."""
    cmd = ["docker", "exec", CONTAINER, "curl", "-s", "-w", "\n%{http_code}",
           "-X", method, "--max-time", str(timeout)]
    for k, v in (headers or {}).items():
        cmd += ["-H", f"{k}: {v}"]
    if body:
        cmd += ["--data-binary", "@-"]
    cmd.append(url)
    result = subprocess.run(cmd, input=body, capture_output=True, text=True, timeout=timeout + 10)
    lines = result.stdout.strip().split("\n")
    status = int(lines[-1])
    body = "\n".join(lines[:-1])
    return status, body

def list_objects(max_keys=1000):
    now = datetime.now(timezone.utc)
    amz_date = now.strftime("%Y%m%dT%H%M%SZ")
    date_short = now.strftime("%Y%m%d")
    path = f"/{BUCKET}/"
    qs = f"list-type=2&max-keys={max_keys}"
    payload_hash = sha256_hex(b"")
    headers = {"Host": "127.0.0.1:9000", "x-amz-date": amz_date,
               "x-amz-content-sha256": payload_hash}
    headers["Authorization"] = sign_v4("GET", path, qs, headers, payload_hash, date_short, amz_date)
    
    status, body = docker_curl(f"{S3_ENDPOINT}{path}?{qs}", headers=headers)
    if status != 200:
        return []
    # Parse XML ListObjectsV2 response
    import xml.etree.ElementTree as ET
    ns = {"s3": "http://s3.amazonaws.com/doc/2006-03-01/"}
    files = []
    for obj in ET.fromstring(body).findall(".//s3:Contents", ns):
        key = obj.find("s3:Key", ns)
        size = obj.find("s3:Size", ns)
        if key is not None and key.text.endswith(".mp4"):
            files.append({"Name": key.text, "Size": int(size.text or 0)})
    return files

def delete_object(key):
    now = datetime.now(timezone.utc)
    amz_date = now.strftime("%Y%m%dT%H%M%SZ")
    date_short = now.strftime("%Y%m%d")
    path = f"/{BUCKET}/{quote(key, safe='')}"
    payload_hash = sha256_hex(b"")
    headers = {"Host": "127.0.0.1:9000", "x-amz-date": amz_date,
               "x-amz-content-sha256": payload_hash}
    headers["Authorization"] = sign_v4("DELETE", path, "", headers, payload_hash, date_short, amz_date)
    status, _ = docker_curl(f"{S3_ENDPOINT}{path}", method="DELETE", headers=headers, timeout=15)
    return status in (204, 200)

def download_object(key, local_path, timeout=600):
    """Download via docker exec curl → docker cp"""
    now = datetime.now(timezone.utc)
    amz_date = now.strftime("%Y%m%dT%H%M%SZ")
    date_short = now.strftime("%Y%m%d")
    path = f"/{BUCKET}/{quote(key, safe='')}"
    payload_hash = sha256_hex(b"")
    headers = {"Host": "127.0.0.1:9000", "x-amz-date": amz_date,
               "x-amz-content-sha256": payload_hash}
    headers["Authorization"] = sign_v4("GET", path, "", headers, payload_hash, date_short, amz_date)
    
    # Download to temp file inside container
    tmp = f"/tmp/{key}"
    url = f"{S3_ENDPOINT}{path}"
    cmd = ["docker", "exec", CONTAINER, "curl", "-s", "-o", tmp, "--max-time", str(timeout)]
    for k, v in headers.items():
        cmd += ["-H", f"{k}: {v}"]
    cmd.append(url)
    
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout + 10)
    if r.returncode != 0:
        return False
    
    # Copy out and clean up
    subprocess.run(["docker", "cp", f"{CONTAINER}:{tmp}", str(local_path)], capture_output=True, timeout=30)
    subprocess.run(["docker", "exec", CONTAINER, "rm", "-f", tmp], capture_output=True, timeout=10)
    return local_path.exists() and local_path.stat().st_size > 0
```

## Pitfalls

- **XML namespace parsing**: S3 ListObjectsV2 XML response uses `http://s3.amazonaws.com/doc/2006-03-01/` namespace. Use `ns = {"s3": "..."}` and `.findall(".//s3:Contents", ns)`.
- **Payload hash**: For GET/DELETE with no body, use `sha256_hex(b"")`. For PUT, hash the actual request body.
- **URL encoding**: Keys with spaces/special chars need `urllib.parse.quote(key, safe="")`.
- **`docker exec` overhead**: Each call starts a new container process. Batch operations when possible.
- **Container not guaranteed to have curl**: Check first: `docker exec <container> which curl`. Alpine images may need `apk add curl`.
- **PID isn't needed**: Unlike `nsenter`, this approach doesn't use the container PID — no staleness issues.

#!/usr/bin/env python3
"""
S3 helper for rustfs: uses docker exec + curl inside the container to bypass
docker-proxy/networking issues on the host.

All S3 API calls go through: docker exec rustfs-container curl http://127.0.0.1:9000/...
with proper AWS SigV4 signing computed in Python on the host.
"""
import json
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path

# ── Config ──────────────────────────────────────────────────────────────
S3_ENDPOINT = "http://127.0.0.1:9000"
ACCESS_KEY = "loops"
SECRET_KEY = "RustFS_Loops_59074cc7c773"
REGION = "us-east-1"
BUCKET = "usadisk-videos"
CONTAINER = "rustfs-container"
SERVICE = "s3"


def amz_date_now() -> tuple[str, str]:
    """Return (amz_date, amz_date_short) like '20230608T102030Z', '20230608'"""
    now = datetime.now(timezone.utc)
    return now.strftime("%Y%m%dT%H%M%SZ"), now.strftime("%Y%m%d")


def sha256_hex(data: bytes) -> str:
    import hashlib
    return hashlib.sha256(data).hexdigest()


def hmac_sha256(key: bytes, msg: str) -> bytes:
    import hmac
    import hashlib
    return hmac.new(key, msg.encode("utf-8"), hashlib.sha256).digest()


def get_signing_key(secret_key: str, date_short: str) -> bytes:
    k1 = hmac_sha256(f"AWS4{secret_key}".encode("utf-8"), date_short)
    k2 = hmac_sha256(k1, REGION)
    k3 = hmac_sha256(k2, SERVICE)
    k4 = hmac_sha256(k3, "aws4_request")
    return k4


def sign_v4(method: str, path: str, query_string: str, headers: dict,
            payload_hash: str, date_short: str, amz_date: str) -> str:
    """Compute AWS SigV4 Authorization header."""
    # Canonical request
    canonical_uri = path
    canonical_qs = query_string
    # Sort headers by lowercase key
    sorted_headers = sorted(headers.items(), key=lambda x: x[0].lower())
    canonical_headers = "".join(f"{k.lower()}:{v.strip()}\n" for k, v in sorted_headers)
    signed_headers = ";".join(k.lower() for k, _ in sorted_headers)

    canonical_request = f"{method}\n{canonical_uri}\n{canonical_qs}\n{canonical_headers}\n{signed_headers}\n{payload_hash}"

    # String to sign
    credential_scope = f"{date_short}/{REGION}/{SERVICE}/aws4_request"
    string_to_sign = f"AWS4-HMAC-SHA256\n{amz_date}\n{credential_scope}\n{sha256_hex(canonical_request.encode('utf-8'))}"

    # Signature
    signing_key = get_signing_key(SECRET_KEY, date_short)
    signature = hmac_sha256(signing_key, string_to_sign).hex()

    return f"AWS4-HMAC-SHA256 Credential={ACCESS_KEY}/{credential_scope}, SignedHeaders={signed_headers}, Signature={signature}"


def docker_exec_curl(url: str, method: str = "GET", headers: dict = None,
                     body: bytes = None, timeout: int = 30) -> tuple[int, str, str]:
    """Run curl via docker exec inside the container."""
    curl_cmd = ["docker", "exec", CONTAINER, "curl", "-s", "-w", "\n%{http_code}",
                "-X", method, "--max-time", str(timeout)]
    for k, v in (headers or {}).items():
        curl_cmd += ["-H", f"{k}: {v}"]
    if body:
        # Write body to temp file to avoid shell escaping issues
        # Actually use curl's --data-binary with stdin
        pass  # handled below
    curl_cmd.append(url)

    result = subprocess.run(curl_cmd, input=body, capture_output=True, text=True, timeout=timeout + 10)
    if result.returncode != 0:
        return -1, "", result.stderr

    # Last line is HTTP status code
    lines = result.stdout.strip().split("\n")
    if len(lines) < 2:
        return -1, "", f"Unexpected output: {result.stdout[:200]}"
    try:
        status = int(lines[-1])
        response_body = "\n".join(lines[:-1])
    except ValueError:
        return -1, "", f"Could not parse status: {lines[-1]}"

    return status, response_body, result.stderr


def list_objects(max_keys: int = 1000) -> list[dict]:
    """List .mp4 files in the S3 bucket."""
    amz_date, date_short = amz_date_now()
    path = f"/{BUCKET}/"
    query = f"list-type=2&max-keys={max_keys}"

    headers = {
        "Host": f"{BUCKET}.s3.{REGION}.amazonaws.com",  # virtual-hosted style
        "x-amz-date": amz_date,
    }
    # Use path-style for rustfs
    headers["Host"] = "127.0.0.1:9000"

    payload_hash = sha256_hex(b"")
    headers["x-amz-content-sha256"] = payload_hash

    auth = sign_v4("GET", path, query, headers, payload_hash, date_short, amz_date)
    headers["Authorization"] = auth

    url = f"{S3_ENDPOINT}{path}?{query}"
    status, body, err = docker_exec_curl(url, headers=headers, timeout=30)

    if status != 200:
        print(f"S3 list error: HTTP {status}: {body[:200]}", file=sys.stderr)
        return []

    # Parse XML response
    try:
        root = ET.fromstring(body)
    except ET.ParseError as e:
        print(f"XML parse error: {e}\nBody: {body[:300]}", file=sys.stderr)
        return []

    ns = {"s3": "http://s3.amazonaws.com/doc/2006-03-01/"}
    files = []
    for obj in root.findall(".//s3:Contents", ns):
        key_el = obj.find("s3:Key", ns)
        size_el = obj.find("s3:Size", ns)
        if key_el is not None:
            name = key_el.text
            size = int(size_el.text) if size_el is not None else 0
            if name.endswith(".mp4"):
                files.append({"Name": name, "Size": size})

    return files


def delete_object(key: str) -> bool:
    """Delete an object from S3."""
    from urllib.parse import quote
    amz_date, date_short = amz_date_now()
    encoded_key = quote(key, safe="")
    path = f"/{BUCKET}/{encoded_key}"
    query = ""

    headers = {
        "Host": "127.0.0.1:9000",
        "x-amz-date": amz_date,
    }
    payload_hash = sha256_hex(b"")
    headers["x-amz-content-sha256"] = payload_hash

    auth = sign_v4("DELETE", path, query, headers, payload_hash, date_short, amz_date)
    headers["Authorization"] = auth

    url = f"{S3_ENDPOINT}{path}"
    status, body, err = docker_exec_curl(url, method="DELETE", headers=headers, timeout=15)

    if status in (204, 200):
        return True
    print(f"S3 delete error: HTTP {status}: {body[:200]}", file=sys.stderr)
    return False


def download_object(key: str, local_path: Path, timeout: int = 600) -> bool:
    """Download an object from S3 using docker cp."""
    amz_date, date_short = amz_date_now()
    from urllib.parse import quote
    encoded_key = quote(key, safe="")
    path = f"/{BUCKET}/{encoded_key}"

    headers = {
        "Host": "127.0.0.1:9000",
        "x-amz-date": amz_date,
    }
    payload_hash = sha256_hex(b"")
    headers["x-amz-content-sha256"] = payload_hash

    auth = sign_v4("GET", path, "", headers, payload_hash, date_short, amz_date)
    headers["Authorization"] = auth

    url = f"{S3_ENDPOINT}{path}"

    # Download via docker exec curl inside container, save to a temp path in container
    container_tmp = f"/tmp/{key}"
    curl_cmd = [
        "docker", "exec", CONTAINER, "curl", "-s", "-o", container_tmp,
        "--max-time", str(timeout),
        "-X", "GET",
    ]
    for k, v in headers.items():
        curl_cmd += ["-H", f"{k}: {v}"]
    curl_cmd.append(url)

    result = subprocess.run(curl_cmd, capture_output=True, text=True, timeout=timeout + 10)
    if result.returncode != 0:
        print(f"S3 download error (curl): {result.stderr[:200]}", file=sys.stderr)
        return False

    # Copy from container to host
    cp_result = subprocess.run(
        ["docker", "cp", f"{CONTAINER}:{container_tmp}", str(local_path)],
        capture_output=True, text=True, timeout=30
    )
    if cp_result.returncode != 0:
        print(f"S3 download error (docker cp): {cp_result.stderr[:200]}", file=sys.stderr)
        return False

    # Clean up temp file in container
    subprocess.run(["docker", "exec", CONTAINER, "rm", "-f", container_tmp],
                   capture_output=True, timeout=10)

    return local_path.exists() and local_path.stat().st_size > 0


if __name__ == "__main__":
    # Test
    action = sys.argv[1] if len(sys.argv) > 1 else "list"
    if action == "list":
        files = list_objects(10)
        print(f"Found {len(files)} files:")
        for f in files:
            print(f"  {f['Name']} ({f['Size']/1024/1024:.0f} MB)")
    elif action == "delete" and len(sys.argv) > 2:
        ok = delete_object(sys.argv[2])
        print(f"Delete {'OK' if ok else 'FAILED'}")
    elif action == "download" and len(sys.argv) > 3:
        ok = download_object(sys.argv[2], Path(sys.argv[3]))
        print(f"Download {'OK' if ok else 'FAILED'}")

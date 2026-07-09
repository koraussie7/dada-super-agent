#!/usr/bin/env python3
"""
DM Upload Pipeline v3 — Fixed for RustFS docker-proxy bug
Uses nsenter to access S3 via container's network namespace.
Re-queries container PID on each operation (container may restart).
"""
import json, os, subprocess, sys, time
from datetime import datetime, timezone
from pathlib import Path

S3_REMOTE = "rustfs:usadisk-videos"
MAX_UPLOADS = 3
UPLOAD_DELAY = 10
LOG_FILE = Path("/root/.hermes/scripts/dm_upload_v3.log")
STATE_FILE = Path("/root/.hermes/data/dm_upload_v3_state.json")
TEMP_DIR = Path("/tmp/dm-uploads")

DM_CLIENT_ID = "218c6f92adb957144f34"
DM_CLIENT_SECRET = "e1f6924c62a84c25b3a9eae8f7b5da781595b71a"
DM_USERNAME = "buldak747@gmail.com"
DM_PASSWORD = "Interpia_3337"


def get_container_pid() -> str:
    r = subprocess.run(
        ["docker", "inspect", "--format", "{{.State.Pid}}", "rustfs-container"],
        capture_output=True, text=True, timeout=10
    )
    return r.stdout.strip()


def log(msg: str):
    ts = time.strftime("%Y-%m-%d %H:%M:%S")
    line = f"[{ts}] {msg}"
    print(line, flush=True)
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    with LOG_FILE.open("a") as f:
        f.write(line + "\n")


def nsenter_python(code: str, timeout=120) -> str:
    """Run Python code inside the container's network namespace."""
    pid = get_container_pid()
    cmd = ["nsenter", "-t", pid, "-n", "python3", "-c", code]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    if r.returncode != 0:
        raise RuntimeError(f"nsenter (pid={pid}) exit {r.returncode}: {r.stderr[:500]}")
    return r.stdout.strip()


def get_access_token() -> str | None:
    env_token = os.environ.get("DM_USER_TOKEN", "")
    if env_token:
        try:
            r = subprocess.run(["curl", "-s", "-o", "/dev/null", "-w", "%{http_code}",
                               "-H", f"Authorization: Bearer {env_token}",
                               "https://api.dailymotion.com/me"],
                              capture_output=True, text=True, timeout=10)
            if r.stdout.strip() == "200":
                log("✓ DM_USER_TOKEN from env")
                return env_token
        except Exception:
            pass
        log("DM_USER_TOKEN expired")

    log("Dailymotion password grant 토큰 발급 중...")
    r = subprocess.run(["curl", "-s", "-X", "POST",
                       "-d", f"client_id={DM_CLIENT_ID}",
                       "-d", f"client_secret={DM_CLIENT_SECRET}",
                       "-d", f"username={DM_USERNAME}",
                       "-d", f"password={DM_PASSWORD}",
                       "-d", "grant_type=password",
                       "-d", "scope=manage_videos",
                       "https://api.dailymotion.com/oauth/token"],
                      capture_output=True, text=True, timeout=30)
    if r.returncode != 0:
        log(f"curl failed: {r.stderr[:200]}")
        return None
    try:
        data = json.loads(r.stdout)
    except json.JSONDecodeError:
        log(f"JSON parse failed: {r.stdout[:200]}")
        return None
    if "access_token" not in data:
        log(f"No access_token: {json.dumps(data)[:200]}")
        return None
    log(f"✓ Password grant OK")
    return data["access_token"]


def get_s3_files() -> list[dict]:
    """List S3 files using boto3 through nsenter (container's netns)."""
    code = """
import json, boto3, botocore
client = boto3.client('s3',
    endpoint_url='http://localhost:9000',
    aws_access_key_id='loops',
    aws_secret_access_key='RustFS_Loops_59074cc7c773',
    config=botocore.client.Config(signature_version='s3v4'),
    region_name='us-east-1'
)
objs = client.list_objects_v2(Bucket='usadisk-videos')
files = []
for o in objs.get('Contents', []):
    size = client.head_object(Bucket='usadisk-videos', Key=o['Key'])['ContentLength']
    files.append({'Name': o['Key'], 'Size': size})
print(json.dumps(files))
"""
    try:
        out = nsenter_python(code, timeout=60)
        return json.loads(out)
    except Exception as e:
        log(f"S3 listing failed: {e}")
        return []


def s3_download(s3_name: str, local_path: Path) -> bool:
    """Download file from S3 using boto3 through nsenter."""
    local_path.parent.mkdir(parents=True, exist_ok=True)
    escaped_name = json.dumps(s3_name)
    code = (
        "import sys, boto3, botocore\n"
        "client = boto3.client('s3',\n"
        "    endpoint_url='http://localhost:9000',\n"
        "    aws_access_key_id='loops',\n"
        "    aws_secret_access_key='RustFS_Loops_59074cc7c773',\n"
        "    config=botocore.client.Config(signature_version='s3v4'),\n"
        "    region_name='us-east-1'\n"
        ")\n"
        f"body = client.get_object(Bucket='usadisk-videos', Key={escaped_name})['Body'].read()\n"
        "sys.stdout.buffer.write(body)\n"
    )
    try:
        r = subprocess.run(
            ["nsenter", "-t", get_container_pid(), "-n", "python3", "-c", code],
            capture_output=True, timeout=900
        )
        if r.returncode != 0:
            log(f"  nsenter download failed: {r.stderr[:200]}")
            return False
        local_path.write_bytes(r.stdout)
        ok = local_path.exists() and local_path.stat().st_size > 0
        if ok:
            log(f"  ✓ 다운로드 완료: {local_path.stat().st_size / 1024 / 1024:.0f} MB")
        else:
            log(f"  ✗ 다운로드 결과 파일 없음/크기 0")
        return ok
    except Exception as e:
        log(f"  S3 다운로드 실패 ({s3_name}): {e}")
        return False


def s3_delete(s3_name: str) -> bool:
    """Delete file from S3 using boto3 through nsenter."""
    escaped_name = json.dumps(s3_name)
    code = (
        "import boto3, botocore\n"
        "client = boto3.client('s3',\n"
        "    endpoint_url='http://localhost:9000',\n"
        "    aws_access_key_id='loops',\n"
        "    aws_secret_access_key='RustFS_Loops_59074cc7c773',\n"
        "    config=botocore.client.Config(signature_version='s3v4'),\n"
        "    region_name='us-east-1'\n"
        ")\n"
        f"client.delete_object(Bucket='usadisk-videos', Key={escaped_name})\n"
        "print('OK')\n"
    )
    try:
        out = nsenter_python(code, timeout=30)
        log(f"✓ S3 삭제 완료: {s3_name}")
        return True
    except Exception as e:
        log(f"⚠️ S3 삭제 실패 ({s3_name}): {e}")
        return False


def upload_to_dm(access_token: str, filepath: Path, title: str) -> dict:
    size_mb = filepath.stat().st_size / (1024 * 1024)
    log(f"  DM 업로드 중... ({size_mb:.0f} MB)")

    channel = "news"
    name_lower = title.lower()
    if any(k in name_lower for k in ["드라마", "drama", "특집"]):
        channel = "tv"
    elif any(k in name_lower for k in ["예능", "연애", "참견"]):
        channel = "fun"

    if len(title) > 120:
        title = title[:117] + "..."

    result = subprocess.run(
        ["curl", "-s", "-X", "POST",
         "-H", f"Authorization: Bearer {access_token}",
         "-F", f"file=@{filepath};type=video/mp4",
         "-F", f"title={title}",
         "-F", f"channel={channel}",
         "-F", "published=true",
         "-F", "is_created_for_kids=false",
         "https://api.dailymotion.com/videos"],
        capture_output=True, text=True, timeout=900
    )

    if result.returncode != 0:
        return {"status": "failed", "error": f"curl exit {result.returncode}: {result.stderr[:200]}"}

    try:
        data = json.loads(result.stdout)
    except json.JSONDecodeError:
        err_preview = result.stdout[:200].replace("\n", " ")
        return {"status": "failed", "error": f"JSON parse failed: {err_preview}"}

    if "id" in data:
        dm_id = data["id"]
        return {
            "status": "success",
            "dm_id": dm_id,
            "dm_url": f"https://www.dailymotion.com/video/{dm_id}",
            "title": title,
            "channel": channel,
            "size_mb": round(size_mb, 1),
        }

    error_msg = data.get("error", {}).get("message", str(data))
    error_code = data.get("error", {}).get("code", "?")
    return {"status": "failed", "error_code": error_code, "error_message": error_msg}


def get_title_from_filename(fname: str) -> str:
    title = Path(fname).stem
    title = title.replace("_", " ").replace("-", " ").strip()
    title = " ".join(title.split())
    return title


def load_state() -> dict:
    if STATE_FILE.exists():
        try:
            return json.loads(STATE_FILE.read_text())
        except Exception:
            pass
    return {"uploaded": {}, "failed": {}, "last_rate_limit": None}


def save_state(state: dict):
    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    STATE_FILE.write_text(json.dumps(state, indent=2, ensure_ascii=False))


def main():
    log("=== DM Upload Pipeline v3 (nsenter fix) 시작 ===")
    TEMP_DIR.mkdir(parents=True, exist_ok=True)

    token = get_access_token()
    if not token:
        log("토큰 발급 실패 - 중단")
        print("❌ DM Upload v3: 토큰 발급 실패")
        return

    s3_files = get_s3_files()
    if not s3_files:
        log("S3에 .mp4 파일 없음 또는 목록 조회 실패")
        print("[SILENT]")
        return

    log(f"S3에 .mp4 파일 {len(s3_files)}개 발견")
    s3_files.sort(key=lambda f: f.get("Size", 0))

    state = load_state()
    uploaded_map = state.get("uploaded", {})
    failed_map = state.get("failed", {})

    # Rate limit cooldown (10 min)
    if state.get("last_rate_limit"):
        elapsed = (datetime.now(timezone.utc) - datetime.fromisoformat(state["last_rate_limit"])).total_seconds()
        if elapsed < 600:
            remaining = int(600 - elapsed)
            log(f"⏳ Rate limit cooldown: {remaining}s 남음")
            print("[SILENT]")
            return

    # Filter new files
    new_files = []
    for f in s3_files:
        fname = f["Name"]
        if fname in uploaded_map:
            continue
        if fname in failed_map and failed_map[fname].get("retry_count", 0) >= 3:
            continue
        new_files.append(f)

    if not new_files:
        log("새 파일 없음")
        print("[SILENT]")
        return

    log(f"처리할 새 파일: {len(new_files)}개")
    for f in new_files[:MAX_UPLOADS]:
        log(f"  • {f['Name']} ({f['Size']/1024/1024:.0f} MB)")

    results = {"success": 0, "failed": 0, "rate_limited": 0}
    uploaded_count = 0

    for file_info in new_files:
        if uploaded_count >= MAX_UPLOADS:
            log(f"⏸ max {MAX_UPLOADS} 도달")
            break

        fname = file_info["Name"]
        size_mb = file_info["Size"] / (1024 * 1024)
        title = get_title_from_filename(fname)

        # Files over 2GB likely fail
        if size_mb > 2000:
            log(f"  ⏭️ 파일 너무 큼 ({size_mb:.0f} MB)")
            failed_map[fname] = {"retry_count": 3, "last_error": "too large",
                                 "last_attempt": datetime.now(timezone.utc).isoformat()}
            continue

        log(f"\n{'─'*50}")
        log(f"처리: {fname} ({size_mb:.0f} MB)")

        temp_path = TEMP_DIR / fname
        log(f"  📥 S3 다운로드 중 (nsenter)...")

        # Skip 0-byte files (empty/broken)
        if file_info["Size"] == 0:
            log(f"  ⏭️ 파일 크기 0 (빈 파일)")
            failed_map[fname] = {"retry_count": 3, "last_error": "zero byte file",
                                 "last_attempt": datetime.now(timezone.utc).isoformat()}
            results["failed"] += 1
            continue

        if not s3_download(fname, temp_path):
            log(f"  ✗ S3 다운로드 실패")
            failed_map[fname] = {"retry_count": failed_map.get(fname, {}).get("retry_count", 0) + 1,
                                 "last_error": "S3 download failed",
                                 "last_attempt": datetime.now(timezone.utc).isoformat()}
            save_state({"uploaded": uploaded_map, "failed": failed_map,
                        "last_rate_limit": state.get("last_rate_limit")})
            results["failed"] += 1
            continue

        result = upload_to_dm(token, temp_path, title)

        if result["status"] == "success":
            uploaded_map[fname] = {
                "dm_id": result["dm_id"], "dm_url": result["dm_url"],
                "title": result["title"], "channel": result["channel"],
                "size_mb": result["size_mb"], "time": time.strftime("%Y-%m-%d %H:%M:%S"),
            }
            failed_map.pop(fname, None)
            results["success"] += 1
            uploaded_count += 1
            log(f"  ✓ DM 업로드 성공: {result['dm_url']}")
            s3_delete(fname)
        elif "rate" in str(result.get("error_message", "")).lower() or result.get("error_code") in (403, 429):
            state["last_rate_limit"] = datetime.now(timezone.utc).isoformat()
            results["rate_limited"] += 1
            retry_count = failed_map.get(fname, {}).get("retry_count", 0) + 1
            failed_map[fname] = {"retry_count": retry_count,
                                 "last_error": f"rate_limit ({result.get('error_message','')})",
                                 "last_attempt": datetime.now(timezone.utc).isoformat()}
            log(f"  ⏸ Rate limited. 중단 (파일: {fname}, 재시도: {retry_count}).")
            temp_path.unlink(missing_ok=True)
            log(f"  🗑️ Temp 삭제")
            save_state({"uploaded": uploaded_map, "failed": failed_map,
                        "last_rate_limit": state["last_rate_limit"]})
            break
        else:
            error_str = result.get("error_message", result.get("error", "unknown"))
            log(f"  ✗ DM 업로드 실패: {error_str}")
            failed_map[fname] = {"retry_count": failed_map.get(fname, {}).get("retry_count", 0) + 1,
                                 "last_error": error_str,
                                 "last_attempt": datetime.now(timezone.utc).isoformat()}
            results["failed"] += 1

        temp_path.unlink(missing_ok=True)
        log(f"  🗑️ Temp 삭제")
        state["uploaded"] = uploaded_map
        state["failed"] = failed_map
        save_state(state)
        time.sleep(UPLOAD_DELAY)

    # Summary
    u = results["success"]
    f = results["failed"]
    r = results["rate_limited"]

    if u == 0 and r == 0:
        print("[SILENT]")
        return

    total_remaining = len(s3_files) - len(uploaded_map)
    print(f"📤 DM Upload v3 완료 — 업로드: {u}개, 실패: {f}개, rate_limit: {r}개")
    print(f"  DM 누적: {len(uploaded_map)}개, S3 남음: {total_remaining}개")
    if r > 0:
        print(f"  ⚠️ Rate limit 도달 — 10분 후 재시도 필요")
    log(f"=== DM Upload v3 종료 (성공={u}, 실패={f}, rate_limit={r}) ===")


if __name__ == "__main__":
    main()

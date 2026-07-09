#!/usr/bin/env python3
"""
DM Upload Pipeline v3
S3(rustfs:usadisk-videos/) → Dailymotion external URL upload (no local download)

1. S3에서 DM에 없는 .mp4 확인
2. Dailymotion 외부URL 등록 (POST /videos with url= parameter)
   URL pattern: https://universe.privseai.com/s3/videos/{url_encoded_filename}
   (redirects to dadatube.privseai.com, serves the file directly)
3. 등록 완료 시 S3에서 삭제
4. 최대 5개/회 (rate limit 방지), 결과 요약

Fallback: if URL upload fails, try download + multipart upload.

Rate limit handling: 10분 cooldown, 최대 3회 재시도.
"""

import json
import os
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote

# ── Config ──────────────────────────────────────────────────────────────
S3_REMOTE = "rustfs:usadisk-videos"
MAX_UPLOADS = 5
UPLOAD_DELAY = 15
LOG_FILE = Path("/root/.hermes/scripts/dm_upload_v3.log")
STATE_FILE = Path("/root/.hermes/data/dm_upload_v3_state.json")
TEMP_DIR = Path("/tmp/dm-uploads")

# DM API credentials (same as v2)
DM_CLIENT_ID = "218c6f92adb957144f34"
DM_CLIENT_SECRET = "e1f6924c62a84c25b3a9eae8f7b5da781595b71a"
DM_USERNAME = "buldak747@gmail.com"
DM_PASSWORD = "Interpia_3337"


def log(msg: str):
    ts = time.strftime("%Y-%m-%d %H:%M:%S")
    line = f"[{ts}] {msg}"
    print(line, flush=True)
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    with LOG_FILE.open("a") as f:
        f.write(line + "\n")


def run(cmd: list, **kwargs) -> str:
    result = subprocess.run(cmd, capture_output=True, text=True,
                           timeout=kwargs.pop("timeout", 120), **kwargs)
    if result.returncode != 0:
        raise RuntimeError(f"Exit {result.returncode}: {result.stderr[:300]}")
    return result.stdout.strip()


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
    log("✓ Password grant OK")
    return data["access_token"]


def get_s3_files() -> list[dict]:
    out = run(["rclone", "lsjson", S3_REMOTE])
    files = json.loads(out)
    return [f for f in files if f["Name"].endswith(".mp4")]


def s3_download(s3_name: str, local_path: Path) -> bool:
    try:
        r = subprocess.run(["rclone", "copyto", f"{S3_REMOTE}/{s3_name}", str(local_path)],
                          capture_output=True, text=True, timeout=1200)
        return local_path.exists() and local_path.stat().st_size > 0
    except Exception as e:
        log(f"S3 다운로드 실패 ({s3_name}): {e}")
        return False


def s3_delete(s3_name: str) -> bool:
    try:
        run(["rclone", "deletefile", f"{S3_REMOTE}/{s3_name}"])
        log(f"✓ S3 삭제 완료: {s3_name}")
        return True
    except Exception as e:
        log(f"⚠️ S3 삭제 실패 ({s3_name}): {e}")
        return False


def get_external_url(s3_name: str) -> str:
    """Build the publicly-accessible URL for an S3 video file."""
    encoded = quote(s3_name)
    return f"https://universe.privseai.com/s3/videos/{encoded}"


def _guess_channel(title: str) -> str:
    name_lower = title.lower()
    if any(k in name_lower for k in ["드라마", "drama", "특집"]):
        return "tv"
    if any(k in name_lower for k in ["예능", "연애", "참견"]):
        return "fun"
    return "news"


def _dm_post_json(access_token: str, payload: dict, timeout: int = 120) -> dict:
    """POST to Dailymotion API with JSON body."""
    import json
    payload_bytes = json.dumps(payload).encode("utf-8")
    result = subprocess.run(
        ["curl", "-s", "-X", "POST",
         "-H", f"Authorization: Bearer {access_token}",
         "-H", "Content-Type: application/json",
         "-d", json.dumps(payload)],
        capture_output=True, text=True, timeout=timeout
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
            "title": data.get("title", ""),
            "channel": data.get("channel", ""),
        }

    error_msg = data.get("error", {}).get("message", str(data))
    error_code = data.get("error", {}).get("code", "?")
    return {"status": "failed", "error_code": error_code, "error_message": error_msg}


def upload_to_dm_url(access_token: str, s3_name: str, title: str) -> dict:
    """Upload to Dailymotion via external URL (no local download)."""
    log(f"  DM 외부URL 등록 중... ({s3_name})")

    channel = _guess_channel(title)

    if len(title) > 120:
        title = title[:117] + "..."

    video_url = get_external_url(s3_name)
    log(f"  URL: {video_url}")

    payload = {
        "url": video_url,
        "title": title,
        "channel": channel,
        "published": True,
        "is_created_for_kids": False,
    }
    return _dm_post_json(access_token, payload)


def upload_to_dm_multipart(access_token: str, filepath: Path, title: str) -> dict:
    """Fallback: upload via multipart POST (download + upload)."""
    size_mb = filepath.stat().st_size / (1024 * 1024)
    log(f"  DM multipart 업로드 중... ({size_mb:.0f} MB)")

    channel = _guess_channel(title)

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

    error_msg = data.get("error", {}).get("message", "")
    if not error_msg:
        error_msg = str(data)[:300]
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
    log("=== DM Upload Pipeline v3 시작 (external URL upload) ===")
    TEMP_DIR.mkdir(parents=True, exist_ok=True)

    token = get_access_token()
    if not token:
        log("토큰 발급 실패 - 중단")
        print("❌ DM Upload v3: 토큰 발급 실패")
        return

    s3_files = get_s3_files()
    if not s3_files:
        log("S3에 .mp4 파일 없음")
        print("[SILENT]")
        return

    log(f"S3에 .mp4 파일 {len(s3_files)}개 발견")
    s3_files.sort(key=lambda f: f.get("Size", 0))

    state = load_state()
    uploaded_map = state.get("uploaded", {})
    failed_map = state.get("failed", {})

    # Rate limit cooldown check
    # DM API: ~4 uploads/day per account. Cooldown is ~1h or daily reset.
    # Use exponential: start at 10min, grows if rate limits persist.
    COOLDOWN_SHORT = 600    # 10 min (between upload batches within same hour)
    COOLDOWN_LONG = 3600    # 60 min (daily quota hit)
    cooldown = COOLDOWN_SHORT

    # Check daily upload count
    today_uploads = [url for name, url in uploaded_map.items()
                     if url.get("time", "").startswith(time.strftime("%Y-%m-%d"))]
    daily_limit = 4
    uploaded_today = sum(1 for name, info in uploaded_map.items()
                         if info.get("time", "").startswith(time.strftime("%Y-%m-%d")))

    if uploaded_today >= daily_limit:
        log(f"⏸ 오늘 업로드 한도 도달 ({uploaded_today}/{daily_limit}) — 다음 날짜로 대기")
        print("[SILENT]")
        return

    if state.get("last_rate_limit"):
        rate_ts = datetime.fromisoformat(state["last_rate_limit"])
        elapsed = (datetime.now(timezone.utc) - rate_ts).total_seconds()
        if elapsed < COOLDOWN_SHORT:
            remaining = int(COOLDOWN_SHORT - elapsed)
            log(f"⏳ Rate limit cooldown: {remaining}s 남음")
            print("[SILENT]")
            return
        # If rate limit happened >COOLDOWN_SHORT ago but we're still hitting it,
        # it's a daily quota. Mark today as full.
        if elapsed < COOLDOWN_LONG and uploaded_today > 0:
            log(f"⏳ Rate limit persists after {int(elapsed)}s — likely daily quota. 대기.")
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

        # Files over 2GB likely fail at external URL serving
        if size_mb > 2000:
            log(f"  ⏭️ 파일 너무 큼 ({size_mb:.0f} MB) — 2GB 초과")
            failed_map[fname] = {"retry_count": 3, "last_error": "too large", "last_attempt": datetime.now(timezone.utc).isoformat()}
            continue

        log(f"\n{'─'*50}")
        log(f"처리: {fname} ({size_mb:.0f} MB)")

        # Step 1: Try external URL upload (no download)
        result = upload_to_dm_url(token, fname, title)

        if result["status"] == "success":
            uploaded_map[fname] = {
                "dm_id": result["dm_id"], "dm_url": result["dm_url"],
                "title": result["title"], "channel": result["channel"],
                "size_mb": size_mb, "time": time.strftime("%Y-%m-%d %H:%M:%S"),
            }
            failed_map.pop(fname, None)
            results["success"] += 1
            uploaded_count += 1
            log(f"  ✓ DM 외부URL 등록 성공: {result['dm_url']}")
            s3_delete(fname)
            state["uploaded"] = uploaded_map
            state["failed"] = failed_map
            save_state(state)
            time.sleep(UPLOAD_DELAY)
            continue

        # Rate limited — stop entire batch
        if "rate" in str(result.get("error_message", "")).lower() or result.get("error_code") in (403, 429):
            state["last_rate_limit"] = datetime.now(timezone.utc).isoformat()
            results["rate_limited"] += 1
            retry_count = failed_map.get(fname, {}).get("retry_count", 0) + 1
            failed_map[fname] = {"retry_count": retry_count,
                                 "last_error": f"rate_limit ({result.get('error_message','')})",
                                 "last_attempt": datetime.now(timezone.utc).isoformat()}
            log(f"  ⏸ Rate limited. 중단 (파일: {fname}, 재시도: {retry_count}).")
            state["uploaded"] = uploaded_map
            state["failed"] = failed_map
            save_state(state)
            break

        # Step 2: URL upload failed (other reason) — try fallback multipart
        log(f"  ✗ DM 외부URL 등록 실패: {result.get('error_message', 'unknown')}")
        log(f"  🔄 Fallback: multipart upload 시도...")

        temp_path = TEMP_DIR / fname
        log(f"  📥 S3 다운로드 중...")
        if s3_download(fname, temp_path):
            result2 = upload_to_dm_multipart(token, temp_path, title)
            if result2["status"] == "success":
                uploaded_map[fname] = {
                    "dm_id": result2["dm_id"], "dm_url": result2["dm_url"],
                    "title": result2["title"], "channel": result2["channel"],
                    "size_mb": size_mb, "time": time.strftime("%Y-%m-%d %H:%M:%S"),
                }
                failed_map.pop(fname, None)
                results["success"] += 1
                uploaded_count += 1
                log(f"  ✓ Fallback 업로드 성공: {result2['dm_url']}")
                s3_delete(fname)
            elif "rate" in str(result2.get("error_message", "")).lower() or result2.get("error_code") in (403, 429):
                state["last_rate_limit"] = datetime.now(timezone.utc).isoformat()
                results["rate_limited"] += 1
                log("  ⏸ Rate limited on fallback")
                failed_map[fname] = {"retry_count": failed_map.get(fname, {}).get("retry_count", 0) + 1,
                                     "last_error": f"rate_limit ({result2.get('error_message','')})",
                                     "last_attempt": datetime.now(timezone.utc).isoformat()}
                temp_path.unlink(missing_ok=True)
                state["uploaded"] = uploaded_map
                state["failed"] = failed_map
                save_state(state)
                break
            else:
                log(f"  ✗ Fallback 업로드도 실패: {result2.get('error_message', 'unknown')}")
                failed_map[fname] = {"retry_count": failed_map.get(fname, {}).get("retry_count", 0) + 1,
                                     "last_error": f"fallback: {result2.get('error_message', 'unknown')}",
                                     "last_attempt": datetime.now(timezone.utc).isoformat()}
                results["failed"] += 1
            temp_path.unlink(missing_ok=True)
        else:
            log("  ✗ S3 다운로드 실패 (fallback)")
            failed_map[fname] = {"retry_count": failed_map.get(fname, {}).get("retry_count", 0) + 1,
                                 "last_error": "S3 download failed (fallback)",
                                 "last_attempt": datetime.now(timezone.utc).isoformat()}
            results["failed"] += 1

        state["uploaded"] = uploaded_map
        state["failed"] = failed_map
        save_state(state)
        time.sleep(UPLOAD_DELAY)

    # Summary
    u = results["success"]
    f = results["failed"]
    r = results["rate_limited"]
    remaining = len(s3_files) - len(uploaded_map)

    if u == 0 and r == 0:
        print("[SILENT]")
        return

    print(f"📤 DM Upload v3 완료 — 업로드: {u}개, 실패: {f}개, rate_limit: {r}개")
    print(f"  DM 누적: {len(uploaded_map)}개, S3 남음: {remaining}개")
    if r > 0:
        print(f"  ⚠️ Rate limit 도달 — 10분 후 재시도 필요")
    log(f"=== DM Upload v3 종료 (성공={u}, 실패={f}, rate_limit={r}) ===")


if __name__ == "__main__":
    main()

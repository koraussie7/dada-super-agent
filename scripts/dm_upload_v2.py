#!/usr/bin/env python3
"""
USADISK → DM Upload Pipeline v2
=================================
1. Read files from S3 (rustfs:usadisk-videos/) NOT already on DM
2. Download to temp → Upload directly to Dailymotion API
3. Delete temp after successful upload
4. Track state in /root/.hermes/data/dm_upload_state.json

Uses Dailymotion direct upload API (not external URL) so no public URL needed.
"""
import os
import sys
import json
import time
import logging
import requests
import subprocess
import tempfile
from datetime import datetime, timezone
from pathlib import Path

# ── Configuration ──────────────────────────────────────────────────────────
S3_REMOTE = "rustfs:usadisk-videos"
STATE_FILE = Path("/root/.hermes/data/dm_upload_state.json")
LOG_FILE = Path("/root/.hermes/logs/dm_upload_v2.log")
TEMP_DIR = Path("/tmp/dm-uploads")

# DM API credentials
DM_CLIENT_ID = "218c6f92adb957144f34"
DM_CLIENT_SECRET = "e1f6924c62a84c25b3a9eae8f7b5da781595b71a"
DM_USERNAME = "buldak747@gmail.com"
DM_PASSWORD = "Interpia_3337"

# Rate limiting
RATE_LIMIT_COOLDOWN = 600  # 10 min
MAX_UPLOADS_PER_RUN = 5    # Max files per run to avoid rate limits
UPLOAD_DELAY = 5            # Seconds between uploads

# ── Setup ──────────────────────────────────────────────────────────────────
TEMP_DIR.mkdir(parents=True, exist_ok=True)
STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
LOG_FILE.parent.mkdir(parents=True, exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.FileHandler(str(LOG_FILE)), logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger("dm_upload_v2")


def load_state() -> dict:
    if STATE_FILE.exists():
        try:
            return json.loads(STATE_FILE.read_text())
        except Exception as e:
            logger.warning(f"State load error: {e}")
    return {"processed": {}, "failed": {}, "last_run": None, "last_rate_limit": None}


def save_state(state: dict):
    state["last_run"] = datetime.now(timezone.utc).isoformat()
    STATE_FILE.write_text(json.dumps(state, indent=2, ensure_ascii=False))


def get_access_token() -> str | None:
    """Get DM token: env var → password grant → client_credentials"""
    # Try env var first
    env_token = os.environ.get("DM_USER_TOKEN", "")
    if env_token:
        try:
            r = requests.get("https://api.dailymotion.com/me",
                headers={"Authorization": f"Bearer {env_token}"}, timeout=10)
            if r.status_code == 200:
                logger.info("✓ Using DM_USER_TOKEN from env")
                return env_token
            logger.info("DM_USER_TOKEN expired")
        except Exception:
            pass

    # Password grant
    logger.info("Trying password grant...")
    for attempt in range(3):
        try:
            r = requests.post("https://api.dailymotion.com/oauth/token", data={
                "client_id": DM_CLIENT_ID,
                "client_secret": DM_CLIENT_SECRET,
                "username": DM_USERNAME,
                "password": DM_PASSWORD,
                "grant_type": "password",
                "scope": "manage_videos"
            }, timeout=30)
            data = r.json()
            if "access_token" in data:
                logger.info(f"✓ Password grant OK (uid: {data.get('uid','?')})")
                return data["access_token"]
            logger.warning(f"Attempt {attempt+1}: {data.get('error_description','?')}")
        except Exception as e:
            logger.warning(f"Attempt {attempt+1} error: {e}")
        time.sleep(2)

    return None


def s3_list_files() -> list[dict]:
    """List all files in S3 bucket."""
    try:
        r = subprocess.run(
            ["rclone", "lsjson", S3_REMOTE],
            capture_output=True, text=True, timeout=30
        )
        if r.returncode != 0:
            logger.error(f"rclone lsjson failed: {r.stderr[:200]}")
            return []
        files = json.loads(r.stdout)
        return [{"name": f["Name"], "size": f["Size"], "mod_time": f["ModTime"]}
                for f in files if f["Name"].endswith(".mp4")]
    except Exception as e:
        logger.error(f"s3_list_files error: {e}")
        return []


def s3_download(s3_name: str, local_path: Path) -> bool:
    """Download a file from S3 to local path."""
    try:
        r = subprocess.run(
            ["rclone", "copyto", f"{S3_REMOTE}/{s3_name}", str(local_path),
             "--progress", "--stats-one-line"],
            capture_output=True, text=True, timeout=1200
        )
        if r.returncode == 0:
            return True
        logger.error(f"rclone copyto failed: {r.stderr[:200]}")
        return False
    except subprocess.TimeoutExpired:
        logger.error("rclone copyto timeout")
        return False
    except Exception as e:
        logger.error(f"s3_download error: {e}")
        return False


def s3_delete(s3_name: str) -> bool:
    """Delete a file from S3 after successful DM upload."""
    try:
        r = subprocess.run(
            ["rclone", "deletefile", f"{S3_REMOTE}/{s3_name}"],
            capture_output=True, text=True, timeout=30
        )
        return r.returncode == 0
    except Exception as e:
        logger.error(f"s3_delete error: {e}")
        return False


def upload_to_dm(access_token: str, filepath: Path, title: str) -> dict:
    """
    Upload a video file directly to Dailymotion via multipart upload.
    """
    size_mb = filepath.stat().st_size / (1024 * 1024)
    logger.info(f"  Uploading {filepath.name} ({size_mb:.0f} MB) to DM...")

    # Determine channel from title
    channel = "news"
    name_lower = title.lower()
    if any(k in name_lower for k in ["드라마", "drama", "특집"]):
        channel = "tv"
    elif any(k in name_lower for k in ["예능", "연애", "참견"]):
        channel = "fun"

    # Truncate title to 120 chars
    if len(title) > 120:
        title = title[:117] + "..."

    try:
        with open(filepath, "rb") as f:
            r = requests.post(
                "https://api.dailymotion.com/videos",
                headers={"Authorization": f"Bearer {access_token}"},
                files={"file": (filepath.name, f, "video/mp4")},
                data={
                    "title": title,
                    "channel": channel,
                    "published": "true",
                    "is_created_for_kids": "false",
                },
                timeout=600  # 10 min for large uploads
            )
        data = r.json()

        if r.status_code in (200, 201) and "id" in data:
            result = {
                "status": "success",
                "dm_id": data["id"],
                "dm_url": f"https://www.dailymotion.com/video/{data['id']}",
                "title": title,
                "channel": channel,
                "size_mb": round(size_mb, 1),
                "timestamp": datetime.now(timezone.utc).isoformat()
            }
            logger.info(f"  ✓ DM ID: {data['id']}")
            return result
        else:
            error_msg = data.get("error", {}).get("message", str(data))
            error_code = data.get("error", {}).get("code", r.status_code)
            logger.warning(f"  ✗ DM error ({error_code}): {error_msg}")
            return {
                "status": "failed",
                "error_code": error_code,
                "error_message": error_msg,
                "title": title,
                "timestamp": datetime.now(timezone.utc).isoformat()
            }

    except requests.Timeout:
        logger.warning(f"  ✗ Timeout uploading {filepath.name}")
        return {"status": "failed", "error_code": "timeout", "error_message": "Request timed out"}
    except Exception as e:
        logger.warning(f"  ✗ Error: {e}")
        return {"status": "failed", "error_code": "error", "error_message": str(e)}


def get_title_from_filename(fname: str) -> str:
    """Generate a nice title from the filename."""
    title = Path(fname).stem
    title = title.replace("_", " ").replace("-", " ").strip()
    title = " ".join(title.split())  # Collapse multiple spaces
    return title


def main():
    logger.info("=" * 60)
    logger.info("USADISK → DM Upload Pipeline v2")
    logger.info(f"Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    logger.info("=" * 60)

    # 1. Get access token
    access_token = get_access_token()
    if not access_token:
        logger.error("✗ No access token!")
        print("[SILENT]")
        return

    # 2. List S3 files
    s3_files = s3_list_files()
    if not s3_files:
        logger.info("No files in S3 bucket")
        print("[SILENT]")
        return
    logger.info(f"S3 files: {len(s3_files)}")

    # 3. Load state
    state = load_state()
    processed = state.get("processed", {})
    failed = state.get("failed", {})

    # Clean up rate-limited failed entries (they'll retry)
    failed = {k: v for k, v in failed.items()
              if "rate limit" not in v.get("last_error", "").lower()}

    # Check rate limit cooldown
    if state.get("last_rate_limit"):
        elapsed = (datetime.now(timezone.utc) - datetime.fromisoformat(state["last_rate_limit"])).total_seconds()
        if elapsed < RATE_LIMIT_COOLDOWN:
            remaining = int(RATE_LIMIT_COOLDOWN - elapsed)
            logger.info(f"⏳ Rate limit cooldown: {remaining}s left")
            print("[SILENT]")
            return

    # 4. Find new files (in S3 but not in DM state)
    new_files = []
    for f in s3_files:
        fname = f["name"]
        if fname in processed:
            continue
        if fname in failed:
            if failed[fname].get("retry_count", 0) >= 3:
                continue  # Max retries reached
        new_files.append(f)

    if not new_files:
        logger.info("No new files to upload. All caught up!")
        print("[SILENT]")
        return

    logger.info(f"New files to upload: {len(new_files)}")
    for f in new_files[:10]:
        logger.info(f"  • {f['name']} ({f['size']/1024/1024:.0f} MB)")
    if len(new_files) > 10:
        logger.info(f"  ... and {len(new_files)-10} more")

    # 5. Process files (max 5 per run to avoid rate limits)
    results = {"success": 0, "failed": 0, "rate_limited": 0, "skipped": 0}
    uploaded_count = 0

    for file_info in new_files:
        if uploaded_count >= MAX_UPLOADS_PER_RUN:
            logger.info(f"⏸ Reached max {MAX_UPLOADS_PER_RUN} per run. Remaining will be picked up next time.")
            break

        fname = file_info["name"]
        size_mb = file_info["size"] / (1024 * 1024)
        title = get_title_from_filename(fname)

        logger.info(f"\n{'─'*50}")
        logger.info(f"Processing: {fname} ({size_mb:.0f} MB)")

        # Download from S3
        temp_path = TEMP_DIR / fname
        logger.info(f"  📥 Downloading from S3...")
        if not s3_download(fname, temp_path):
            logger.error(f"  ✗ S3 download failed for {fname}")
            failed[fname] = {
                "retry_count": failed.get(fname, {}).get("retry_count", 0) + 1,
                "last_error": "S3 download failed",
                "last_attempt": datetime.now(timezone.utc).isoformat(),
                "size_mb": round(size_mb, 1)
            }
            save_state({"processed": processed, "failed": failed, "last_run": state.get("last_run")})
            results["failed"] += 1
            continue

        # Upload to DM
        result = upload_to_dm(access_token, temp_path, title)

        if result["status"] == "success":
            processed[fname] = {
                "dm_id": result["dm_id"],
                "dm_url": result["dm_url"],
                "title": result["title"],
                "channel": result["channel"],
                "size_mb": result["size_mb"],
                "registered_at": result["timestamp"]
            }
            failed.pop(fname, None)
            results["success"] += 1
            uploaded_count += 1

            # Delete from S3 after successful DM upload
            logger.info(f"  🗑️ Deleting from S3...")
            if s3_delete(fname):
                logger.info(f"  ✓ Removed from S3")
            else:
                logger.warning(f"  ⚠️ Failed to remove from S3")

        elif result.get("error_code") == 403 and "rate" in str(result.get("error_message", "")).lower():
            state["last_rate_limit"] = datetime.now(timezone.utc).isoformat()
            results["rate_limited"] += 1
            logger.info(f"  ⏸ Rate limited. Will retry later.")
            # Save state and stop
            state["processed"] = processed
            state["failed"] = failed
            save_state(state)
            break  # Stop immediately on rate limit
        else:
            failed[fname] = {
                "retry_count": failed.get(fname, {}).get("retry_count", 0) + 1,
                "last_error": result.get("error_message", "unknown"),
                "last_attempt": result["timestamp"],
                "size_mb": round(size_mb, 1)
            }
            results["failed"] += 1

        # Clean up temp file
        if temp_path.exists():
            temp_path.unlink()
            logger.info(f"  🗑️ Temp file deleted")

        # Update state after each file
        state["processed"] = processed
        state["failed"] = failed
        save_state(state)

        # Delay between uploads
        time.sleep(UPLOAD_DELAY)

    # 6. Summary
    logger.info(f"\n{'='*60}")
    logger.info("SUMMARY")
    logger.info(f"{'='*60}")
    logger.info(f"  ✓ Uploaded:  {results['success']}")
    logger.info(f"  ✗ Failed:    {results['failed']}")
    logger.info(f"  ⏸ Rate lim: {results['rate_limited']}")
    logger.info(f"  📊 Total on DM: {len(processed)}")
    logger.info(f"  💾 S3 remaining: {len(s3_files) - len(processed)}")
    logger.info(f"{'='*60}")

    # Output for cron
    if results["success"] > 0 or results["rate_limited"] > 0:
        print(f"\n✅ DM Upload v2 완료")
        print(f"• DM 업로드: {results['success']}개")
        if results["rate_limited"] > 0:
            print(f"• Rate limit: {results['rate_limited']}개")
        if results["failed"] > 0:
            print(f"• 실패: {results['failed']}개")
        print(f"• DM 누적: {len(processed)}개")
        print(f"• S3 남음: {len(s3_files) - len(processed)}개")
    else:
        print("[SILENT]")


if __name__ == "__main__":
    main()

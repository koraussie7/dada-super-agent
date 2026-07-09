#!/usr/bin/env python3
"""
USADISK DM Upload Pipeline
==========================
1. Scan /data/videos/ for .mp4 files
2. Register each new file on Dailymotion via external URL
3. Track state to avoid reprocessing
4. Use DM_USER_TOKEN or fallback to client_credentials
"""

import os
import sys
import json
import time
import logging
import requests
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote

# ─── Configuration ───────────────────────────────────────────────────────────
VIDEO_DIR = Path("/data/videos")
STATE_FILE = Path("/root/.hermes/data/dm_upload_state.json")
LOG_FILE = Path("/root/.hermes/logs/dm_upload.log")
ONTV_BASE_URL = "https://ontvkorea.com/videos"

DM_CLIENT_ID = "218c6f92adb957144f34"
DM_CLIENT_SECRET = "e1f6924c62a84c25b3a9eae8f7b5da781595b71a"
DM_USER_TOKEN = os.environ.get("DM_USER_TOKEN", "")

# DM API user credentials (for password grant fallback)
DM_USERNAME = "buldak747@gmail.com"
DM_PASSWORD = "Interpia_3337"

# Rate limit cooldown: skip upload if rate-limited within this many seconds
RATE_LIMIT_COOLDOWN_SECONDS = 600  # 10 minutes

# ─── Logging Setup ───────────────────────────────────────────────────────────
LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler(str(LOG_FILE)),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger("dm_upload")


def load_state() -> dict:
    """Load processed files state from JSON."""
    if STATE_FILE.exists():
        try:
            with open(STATE_FILE) as f:
                return json.load(f)
        except (json.JSONDecodeError, OSError) as e:
            logger.warning(f"Failed to load state file: {e}")
    return {"processed": {}, "failed": {}, "last_run": None}


def save_state(state: dict):
    """Save processed files state to JSON."""
    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    state["last_run"] = datetime.now(timezone.utc).isoformat()
    with open(STATE_FILE, "w") as f:
        json.dump(state, f, indent=2, ensure_ascii=False)


def verify_token(token: str) -> bool:
    """Check if a DM token is still valid by calling /me."""
    try:
        resp = requests.get("https://api.dailymotion.com/me",
            headers={"Authorization": f"Bearer {token}"}, timeout=10)
        return resp.status_code == 200
    except Exception:
        return False


def get_access_token() -> str:
    """
    Get DM access token.
    Priority: 1) DM_USER_TOKEN env var (if valid)  2) password grant  3) client_credentials
    Returns token string or None.
    """
    # 1. Verify DM_USER_TOKEN first — if expired, don't use it
    if DM_USER_TOKEN:
        if verify_token(DM_USER_TOKEN):
            logger.info("✓ DM_USER_TOKEN from environment is valid")
            return DM_USER_TOKEN
        else:
            logger.info("DM_USER_TOKEN expired, will refresh via password grant")

    # 2. Try password grant (user context) — gives long-lived token
    logger.info("Trying password grant...")
    for attempt in range(3):
        try:
            resp = requests.post("https://api.dailymotion.com/oauth/token", data={
                "client_id": DM_CLIENT_ID,
                "client_secret": DM_CLIENT_SECRET,
                "username": DM_USERNAME,
                "password": DM_PASSWORD,
                "grant_type": "password",
                "scope": "manage_videos"
            }, timeout=30)
            data = resp.json()
            if "access_token" in data:
                token = data["access_token"]
                logger.info(f"✓ Password grant OK (user: {data.get('uid', '?')})")
                return token
            logger.warning(f"Password grant attempt {attempt+1} failed: {data.get('error_description', data)}")
        except requests.RequestException as e:
            logger.warning(f"Password grant request attempt {attempt+1} failed: {e}")
        time.sleep(2)

    # 3. Try client_credentials (limited scope)
    logger.info("Trying client_credentials fallback...")
    try:
        resp = requests.post("https://api.dailymotion.com/oauth/token", data={
            "client_id": DM_CLIENT_ID,
            "client_secret": DM_CLIENT_SECRET,
            "grant_type": "client_credentials"
        }, timeout=30)
        data = resp.json()
        if "access_token" in data:
            logger.warning("⚠ client_credentials token obtained (scope limited)")
            return data["access_token"]
        logger.warning(f"client_credentials failed: {data.get('error_description', data)}")
    except requests.RequestException as e:
        logger.warning(f"client_credentials request failed: {e}")

    return None


def register_video_on_dm(access_token: str, filename: str, filepath: Path) -> dict:
    """
    Register a video on Dailymotion via external URL.
    
    Returns dict with result info.
    """
    external_url = f"{ONTV_BASE_URL}/{quote(filename)}"
    
    # Generate a nice title from filename
    title = Path(filename).stem
    # Replace underscores/spaces, clean up
    title = title.replace("_", " ").replace("-", " ").strip()
    # Limit title length
    if len(title) > 120:
        title = title[:117] + "..."

    # Determine channel based on filename keywords
    channel = "news"  # default
    name_lower = filename.lower()
    if any(k in name_lower for k in ["드라마", "drama", "특집"]):
        channel = "tv"  # entertainment/tv
    elif any(k in name_lower for k in ["예능", "연애", "참견"]):
        channel = "fun"  # entertainment
    elif any(k in name_lower for k in ["뉴스", "news"]):
        channel = "news"
    elif any(k in name_lower for k in ["시사", "교양", "스페셜"]):
        channel = "tv"

    logger.info(f"  URL: {external_url}")
    logger.info(f"  Title: {title}")
    logger.info(f"  Channel: {channel}")

    try:
        resp = requests.post(
            "https://api.dailymotion.com/videos",
            headers={"Authorization": f"Bearer {access_token}"},
            data={
                "url": external_url,
                "title": title,
                "channel": channel,
                "published": "true",
                "is_created_for_kids": "false",
            },
            timeout=120  # DM needs time to validate URL
        )
        data = resp.json()
        
        if resp.status_code in (200, 201) and "id" in data:
            result = {
                "status": "success",
                "dm_id": data["id"],
                "dm_url": f"https://www.dailymotion.com/video/{data['id']}",
                "title": title,
                "channel": channel,
                "timestamp": datetime.now(timezone.utc).isoformat()
            }
            logger.info(f"  ✓ Registered: DM ID={data['id']}")
            return result
        else:
            # Check for specific errors
            error_msg = data.get("error", {}).get("message", str(data))
            error_code = data.get("error", {}).get("code", resp.status_code)
            result = {
                "status": "failed",
                "error_code": error_code,
                "error_message": error_msg,
                "title": title,
                "timestamp": datetime.now(timezone.utc).isoformat()
            }
            logger.warning(f"  ✗ Failed (code {error_code}): {error_msg}")
            return result

    except requests.Timeout:
        result = {
            "status": "failed",
            "error_code": "timeout",
            "error_message": "Request timed out after 120s",
            "title": title,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
        logger.warning(f"  ✗ Timeout registering {filename}")
        return result
    except requests.RequestException as e:
        result = {
            "status": "failed",
            "error_code": "request_error",
            "error_message": str(e),
            "title": title,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
        logger.warning(f"  ✗ Request error: {e}")
        return result


def get_video_size_mb(filepath: Path) -> float:
    """Get file size in MB."""
    return filepath.stat().st_size / (1024 * 1024)


def main():
    logger.info("=" * 60)
    logger.info("USADISK DM Upload Pipeline START")
    logger.info("=" * 60)

    # 1. Verify video directory exists
    if not VIDEO_DIR.exists():
        logger.error(f"Video directory not found: {VIDEO_DIR}")
        print(f"[[SILENT]]")  # Nothing to do
        return

    # 2. Get access token
    access_token = get_access_token()
    if not access_token:
        logger.error("✗ No access token available. Cannot upload.")
        logger.error("  Set DM_USER_TOKEN environment variable or check credentials.")
        print("[SILENT]")
        return

    # 3. Scan video files
    video_files = sorted(VIDEO_DIR.glob("*.mp4"))
    if not video_files:
        logger.info("No .mp4 files found in /data/videos/")
        print("[SILENT]")
        return

    logger.info(f"Found {len(video_files)} video files in {VIDEO_DIR}")

    # 4. Load state
    state = load_state()
    processed = state.get("processed", {})
    failed = state.get("failed", {})

    # 5. Find new files
    # Clean up rate-limited entries from failed list (they're not real failures)
    rate_limited_files = [fname for fname, info in failed.items()
                          if "rate limit" in info.get("last_error", "").lower()]
    for fname in rate_limited_files:
        logger.info(f"  ♻ Removing rate-limited from failed list: {fname}")
        del failed[fname]
    
    # Check if we're in rate-limit cooldown
    if state.get("last_rate_limit"):
        last_rl = datetime.fromisoformat(state["last_rate_limit"])
        elapsed = (datetime.now(timezone.utc) - last_rl).total_seconds()
        if elapsed < RATE_LIMIT_COOLDOWN_SECONDS:
            remaining = int(RATE_LIMIT_COOLDOWN_SECONDS - elapsed)
            logger.info(f"⏳ Rate limit cooldown: {remaining}s remaining. Skipping upload.")
            print("[SILENT]")
            return
    
    new_files = []
    for f in video_files:
        fname = f.name
        if fname in processed:
            continue
        if fname in failed:
            # Retry failed files
            retry_count = failed[fname].get("retry_count", 0)
            if retry_count >= 3:
                logger.info(f"  ⏭ Skipping (max retries): {fname}")
                continue
        new_files.append(f)

    if not new_files:
        logger.info("No new files to process. All caught up.")
        print("[SILENT]")
        return

    logger.info(f"New files to process: {len(new_files)}")
    for f in new_files:
        mb = get_video_size_mb(f)
        logger.info(f"  • {f.name} ({mb:.1f} MB)")

    # 6. Process each file
    results = {"success": 0, "failed": 0, "rate_limited": 0, "skipped": 0}
    consecutive_rate_limits = 0
    
    for filepath in new_files:
        fname = filepath.name
        mb = get_video_size_mb(filepath)
        logger.info(f"\n{'─' * 50}")
        logger.info(f"Processing: {fname} ({mb:.1f} MB)")

        result = register_video_on_dm(access_token, fname, filepath)

        if result["status"] == "success":
            processed[fname] = {
                "dm_id": result["dm_id"],
                "dm_url": result["dm_url"],
                "title": result["title"],
                "channel": result["channel"],
                "size_mb": round(mb, 1),
                "registered_at": result["timestamp"]
            }
            # Remove from failed if it was there
            failed.pop(fname, None)
            results["success"] += 1
            consecutive_rate_limits = 0
        elif result.get("error_code") == 403 and "rate limit" in result.get("error_message", "").lower():
            # Rate limited — record timestamp for cooldown, retry on next run
            state["last_rate_limit"] = datetime.now(timezone.utc).isoformat()
            results["rate_limited"] += 1
            consecutive_rate_limits += 1
            logger.info(f"  ⏸ Rate limited, will retry on next run. Consecutive: {consecutive_rate_limits}")
            # Save state so far and stop to avoid hammering the API
            state["processed"] = processed
            state["failed"] = failed
            save_state(state)
            if consecutive_rate_limits >= 2:
                logger.warning("  ⛔ Multiple consecutive rate limits — stopping early")
                break
            continue  # Don't add to failed list, will retry next run
        else:
            # Track failure with retry count
            if fname in failed:
                failed[fname]["retry_count"] = failed[fname].get("retry_count", 0) + 1
                failed[fname]["last_error"] = result["error_message"]
                failed[fname]["last_attempt"] = result["timestamp"]
            else:
                failed[fname] = {
                    "retry_count": 1,
                    "last_error": result["error_message"],
                    "last_attempt": result["timestamp"],
                    "size_mb": round(mb, 1)
                }
            results["failed"] += 1
            consecutive_rate_limits = 0

        # Save state after each file
        state["processed"] = processed
        state["failed"] = failed
        save_state(state)

        # Brief pause between uploads to avoid rate limiting
        time.sleep(3)

    # 7. Final summary
    logger.info("\n" + "=" * 60)
    logger.info("PIPELINE SUMMARY")
    logger.info("=" * 60)
    logger.info(f"  ✓ Successfully registered: {results['success']}")
    logger.info(f"  ✗ Failed: {results['failed']}")
    logger.info(f"  Total processed files: {len(processed)}")
    logger.info(f"  Files in failed queue: {len(failed)}")
    logger.info(f"  State saved to: {STATE_FILE}")
    logger.info(f"  Log: {LOG_FILE}")
    logger.info("=" * 60)

    # Output for cron delivery
    if results["success"] > 0 or results["rate_limited"] > 0:
        print(f"\n✅ DM Upload Pipeline 완료")
        print(f"• 등록 성공: {results['success']}개")
        if results["rate_limited"] > 0:
            print(f"• Rate limit 도달: {results['rate_limited']}개 (다음 실행에서 재시도)")
        if results["failed"] > 0:
            print(f"• 등록 실패: {results['failed']}개")
        print(f"• 누적 등록: {len(processed)}개 파일")
        if results["success"] > 0:
            print(f"• 마지막 등록 ID: {list(processed.values())[-1].get('dm_id', '?')}")
    else:
        print("[SILENT]")


if __name__ == "__main__":
    main()

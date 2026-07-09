#!/usr/bin/env python3
"""
Dual-platform directory watcher for auto-uploading videos to YouTube and/or Dailymotion.
Place video files (.mp4, .mov, .avi, .mkv, .webm) in the watch directory.
On each run: uploads pending files, then moves them to _uploaded/ (success) or _failed/ (error).

Usage:
    python3 scripts/watch_and_upload.py [--target youtube|dailymotion|both]
    python3 scripts/watch_and_upload.py /path/to/watch [--target both]
"""

import os, sys, json, subprocess, argparse
from pathlib import Path
from datetime import datetime

# --- Config (override via env vars or edit directly) ---
WATCH_DIR = Path(os.environ.get('WATCH_DIR', '/root/danang-videos'))
UPLOAD_SCRIPT = Path(os.environ.get('UPLOAD_SCRIPT', '/root/danang-db/youtube_uploader.py'))
LOG_FILE = Path(os.environ.get('LOG_FILE', '/root/danang-db/upload_log.json'))
VIDEO_EXTS = ('.mp4', '.mov', '.avi', '.mkv', '.webm')
# -------------------------------------------------------

parser = argparse.ArgumentParser(description='Auto Video Upload Watcher')
parser.add_argument('watch_dir', nargs='?', default=None,
                    help='Directory to watch (overrides WATCH_DIR / default)')
parser.add_argument('--target', choices=['youtube', 'dailymotion', 'both'],
                    default='both', help='Upload target(s)')
args = parser.parse_args()

if args.watch_dir:
    WATCH_DIR = Path(args.watch_dir)
TARGET = args.target


def setup():
    """Ensure watch directory and log file exist."""
    WATCH_DIR.mkdir(parents=True, exist_ok=True)
    if not LOG_FILE.exists():
        with open(LOG_FILE, 'w') as f:
            json.dump({'uploaded': [], 'failed': []}, f)
    print(f"📁 Watching: {WATCH_DIR}")
    print(f"📝 Log: {LOG_FILE}")


def get_log():
    with open(LOG_FILE) as f:
        return json.load(f)


def save_log(log):
    with open(LOG_FILE, 'w') as f:
        json.dump(log, f, indent=2)


def get_video_files():
    """Return video files sorted by modification time (oldest first)."""
    exts = ('.mp4', '.mov', '.avi', '.mkv', '.webm')
    videos = [f for f in WATCH_DIR.iterdir()
              if f.suffix.lower() in exts and f.is_file()]
    return sorted(videos, key=lambda x: x.stat().st_mtime)


def upload_video(video_path, log, target='both'):
    """Upload a single video via the uploader subprocess."""
    fname = video_path.name
    print(f"\n🎬 Uploading: {fname} → {target}")

    cmd = [sys.executable, str(UPLOAD_SCRIPT), str(video_path), '--privacy', 'public']
    if target == 'dailymotion':
        cmd.append('--dm-only')
    elif target == 'both':
        cmd.append('--to')
        cmd.append('both')

    result = subprocess.run(
        cmd, capture_output=True, text=True, timeout=600
    )

    if 'Upload complete' in result.stdout or '✅' in result.stdout:
        print(f"✅ Success: {fname}")
        log['uploaded'].append({
            'file': fname,
            'time': datetime.now().isoformat(),
            'target': target,
            'output': result.stdout.strip()
        })
        uploaded_dir = WATCH_DIR / '_uploaded'
        uploaded_dir.mkdir(exist_ok=True)
        video_path.rename(uploaded_dir / fname)
        return True
    else:
        print(f"❌ Failed: {fname}")
        print(f"   Error: {result.stderr[:500]}")
        log['failed'].append({
            'file': fname,
            'time': datetime.now().isoformat(),
            'target': target,
            'error': result.stderr[:500]
        })
        failed_dir = WATCH_DIR / '_failed'
        failed_dir.mkdir(exist_ok=True)
        video_path.rename(failed_dir / fname)
        return False


def main():
    setup()
    print(f"🔄 Checking for new videos... ({datetime.now().strftime('%Y-%m-%d %H:%M')})")

    log = get_log()
    videos = get_video_files()

    if not videos:
        print("📭 No new videos to upload")
        return

    print(f"📦 Found {len(videos)} new video(s)")
    for v in videos:
        upload_video(v, log, TARGET)
        save_log(log)

    total = len(log['uploaded'])
    failed = len(log['failed'])
    print(f"\n📊 Total uploaded: {total} | Failed: {failed}")


if __name__ == '__main__':
    main()

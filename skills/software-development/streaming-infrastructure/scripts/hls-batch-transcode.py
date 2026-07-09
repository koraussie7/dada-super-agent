#!/usr/bin/env python3
"""Batch HLS transcoding for all MP4 videos.
Converts each raw MP4 to HLS (.m3u8 + .ts segments).
Preserves source MP4 for future re-encoding.

Usage:
  python3 hls_batch_transcode.py                           # Transcode all new files
  python3 hls_batch_transcode.py /path/to/single/video.mp4  # Transcode one file

Installed at: /root/scripts/hls_transcode.py
"""
import subprocess, os, sys, json, time
from pathlib import Path

# ── CONFIG ──
SRC_DIR = Path("/data/universe-videos")
HLS_DIR = SRC_DIR / "hls"
STATE_FILE = SRC_DIR / ".hls_state.json"

def load_state():
    if STATE_FILE.exists():
        return json.loads(STATE_FILE.read_text())
    return {}

def save_state(state):
    STATE_FILE.write_text(json.dumps(state, indent=2))

def needs_transcode(video_path):
    stem = video_path.stem
    hls_out = HLS_DIR / stem / "playlist.m3u8"
    state = load_state()
    src_mtime = os.path.getmtime(video_path)
    return not hls_out.exists() or state.get(stem, {}).get("mtime", 0) < src_mtime

def transcode_one(video_path):
    """Convert MP4 to HLS (.m3u8 + .ts segments)."""
    stem = video_path.stem
    hls_out = HLS_DIR / stem
    hls_out.mkdir(parents=True, exist_ok=True)
    playlist = hls_out / "playlist.m3u8"

    print(f"[HLS] Transcoding: {video_path.name}")
    t0 = time.time()

    cmd = [
        "ffmpeg", "-y",
        "-i", str(video_path),
        "-profile:v", "baseline",      # Max browser compat, no B-frames
        "-level", "3.0",
        "-c:v", "libx264",
        "-preset", "fast",
        "-crf", "23",                   # Good quality / file size balance
        "-g", "48",                    # P2P: 4s keyframe interval
        "-keyint_min", "48",
        "-sc_threshold", "0",           # Exact 4s keyframe alignment
        "-force_key_frames", "expr:gte(t,n_forced*4)",
        "-c:a", "aac",
        "-b:a", "128k",
        "-vf", "scale=-2:720",          # 720p, even width
        "-f", "hls",
        "-hls_time", "4",               # 4-second segments (P2P optimized)
        "-hls_list_size", "0",          # VOD mode: keep all segments
        "-hls_segment_filename", str(hls_out / "seg_%03d.ts"),
        str(playlist)
    ]

    try:
        subprocess.run(cmd, check=True, capture_output=True, timeout=7200)
        elapsed = time.time() - t0
        seg_count = len(list(hls_out.glob("*.ts")))
        seg_size = sum(f.stat().st_size for f in hls_out.glob("*.ts"))

        state = load_state()
        state[stem] = {
            "mtime": os.path.getmtime(video_path),
            "hls_size": seg_size,
            "elapsed": round(elapsed, 1),
            "segments": seg_count,
            "status": "done"
        }
        save_state(state)
        print(f"[HLS] ✅ {video_path.name} → {elapsed:.0f}s, {seg_size/1024/1024:.0f}MB, {seg_count} segs")
        return True
    except Exception as e:
        print(f"[HLS] ❌ {video_path.name} FAILED: {e}")
        return False

def main():
    # Single file mode
    if len(sys.argv) > 1:
        video_path = Path(sys.argv[1])
        if video_path.suffix in ('.mp4', '.mkv', '.avi', '.mov'):
            transcode_one(video_path)
        else:
            print(f"Unsupported format: {video_path.suffix}")
        return

    # Batch mode — process all MP4s in SRC_DIR
    HLS_DIR.mkdir(parents=True, exist_ok=True)
    videos = sorted(SRC_DIR.glob("*.mp4"))
    todo = [v for v in videos if needs_transcode(v)]
    done = len(videos) - len(todo)

    print(f"[HLS] Found {len(videos)} videos: {done} done, {len(todo)} to transcode")
    for v in todo:
        transcode_one(v)

if __name__ == "__main__":
    main()

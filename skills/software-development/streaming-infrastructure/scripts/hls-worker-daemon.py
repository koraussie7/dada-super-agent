#!/usr/bin/env python3
"""
Universe HLS Transcoding Worker Daemon
Auto-converts new video files to HLS (PeerTube-style).
Watches a directory for new .mp4 files, polls every 30s.
Runs as a systemd service.

Usage:
  python3 hls_worker.py          # Daemon mode (watch loop)
  python3 hls_worker.py batch    # One-shot batch mode
"""
import json, os, subprocess, sys, time
from pathlib import Path

WATCH_DIR = Path("/data/universe-videos")
HLS_DIR = WATCH_DIR / "hls"
STATE_FILE = WATCH_DIR / ".hls_state.json"
POLL_INTERVAL = 30  # seconds

def load_state():
    if STATE_FILE.exists():
        return json.loads(STATE_FILE.read_text())
    return {}

def save_state(state):
    STATE_FILE.write_text(json.dumps(state, indent=2))

def get_file_id(path):
    st = path.stat()
    return f"{path.stem}|{st.st_size}|{int(st.st_mtime)}"

def needs_transcode(path):
    if path.name.endswith(".partial"):
        return False
    state = load_state()
    fid = get_file_id(path)
    if fid in state and state[fid].get("status") == "done":
        return False
    stem = path.stem
    hls_out = HLS_DIR / stem
    if hls_out.exists() and (hls_out / "playlist.m3u8").exists():
        state[fid] = {"status": "done", "path": str(path), "hls_dir": str(hls_out)}
        save_state(state)
        return False
    return True

def transcode_video(path):
    stem = path.stem
    hls_out = HLS_DIR / stem
    hls_out.mkdir(parents=True, exist_ok=True)
    playlist = hls_out / "playlist.m3u8"

    print(f"[HLS WORKER] Transcoding: {path.name}")
    sys.stdout.flush()
    t0 = time.time()

    cmd = [
        "ffmpeg", "-y",
        "-i", str(path),
        "-profile:v", "baseline",
        "-level", "3.0",
        "-c:v", "libx264",
        "-preset", "fast",
        "-crf", "23",
        "-g", "48",
        "-keyint_min", "48",
        "-sc_threshold", "0",
        "-force_key_frames", "expr:gte(t,n_forced*4)",
        "-c:a", "aac",
        "-b:a", "128k",
        "-vf", "scale=-2:720",
        "-f", "hls",
        "-hls_time", "4",\n        "-hls_list_size", "0",\n        "-hls_playlist_type", "vod",\n        "-hls_flags", "independent_segments",\n        "-hls_segment_type", "mpegts",
        "-hls_segment_filename", str(hls_out / "seg_%03d.ts"),
        str(playlist)
    ]

    try:
        subprocess.run(cmd, check=True, capture_output=True, timeout=7200)
        elapsed = time.time() - t0
        seg_count = len(list(hls_out.glob("*.ts")))
        seg_size = sum(f.stat().st_size for f in hls_out.glob("*.ts"))
        print(f"[HLS WORKER] Done: {path.name} -> {elapsed:.0f}s, {seg_count} segs, {seg_size/1024/1024:.0f}MB")

        state = load_state()
        state[get_file_id(path)] = {
            "status": "done", "path": str(path), "hls_dir": str(hls_out),
            "segments": seg_count, "size_mb": round(seg_size/1024/1024, 1),
            "elapsed": round(elapsed, 1), "timestamp": time.time()
        }
        save_state(state)
        return True
    except subprocess.CalledProcessError as e:
        print(f"[HLS WORKER] FAILED: {path.name}")
        state = load_state()
        state[get_file_id(path)] = {"status": "error", "path": str(path)}
        save_state(state)
        return False
    except subprocess.TimeoutExpired:
        print(f"[HLS WORKER] TIMEOUT: {path.name}")
        return False

def watch_loop():
    print(f"[HLS WORKER] Watching {WATCH_DIR} (every {POLL_INTERVAL}s)")
    HLS_DIR.mkdir(parents=True, exist_ok=True)
    while True:
        try:
            for v in sorted(WATCH_DIR.glob("*.mp4")):
                if needs_transcode(v):
                    transcode_video(v)
        except Exception as e:
            print(f"[HLS WORKER] Error: {e}")
        time.sleep(POLL_INTERVAL)

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "batch":
        HLS_DIR.mkdir(parents=True, exist_ok=True)
        for v in sorted(WATCH_DIR.glob("*.mp4")):
            if needs_transcode(v):
                transcode_video(v)
    else:
        watch_loop()

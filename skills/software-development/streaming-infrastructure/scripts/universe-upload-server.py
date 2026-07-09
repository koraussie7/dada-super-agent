#!/usr/bin/env python3
"""Universe upload server — FastAPI endpoint. Saves MP4 + forks HLS transcoding."""
import os, sys, json, subprocess, asyncio
from pathlib import Path
from urllib.parse import quote
from fastapi import FastAPI, UploadFile, File, HTTPException
import uvicorn

app = FastAPI(title="Universe Upload")
UPLOAD_DIR = Path("/data/universe-videos")
HLS_DIR = UPLOAD_DIR / "hls"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
HLS_DIR.mkdir(parents=True, exist_ok=True)
MAX_SIZE = 10 * 1024 * 1024 * 1024  # 10GB

@app.post("/upload-video")
async def upload_video(file: UploadFile = File(...)):
    if not file.filename.lower().endswith(".mp4"):
        raise HTTPException(400, "Only MP4 files allowed")
    stem = Path(file.filename).stem.replace(" ", "_")
    output_path = UPLOAD_DIR / f"{stem}.mp4"
    counter = 1
    while output_path.exists():
        output_path = UPLOAD_DIR / f"{stem}_{counter}.mp4"
        counter += 1
    total = 0
    with open(output_path, "wb") as f:
        while True:
            chunk = await file.read(1024 * 1024)
            if not chunk: break
            f.write(chunk)
            total += len(chunk)
            if total > MAX_SIZE:
                output_path.unlink(missing_ok=True)
                raise HTTPException(413, "File too large (max 10GB)")
    file_size = output_path.stat().st_size
    safe_stem = output_path.stem
    hls_out = HLS_DIR / safe_stem
    hls_out.mkdir(parents=True, exist_ok=True)
    playlist = hls_out / "playlist.m3u8"
    pid = os.fork()
    if pid == 0:
        cmd = [
            "ffmpeg", "-y", "-i", str(output_path),
            "-profile:v", "baseline", "-level", "3.0",
            "-c:v", "libx264", "-preset", "fast", "-crf", "23",
            "-g", "48", "-keyint_min", "48", "-sc_threshold", "0",
            "-force_key_frames", "expr:gte(t,n_forced*4)",
            "-c:a", "aac", "-b:a", "128k", "-ar", "48000",
            "-vf", "scale=-2:720",
            "-f", "hls", "-hls_time", "4", "-hls_list_size", "0",
            "-hls_playlist_type", "vod", "-hls_flags", "independent_segments",
            "-hls_segment_type", "mpegts",
            "-hls_segment_filename", str(hls_out / "seg_%03d.ts"),
            str(playlist)
        ]
        try: subprocess.run(cmd, check=True, capture_output=True, timeout=7200)
        except: pass
        os._exit(0)
    return {
        "success": True, "filename": output_path.name, "size": file_size,
        "mp4Url": f"/s3/videos/{quote(safe_stem)}.mp4",
        "hlsUrl": f"/hls/{quote(safe_stem)}/playlist.m3u8",
        "playerUrl": "/hls-test.html", "processing": True,
    }

@app.get("/health")
async def health():
    return {"status": "ok", "videos": len(list(UPLOAD_DIR.glob("*.mp4")))}

if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8766
    uvicorn.run(app, host="127.0.0.1", port=port)

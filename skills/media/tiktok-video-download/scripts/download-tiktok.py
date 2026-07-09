#!/usr/bin/env python3
"""
TikTok K-pop video downloader using tikwm.com API.

Single-term (default):
  python3 download-tiktok.py --keywords "kpop" --count 5 --output ./tiktok

Multi-term batch (discovers highest-view content across terms):
  python3 download-tiktok.py --batch --top 50 --output ./tiktok

Cross-server via SSH (after copying script to remote):
  scp download-tiktok.py root@REMOTE_IP:/root/
  ssh root@REMOTE_IP "python3 /root/download-tiktok.py --batch --top 100 --output /root/loops/tiktok"

Requires: requests
"""

import requests
import os
import sys
import time
import json
import argparse
import random

API_SEARCH = "https://www.tikwm.com/api/feed/search"
API_DOWNLOAD = "https://www.tikwm.com/api/"
HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
MAX_RETRIES = 3
RETRY_DELAY = 5

# Comprehensive K-pop search terms for batch mode
BATCH_TERMS = [
    "kpop most viewed", "kpop viral", "kpop dance",
    "bts most viewed", "blackpink most viewed", "twice viral",
    "newjeans viral", "aespa viral", "le sserafim",
    "ive tiktok viral", "jennie tiktok", "lisa tiktok",
    "rose tiktok", "jisoo tiktok", "stray kids tiktok",
    "txt tiktok", "nct tiktok", "riize tiktok",
    "enhypen tiktok", "kpop 2026 tiktok", "kpop idol tiktok",
    "exo tiktok", "psy tiktok", "baby monster",
    "kpop dance challenge", "#kpop #fyp #viral",
    "아이브", "블랙핑크", "방탄소년단", "트와이스",
    "뉴진스", "에스파", "르세라핌", "스트레이키즈",
]


def search_videos(keywords: str, count: int = 30, cursor: int = 0) -> list:
    """Search TikTok by keyword/hashtag. Returns list of video dicts."""
    params = {"keywords": keywords, "count": count, "cursor": cursor}
    for attempt in range(MAX_RETRIES):
        try:
            resp = requests.post(API_SEARCH, data=params, headers=HEADERS, timeout=15)
            data = resp.json()
            if data.get("code") == 0:
                return data.get("data", {}).get("videos", [])
            print(f"  [WARN] API search error: {data.get('msg', 'unknown')}", file=sys.stderr)
        except Exception as e:
            if attempt < MAX_RETRIES - 1:
                time.sleep(RETRY_DELAY)
            else:
                print(f"  [ERROR] Search failed for '{keywords}': {e}", file=sys.stderr)
    return []


def batch_discover(top_n: int = 100) -> list:
    """Search multiple terms, dedup, and return top N by view count."""
    all_videos = {}
    print(f"🔍 Multi-term discovery ({len(BATCH_TERMS)} terms)...", file=sys.stderr)

    for i, term in enumerate(BATCH_TERMS):
        videos = search_videos(term, 30)
        for v in videos:
            vid = v.get("video_id", "")
            if vid and vid not in all_videos:
                views = v.get("play_count", 0) or v.get("view_count", 0) or 0
                all_videos[vid] = {
                    "video_id": vid,
                    "views": views,
                    "likes": v.get("digg_count", 0),
                    "author": v.get("author", {}).get("nickname", "?"),
                    "title": (v.get("title", "") or "")[:80],
                }
        if (i + 1) % 5 == 0:
            print(f"  ... {i+1}/{len(BATCH_TERMS)} terms, {len(all_videos)} unique videos", file=sys.stderr)
        time.sleep(0.15 + random.random() * 0.1)  # rate limit

    # Sort by views descending
    sorted_videos = sorted(all_videos.values(), key=lambda x: x["views"], reverse=True)
    top = sorted_videos[:top_n]

    print(f"\n📊 Discovered {len(sorted_videos)} unique videos across {len(BATCH_TERMS)} terms", file=sys.stderr)
    print(f"📊 View range: {top[0]['views']:,} - {top[-1]['views']:,}", file=sys.stderr)
    for m in [100_000_000, 50_000_000, 10_000_000, 5_000_000, 1_000_000]:
        count = sum(1 for v in sorted_videos if v["views"] >= m)
        print(f"  {m//1_000_000}M+ views: {count} videos", file=sys.stderr)

    return top


def get_download_url(video_id: str, hd: bool = True) -> str | None:
    """Get video download URL. Returns no-watermark URL or falls back to wmplay."""
    url = f"https://www.tiktok.com/@k/video/{video_id}"
    params = {"url": url, "hd": 1 if hd else 0}
    for attempt in range(MAX_RETRIES):
        try:
            resp = requests.post(API_DOWNLOAD, data=params, headers=HEADERS, timeout=30)
            data = resp.json()
            if data.get("code") == 0:
                dl_data = data.get("data", {})
                return dl_data.get("play") or dl_data.get("wmplay") or None
        except Exception as e:
            if attempt < MAX_RETRIES - 1:
                time.sleep(RETRY_DELAY)
    return None


def download_video(video_url: str, filepath: str) -> bool:
    """Download video from URL to filepath. Returns True on success."""
    for attempt in range(MAX_RETRIES):
        try:
            resp = requests.get(video_url, headers=HEADERS, timeout=120)
            if resp.status_code == 200:
                with open(filepath, "wb") as f:
                    f.write(resp.content)
                return True
        except Exception as e:
            if attempt < MAX_RETRIES - 1:
                time.sleep(RETRY_DELAY)
    return False


def save_metadata(filepath: str, meta: dict):
    """Save metadata sidecar file alongside the video."""
    meta_path = filepath + ".meta"
    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False)


def main():
    parser = argparse.ArgumentParser(description="Download TikTok videos")
    parser.add_argument("--keywords", default="kpop", help="Search keywords (single-term mode)")
    parser.add_argument("--count", type=int, default=5, help="Number of videos (single-term mode)")
    parser.add_argument("--batch", action="store_true", help="Multi-term batch mode (discovers highest-view)")
    parser.add_argument("--top", type=int, default=100, help="Top N videos to download (batch mode)")
    parser.add_argument("--output", default="./tiktok", help="Output directory")
    parser.add_argument("--delay", type=float, default=0.3, help="Delay between downloads (seconds)")
    parser.add_argument("--no-meta", action="store_true", help="Skip saving .meta sidecar files")
    args = parser.parse_args()

    os.makedirs(args.output, exist_ok=True)

    if args.batch:
        targets = batch_discover(args.top)
        print(f"\n⬇️ Downloading top {len(targets)} videos to {args.output}...\n", file=sys.stderr)
    else:
        print(f"🔍 Searching: '{args.keywords}'", file=sys.stderr)
        videos = search_videos(args.keywords, args.count)
        targets = [
            {
                "video_id": v.get("video_id", ""),
                "views": v.get("play_count", 0) or v.get("view_count", 0) or 0,
                "likes": v.get("digg_count", 0),
                "author": v.get("author", {}).get("nickname", "?"),
                "title": (v.get("title", "") or "")[:80],
            }
            for v in videos
        ]
        if not targets:
            print("❌ No videos found", file=sys.stderr)
            sys.exit(1)

    success, failed = 0, 0
    for i, v in enumerate(targets):
        video_id = v["video_id"]
        filename = f"tiktok_{video_id}.mp4"
        filepath = os.path.join(args.output, filename)

        # Skip if already downloaded
        if os.path.exists(filepath) and os.path.getsize(filepath) > 1000 and not args.no_meta:
            print(f"  [{i+1}/{len(targets)}] ⏭️ SKIP {filename} ({os.path.getsize(filepath)//1024}KB) - exists", file=sys.stderr)
            success += 1
            continue

        print(f"  [{i+1}/{len(targets)}] 📥 {video_id} | {v['views']:,} views | ♥ {v['likes']:,} | {v.get('author', '?')[:20]}", file=sys.stderr)

        dl_url = get_download_url(video_id)
        if not dl_url:
            print(f"  ⚠ No download URL", file=sys.stderr)
            failed += 1
            continue

        if download_video(dl_url, filepath):
            size_kb = os.path.getsize(filepath) // 1024
            print(f"  ✅ {size_kb}KB", file=sys.stderr)
            success += 1
            # Save metadata sidecar
            if not args.no_meta:
                save_metadata(filepath, v)
        else:
            print(f"  ❌ Download failed", file=sys.stderr)
            failed += 1

        # Be polite to the API
        time.sleep(args.delay + random.random() * 0.2)

    print(f"\n{'='*50}", file=sys.stderr)
    print(f"✨ Done! {success} downloaded, {failed} failed", file=sys.stderr)

    # Summary
    total_mb = sum(os.path.getsize(os.path.join(args.output, f)) for f in os.listdir(args.output)
                   if f.endswith(".mp4")) // (1024 * 1024)
    print(f"📦 Total: {total_mb} MB in {args.output}", file=sys.stderr)


if __name__ == "__main__":
    main()

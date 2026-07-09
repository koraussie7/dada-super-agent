#!/usr/bin/env python3
"""
Generate unified video portal page (Loops + USADISK S3) with Umami tracking.
- Loops: MySQL query on loops-db
- USADISK: rclone lsl from S3 (rustfs:usadisk-videos/)
"""
import os
import subprocess
import json
import re
import shutil
from datetime import datetime, timezone
from urllib.parse import quote

OUTPUT = '/var/www/dada-nav/videos/index.html'

# ─── Umami ─────────────────────────────────────────────────────
UMAMI_URL = "https://umami.muhantube.com"
UMAMI_WEBSITE_ID = "7d3644bc-76f6-4a32-9e23-fc1e881d5980"  # privseai.com site

# ─── S3 Config ──────────────────────────────────────────────────
S3_REMOTE = "rustfs:usadisk-videos"
S3_BASE_URL = "http://127.0.0.1:9000/usadisk-videos"  # Caddy proxy → MinIO

# ─── Fetch Loops videos from MySQL ─────────────────────────────
def get_loops_videos():
    cmd = [
        "docker", "exec", "loops-db",
        "mysql", "-u", "loops_admin", "-ploops_admin_pass", "loops_server",
        "-B", "-e",
        "SELECT id, caption, views, likes, duration, created_at FROM videos ORDER BY created_at DESC LIMIT 132;"
    ]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        videos = []
        lines = r.stdout.strip().split('\n')
        if len(lines) > 1:
            for line in lines[1:]:
                parts = line.split('\t')
                if len(parts) >= 6:
                    videos.append({
                        'id': parts[0],
                        'caption': parts[1][:100] if parts[1] else '(제목 없음)',
                        'views': int(parts[2]),
                        'likes': int(parts[3]),
                        'duration': int(parts[4]),
                        'created_at': parts[5],
                    })
        return videos
    except Exception as e:
        print(f"[WARN] Loops DB query failed: {e}")
        return []

# ─── Scan USADISK MP4 files from S3 ────────────────────────────────
def get_usadisk_files():
    """List MP4 files from S3 using rclone lsl."""
    files = []
    try:
        result = subprocess.run(
            ["rclone", "lsl", S3_REMOTE, "--include", "*.mp4", "--timeout", "30s"],
            capture_output=True, text=True, timeout=60
        )
        if result.returncode != 0:
            print(f"[WARN] rclone lsl failed: {result.stderr[:200]}")
            return files

        for line in result.stdout.strip().split('\n'):
            line = line.strip()
            if not line:
                continue
            # Format: size YYYY-MM-DD HH:MM:SS.NNNNNNNNN path/to/file.mp4
            parts = line.split(None, 3)
            if len(parts) < 4:
                continue
            try:
                size = int(parts[0])
            except ValueError:
                continue
            date_str = parts[1]
            time_str = parts[2].split('.')[0]  # drop nanoseconds
            fname = parts[3]

            # Only root-level .mp4 (ignore hls/ subdir)
            if '/' in fname:
                continue

            mtime = datetime.strptime(f"{date_str} {time_str}", "%Y-%m-%d %H:%M:%S")
            mtime = mtime.replace(tzinfo=timezone.utc)

            name_lower = fname.lower()
            if any(k in name_lower for k in ['뉴스', 'news']):
                cat = '📰 뉴스'
            elif any(k in name_lower for k in ['드라마', 'drama']):
                cat = '🎬 드라마'
            elif any(k in name_lower for k in ['예능', '연애', '놓친', '유재석', '꽃보다']):
                cat = '🎯 예능'
            elif any(k in name_lower for k in ['시사', '교양']):
                cat = '📺 시사교양'
            else:
                cat = '📺 기타'

            size_str = f'{size/(1024**3):.1f} GB' if size > 1024**3 else f'{size/(1024**2):.0f} MB'
            files.append({'cat': cat, 'name': fname, 'size': size_str, 'mtime': mtime, 'path': f'/videos/{quote(fname)}'})
        return files
    except Exception as e:
        print(f"[WARN] S3 listing error: {e}")
        return []


def dur_str(s):
    m, s = divmod(s, 60)
    return f"{m}:{s:02d}"

def generate():
    loops = get_loops_videos()
    usadisk = get_usadisk_files()

    now = datetime.now(timezone.utc)

    # Sort USADISK by date (newest first)
    usadisk.sort(key=lambda x: x['mtime'], reverse=True)

    html = f'''<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>온TV코리아 - 비디오 포털</title>
<link rel="icon" href="https://privseai.com/favicon.ico">
<script defer src="{UMAMI_URL}/script.js" data-website-id="{UMAMI_WEBSITE_ID}"></script>
<style>
* {{ margin:0; padding:0; box-sizing:border-box; }}
body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; background: #0b0b10; color: #ddd; }}
.nav {{ display: flex; gap: 4px; background: #13131a; padding: 12px 20px; border-bottom: 1px solid #222; position: sticky; top: 0; z-index: 100; }}
.nav a {{ color: #888; text-decoration: none; padding: 6px 16px; border-radius: 6px; font-size: 13px; font-weight: 500; transition: all 0.15s; }}
.nav a:hover, .nav a.active {{ color: #fff; background: #2a2a38; }}
.nav .brand {{ color: #6c8cff; font-weight: 700; font-size: 15px; margin-right: 16px; }}
.container {{ max-width: 1200px; margin: 0 auto; padding: 20px; }}
.header {{ padding: 20px 0; border-bottom: 1px solid #1e1e28; margin-bottom: 24px; }}
.header h1 {{ font-size: 24px; font-weight: 700; color: #fff; }}
.header .meta {{ color: #666; font-size: 13px; margin-top: 4px; }}
.section {{ margin-bottom: 40px; }}
.section h2 {{ font-size: 18px; font-weight: 600; color: #ccc; margin-bottom: 16px; padding-left: 4px; border-left: 3px solid #6c8cff; padding-left: 12px; }}
.section h2 span {{ color: #6c8cff; font-weight: 400; font-size: 14px; }}
.grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(280px, 1fr)); gap: 12px; }}
.video-card {{ background: #13131a; border-radius: 10px; overflow: hidden; border: 1px solid #1e1e28; transition: border-color 0.15s; }}
.video-card:hover {{ border-color: #3a3a4a; }}
.video-card .thumb {{ background: linear-gradient(135deg, #1a1a28 0%, #252538 100%); height: 120px; display: flex; align-items: center; justify-content: center; color: #555; font-size: 32px; position: relative; }}
.video-card .thumb .dur {{ position: absolute; bottom: 6px; right: 6px; background: rgba(0,0,0,0.7); color: #fff; font-size: 11px; padding: 2px 6px; border-radius: 4px; }}
.video-card .info {{ padding: 10px 12px; }}
.video-card .info .cap {{ font-size: 13px; font-weight: 500; color: #eee; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }}
.video-card .info .stat {{ font-size: 11px; color: #666; margin-top: 4px; }}
.video-card .info .stat span {{ margin-right: 10px; }}
.file-list {{ list-style: none; }}
.file-list li {{ display: flex; align-items: center; padding: 8px 12px; border-radius: 6px; transition: background 0.1s; }}
.file-list li:hover {{ background: #13131a; }}
.file-list li a {{ flex: 1; color: #8ab4f8; text-decoration: none; font-size: 13px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }}
.file-list li a:hover {{ color: #a8d0ff; text-decoration: underline; }}
.file-list li .size {{ color: #555; font-size: 12px; margin-left: 10px; white-space: nowrap; width: 70px; text-align: right; }}
.file-list li .time {{ color: #444; font-size: 11px; margin-left: 8px; white-space: nowrap; width: 36px; text-align: right; }}
.file-list li .cat {{ color: #666; font-size: 11px; width: 60px; text-align: center; }}
.footer {{ text-align: center; padding: 32px 0; color: #333; font-size: 12px; border-top: 1px solid #1e1e28; margin-top: 20px; }}
</style>
</head>
<body>
<div class="nav">
<span class="brand">온TV코리아</span>
<a href="#loops" class="active">🎵 Loops ({len(loops)})</a>
<a href="#usadisk">📥 다운로드 ({len(usadisk)})</a>
<a href="https://privseai.com/loops" target="_blank">🚀 Loops 앱</a>
<a href="/today/today.html">📅 오늘의 다운로드</a>
</div>
<div class="container">

<div class="header">
<h1>🎬 온TV코리아 비디오 포털 (S3)</h1>
<div class="meta">{now.strftime("%Y-%m-%d %H:%M")} UTC · Loops <span style="color:#6c8cff">{len(loops)}</span>개 영상 · USADISK <span style="color:#6c8cff">{len(usadisk)}</span>개 파일 (S3)</div>
</div>

<div class="section" id="loops">
<h2>🎵 Loops 영상 <span>({len(loops)}개 · 총 {sum(v['views'] for v in loops):,}회 조회)</span></h2>
<div class="grid">
'''
    for v in loops:
        cap = v['caption'][:80] if v['caption'] else '(제목 없음)'
        d = dur_str(v['duration'])
        likes_pct = round(v['likes'] / max(v['views'], 1) * 100, 1)
        html += f'''<div class="video-card" onclick="location.href='https://privseai.com/loops/@me/videos/{v['id']}'">
<div class="thumb">🎥<span class="dur">{d}</span></div>
<div class="info">
<div class="cap">{cap}</div>
<div class="stat"><span>👁 {v['views']:,}</span><span>❤️ {v['likes']}</span><span>📅 {v['created_at'][:10]}</span></div>
</div>
</div>
'''
    html += '''</div></div>

<div class="section" id="usadisk">
<h2>📥 USADISK 다운로드 파일 (S3) <span>({len(usadisk)}개)</span></h2>
<ul class="file-list">
'''
    for f in usadisk:
        url = f['path']
        html += f'''<li><span class="cat">{f['cat']}</span><a href="{url}" target="_blank">🎬 {f['name']}</a><span class="size">{f['size']}</span><span class="time">{f['mtime'].strftime("%m/%d")}</span></li>
'''
    html += '''</ul></div>

<div class="footer">
<a href="https://umami.privseai.com/share/d1652e57-71cb-4058-bea2-42ff3e72b18d" target="_blank" style="color:#6c8cff;text-decoration:none;">📊 방문자 통계</a> · 
<a href="/videos/" style="color:#6c8cff;text-decoration:none;">📂 전체 파일</a> · 
<a href="/today/today.html" style="color:#6c8cff;text-decoration:none;">📅 오늘 업로드</a> · 
Updated ''' + now.strftime('%H:%M UTC') + '''
</div>
</div>
</body>
</html>'''

    os.makedirs(os.path.dirname(OUTPUT), exist_ok=True)
    with open(OUTPUT, 'w') as f:
        f.write(html)
    print(f"✅ {OUTPUT} — Loops: {len(loops)}, USADISK (S3): {len(usadisk)}")

if __name__ == '__main__':
    generate()

#!/usr/bin/env python3
"""
Generate today's video download page from S3.
Lists MP4 files modified today from S3 (rustfs:usadisk-videos/) and generates HTML.
"""
import os
import subprocess
from datetime import datetime, timezone
from urllib.parse import quote

S3_REMOTE = "rustfs:usadisk-videos"
OUTPUT = '/var/www/html/today.html'
OUTPUT2 = '/root/puter/today.html'

today = datetime.now(timezone.utc).date()

files = []
total_size = 0

try:
    result = subprocess.run(
        ["rclone", "lsl", S3_REMOTE, "--include", "*.mp4", "--timeout", "30s"],
        capture_output=True, text=True, timeout=60
    )
    if result.returncode == 0:
        for line in result.stdout.strip().split('\n'):
            line = line.strip()
            if not line:
                continue
            parts = line.split(None, 3)
            if len(parts) < 4:
                continue
            try:
                size = int(parts[0])
            except ValueError:
                continue
            date_str = parts[1]
            time_str = parts[2].split('.')[0]
            fname = parts[3]

            # Only root-level .mp4
            if '/' in fname:
                continue

            # Parse mtime and filter by today
            mtime = datetime.strptime(f"{date_str} {time_str}", "%Y-%m-%d %H:%M:%S")
            mtime = mtime.replace(tzinfo=timezone.utc)
            if mtime.date() != today:
                continue

            total_size += size
            name_lower = fname.lower()
            if any(k in name_lower for k in ['뉴스', 'news']):
                cat = '📰 뉴스'
            elif any(k in name_lower for k in ['드라마', 'drama']):
                cat = '🎬 드라마'
            elif any(k in name_lower for k in ['예능', '연애', '놓친', '유재석', '꽃보다']):
                cat = '🎯 예능'
            elif any(k in name_lower for k in ['시사', '교양']):
                cat = '📺 시사교양'
            elif any(k in name_lower for k in ['아침', '모닝', '생방송', '좋은아침', '행복']):
                cat = '☀️ 아침방송'
            else:
                cat = '📺 기타'

            size_str = f'{size/(1024**3):.1f} GB' if size > 1024**3 else f'{size/(1024**2):.0f} MB'
            files.append((cat, fname, size_str, size, mtime.strftime('%H:%M')))
except Exception as e:
    print(f"[WARN] S3 listing error: {e}")

# Group by category
cats = {}
for cat, fname, size_str, size, tm in files:
    cats.setdefault(cat, []).append((fname, size_str, size, tm))

# Build HTML
html = f'''<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>오늘의 다운로드 - {today.strftime('%Y-%m-%d')}</title>
<script defer src="https://umami.privseai.com/script.js" data-website-id="7d3644bc-76f6-4a32-9e23-fc1e881d5980"></script>
<style>
* {{ margin:0; padding:0; box-sizing:border-box; }}
body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; background: #0f0f13; color: #e0e0e0; min-height: 100vh; }}
.container {{ max-width: 1000px; margin: 0 auto; padding: 20px; }}
.header {{ padding: 24px 0; border-bottom: 1px solid #2a2a35; margin-bottom: 28px; }}
.header h1 {{ font-size: 26px; font-weight: 700; color: #fff; }}
.header .meta {{ color: #888; font-size: 14px; margin-top: 6px; }}
.header .meta span {{ color: #6c8cff; font-weight: 600; }}
.category {{ margin-bottom: 32px; }}
.category h2 {{ font-size: 16px; font-weight: 600; color: #aaa; text-transform: uppercase; letter-spacing: 1px; margin-bottom: 12px; padding-left: 4px; cursor: pointer; user-select: none; }}
.category h2:hover {{ color: #6c8cff; }}
.file-list {{ list-style: none; }}
.file-list li {{ display: flex; align-items: center; padding: 10px 14px; border-radius: 8px; transition: background 0.15s; }}
.file-list li:hover {{ background: #1a1a25; }}
.file-list li a {{ flex: 1; color: #8ab4f8; text-decoration: none; font-size: 14px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }}
.file-list li a:hover {{ color: #a8d0ff; text-decoration: underline; }}
.file-list li .size {{ color: #666; font-size: 13px; margin-left: 12px; white-space: nowrap; width: 70px; text-align: right; }}
.file-list li .time {{ color: #555; font-size: 12px; margin-left: 10px; white-space: nowrap; width: 42px; text-align: right; }}
.footer {{ text-align: center; padding: 32px 0; color: #444; font-size: 12px; border-top: 1px solid #2a2a35; margin-top: 20px; }}
</style>
</head>
<body>
<div class="container">
<div class="header">
<h1>📥 오늘의 다운로드 (S3)</h1>
<div class="meta">{today.strftime('%Y년 %m월 %d일')} · <span>{len(files)}</span>개 파일 · <span>{total_size/(1024**3):.1f} GB</span></div>
</div>
'''

for cat in sorted(cats.keys()):
    items = sorted(cats[cat], key=lambda x: x[0])
    html += f'<div class="category"><h2 onclick="toggleList(this)">{cat} ({len(items)})</h2><ul class="file-list">\n'
    for fname, size_str, size, tm in items:
        url = f'/videos/{quote(fname)}'
        html += f'<li><a href="{url}" target="_blank">🎬 {fname}</a><span class="size">{size_str}</span><span class="time">{tm}</span></li>\n'
    html += '</ul></div>\n'

html += '''<div class="footer">
<a href="/videos/" style="color:#6c8cff;text-decoration:none;">📂 전체 파일 보기</a> · <a href="/today/today.html" style="color:#6c8cff;text-decoration:none;">🔄 새로고침</a> · Updated ''' + datetime.now(timezone.utc).strftime('%H:%M') + ''' UTC
</div>
</div>
<script>
function toggleList(h) {
    var ul = h.nextElementSibling;
    if (ul) ul.style.display = ul.style.display === 'none' ? '' : 'none';
}
</script>
</body>
</html>'''

os.makedirs(os.path.dirname(OUTPUT), exist_ok=True)
with open(OUTPUT, 'w') as f:
    f.write(html)
with open(OUTPUT2, 'w') as f:
    f.write(html)
print(f'✅ {OUTPUT} — {len(files)} files, {total_size/(1024**3):.1f} GB (S3)')

#!/usr/bin/env python3
"""
YouTube + Dailymotion Auto-Uploader Template
=============================================
- PIL thumbnail generation (1280×720)
- SEO title/description/tags from structured data
- Upload to YouTube via Data API v3
- Upload to Dailymotion via API (optional)
- Dual-platform publishing

Customize CATEGORIES, CHANNEL_NAME, and YOUTUBE_CATEGORY_ID for your content.
"""

import os, sys, json, pickle, argparse, configparser
from datetime import datetime
from pathlib import Path

# Google API
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

# Thumbnail
from PIL import Image, ImageDraw, ImageFont

SCOPES = ['https://www.googleapis.com/auth/youtube.upload',
          'https://www.googleapis.com/auth/youtube',
          'https://www.googleapis.com/auth/youtubepartner']

BASE_DIR = Path(__file__).parent
SECRET_FILE = BASE_DIR / 'client_secret.json'
TOKEN_FILE = BASE_DIR / 'youtube_token.pickle'
DM_CONFIG = BASE_DIR / 'dailymotion.ini'
THUMB_DIR = BASE_DIR / 'thumbnails'
THUMB_DIR.mkdir(exist_ok=True)

# --- Customize these for your content ---
CHANNEL_NAME = 'Your Channel Name'
YOUTUBE_CATEGORY_ID = '22'  # 22 = Travel & Events
CATEGORIES = {
    'restaurant': {'name': '맛집', 'emoji': '🍜', 'color': '#ff8c42'},
    'cafe': {'name': '카페', 'emoji': '☕', 'color': '#ffd166'},
    'tourist_spot': {'name': '관광지', 'emoji': '🏝️', 'color': '#00c875'},
    'massage_spa': {'name': '마사지', 'emoji': '💆', 'color': '#c882ff'},
    'convenience': {'name': '생활정보', 'emoji': '🏪', 'color': '#64b4ff'},
}

# ============ YOUTUBE AUTH ============

def get_youtube_service():
    """Get authenticated YouTube service (OAuth 2.0 desktop app flow)"""
    creds = None
    if TOKEN_FILE.exists():
        with open(TOKEN_FILE, 'rb') as f:
            creds = pickle.load(f)
    if creds and creds.expired and creds.refresh_token:
        creds.refresh(Request())
    if not creds or not creds.valid:
        if not SECRET_FILE.exists():
            print(f"❌ client_secret.json not found at {SECRET_FILE}")
            print("   Get it from: console.cloud.google.com → APIs & Services → Credentials → OAuth client ID (Desktop app)")
            sys.exit(1)
        flow = InstalledAppFlow.from_client_secrets_file(str(SECRET_FILE), SCOPES)
        creds = flow.run_local_server(port=0, open_browser=False)
        with open(TOKEN_FILE, 'wb') as f:
            pickle.dump(creds, f)
        print("✅ YouTube OAuth token saved")
    return build('youtube', 'v3', credentials=creds)

# ============ DAILYMOTION AUTH ============

def get_dailymotion_creds():
    """Read Dailymotion API credentials from dailymotion.ini"""
    if not DM_CONFIG.exists():
        return None, None
    config = configparser.ConfigParser()
    config.read(str(DM_CONFIG))
    return (
        config.get('dailymotion', 'api_key', fallback=''),
        config.get('dailymotion', 'api_secret', fallback=''),
    )

# ============ THUMBNAIL ============

def find_font(size=48, bold=False):
    candidates = [
        '/usr/share/fonts/truetype/nanum/NanumGothic.ttf',
        '/usr/share/fonts/truetype/nanum/NanumGothicBold.ttf',
        '/usr/share/fonts/truetype/noto/NotoSansKR-Regular.otf',
        '/usr/share/fonts/truetype/noto/NotoSansKR-Bold.otf',
        '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',
    ]
    if bold:
        candidates = [
            '/usr/share/fonts/truetype/nanum/NanumGothicBold.ttf',
            '/usr/share/fonts/truetype/noto/NotoSansKR-Bold.otf',
        ] + candidates
    for path in candidates:
        if os.path.exists(path):
            return path
    return None


def create_thumbnail(item, output_path):
    """Generate 1280x720 YouTube thumbnail from item data"""
    w, h = 1280, 720
    img = Image.new('RGB', (w, h), '#0f1322')
    draw = ImageDraw.Draw(img)

    # Gradient background
    for y in range(h):
        r = int(15 + (26 - 15) * y / h)
        g = int(19 + (35 - 19) * y / h)
        b = int(34 + (50 - 34) * y / h)
        draw.rectangle([0, y, w, y], fill=(r, g, b))

    # Accent bar at bottom
    cat = item.get('category', '')
    accent = CATEGORIES.get(cat, {}).get('color', '#ff8c42')
    for y in range(h - 12, h):
        draw.rectangle([0, y, w, y], fill=accent)

    # Fonts
    fnt_lg = _load_font(64, bold=True) or ImageFont.load_default()
    fnt_md = _load_font(36) or ImageFont.load_default()

    # Category badge (no emoji — PIL doesn't render them)
    cat_info = CATEGORIES.get(cat, {})
    badge_text = cat_info.get('name', '')
    if badge_text:
        draw.text((40, 28), badge_text, fill='#ffffff', font=fnt_md)

    # Title with word wrap
    title = item.get('name_ko', 'Video Title')
    y_pos = 160
    for line in _wrap_text(draw, title, fnt_lg, w - 80):
        draw.text((40, y_pos), line, fill='#ffffff', font=fnt_lg)
        y_pos += 80
        if y_pos > 500: break

    # Subtitle
    subtitle = item.get('name_local', '')
    if subtitle and y_pos < 450:
        draw.text((40, y_pos), subtitle, fill='#a0a8c0', font=fnt_md)

    # Bottom info bar
    parts = []
    if item.get('rating'): parts.append(f"* {item['rating']}/5")
    if item.get('price_range'): parts.append(f"[{item['price_range']}]")
    if item.get('district'): parts.append(f"| {item['district']}")
    if parts:
        draw.text((40, h - 80), ' '.join(parts), fill='#d0d0e0', font=fnt_md)
    draw.text((w - 240, h - 80), CHANNEL_NAME, fill='#5a6380', font=fnt_md)

    img.save(output_path, 'PNG', optimize=True)


def _load_font(size, bold=False):
    fp = find_font(size, bold)
    if fp:
        try: return ImageFont.truetype(fp, size)
        except: pass
    return None


def _wrap_text(draw, text, font, max_width):
    lines, current = [], ''
    for char in text:
        test = current + char
        bbox = draw.textbbox((0, 0), test, font=font)
        if bbox[2] - bbox[0] > max_width and current:
            lines.append(current)
            current = char
        else:
            current = test
    if current: lines.append(current)
    return lines

# ============ SEO CONTENT ============

def generate_content(item):
    """Generate SEO-optimized title, description, tags from structured data"""
    cat = item.get('category', '')
    cat_info = CATEGORIES.get(cat, {})
    name = item.get('name_ko', '')

    title = f"{cat_info.get('emoji', '')} {name} | {cat_info.get('name', '')} 추천"

    desc_lines = [f"{name} | 상세 정보"]
    if item.get('address'): desc_lines.append(f"* 주소: {item['address']}")
    if item.get('phone'): desc_lines.append(f"* 전화: {item['phone']}")
    if item.get('hours'): desc_lines.append(f"* 영업시간: {item['hours']}")
    if item.get('description_ko'): desc_lines.append(f"\n* {item['description_ko']}")
    if item.get('tips'): desc_lines.append(f"\n* TIP: {item['tips']}")
    desc_lines.append(f"\n#Travel #{cat_info.get('name', '')} #Vlog")

    tags = ['travel', 'vlog', 'guide']
    if cat_info.get('name'): tags.append(cat_info['name'])
    if item.get('tags'): tags.extend(item['tags'].split(',')[:10])

    return {
        'title': title[:100],
        'description': '\n'.join(desc_lines)[:5000],
        'tags': tags[:30],
        'category_id': YOUTUBE_CATEGORY_ID,
    }

# ============ YOUTUBE UPLOAD ============

def upload_youtube(video_path, item, privacy='public'):
    """Upload video to YouTube with thumbnail + SEO metadata"""
    service = get_youtube_service()
    content = generate_content(item)

    # Generate thumbnail
    thumb_name = f"thumb_{Path(video_path).stem}.png"
    thumb_path = str(THUMB_DIR / thumb_name)
    create_thumbnail(item, thumb_path)

    # Upload video
    body = {
        'snippet': {
            'title': content['title'],
            'description': content['description'],
            'tags': content['tags'],
            'categoryId': content['category_id'],
        },
        'status': {
            'privacyStatus': privacy,
            'selfDeclaredMadeForKids': False,
        }
    }

    media = MediaFileUpload(video_path, chunksize=-1, resumable=True)
    request = service.videos().insert(part=','.join(body.keys()), body=body, media_body=media)

    response = None
    while response is None:
        status, response = request.next_chunk()
        if status:
            print(f"   [YouTube] Progress: {int(status.progress() * 100)}%")

    video_id = response.get('id')
    print(f"   [YouTube] https://youtu.be/{video_id}")

    if os.path.exists(thumb_path):
        service.thumbnails().set(videoId=video_id, media_body=MediaFileUpload(thumb_path)).execute()
        print(f"   [YouTube] Thumbnail set")

    return video_id

# ============ DAILYMOTION UPLOAD ============

def upload_dailymotion(video_path, item, published=True):
    """Upload video to Dailymotion with metadata"""
    api_key, api_secret = get_dailymotion_creds()
    if not api_key or not api_secret:
        print("   [Dailymotion] Skipped — no credentials in dailymotion.ini")
        return None

    from dailymotion import Dailymotion
    content = generate_content(item)

    # Step 1: Upload (scope: upload_videos)
    d = Dailymotion()
    d.set_grant_type('client_credentials',
        api_key=api_key, api_secret=api_secret, scope=['upload_videos'])

    print(f"   [Dailymotion] Uploading...")
    result = d.upload(str(video_path))
    if not result or 'id' not in result:
        print(f"   [Dailymotion] Upload failed: {result}")
        return None

    video_id = result['id']
    print(f"   [Dailymotion] Uploaded! ID: {video_id}")

    # Step 2: Set metadata (scope: manage_videos — re-authenticate)
    d.set_grant_type('client_credentials',
        api_key=api_key, api_secret=api_secret, scope=['manage_videos'])

    tags_str = ','.join(content['tags'][:15])
    d.post(f'/video/{video_id}', {
        'title': content['title'][:255],
        'description': content['description'][:5000],
        'tags': tags_str,
        'published': 'true' if published else 'false',
    })

    print(f"   [Dailymotion] https://www.dailymotion.com/video/{video_id}")
    return video_id

# ============ CLI ============

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='YouTube + Dailymotion Publisher')
    parser.add_argument('video', nargs='?', help='Video file path')
    parser.add_argument('--to', choices=['youtube', 'dailymotion', 'both'],
                       default='youtube', help='Publish target')
    parser.add_argument('--dm-only', action='store_true', help='Dailymotion only')
    parser.add_argument('--privacy', choices=['public','unlisted','private'], default='public')
    parser.add_argument('--auth-only', action='store_true', help='YouTube OAuth only')
    parser.add_argument('--thumbnail-only', action='store_true', help='Generate thumbnail only')
    args = parser.parse_args()

    if args.auth_only:
        get_youtube_service()
        print("✅ YouTube auth OK")
        sys.exit(0)

    # Determine target
    to_yt = args.to in ('youtube', 'both') and not args.dm_only
    to_dm = args.to in ('dailymotion', 'both') or args.dm_only

    if args.thumbnail_only:
        item = {'name_ko': Path(args.video).stem, 'category': 'tourist_spot'} if args.video else {}
        out = str(THUMB_DIR / 'demo_thumbnail.png')
        create_thumbnail(item, out)
        print(f"✅ Thumbnail: {out}")
        sys.exit(0)

    if not args.video:
        parser.print_help()
        sys.exit(1)

    # Build item from filename or pass custom data
    item = {'name_ko': Path(args.video).stem, 'category': 'tourist_spot'}

    # Upload
    if to_yt and to_dm:
        print(f"\n{'='*50}\n📤 Dual upload: YouTube + Dailymotion\n{'='*50}")
        yt_id = upload_youtube(args.video, item, args.privacy)
        dm_id = upload_dailymotion(args.video, item)
        print(f"\n✅ YouTube: https://youtu.be/{yt_id}")
        if dm_id: print(f"✅ Dailymotion: https://www.dailymotion.com/video/{dm_id}")
    elif to_dm:
        upload_dailymotion(args.video, item)
    else:
        upload_youtube(args.video, item, args.privacy)

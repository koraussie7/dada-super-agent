#!/usr/bin/env python3
"""Upload recipe shorts to @kpopinmyanmar YouTube channel with kstore.privseai.com links."""
import json, sys, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from youtube_shorts_uploader import get_authenticated_service, upload_short

SHORTS_DIR = Path("/var/www/shorts")
UPLOADED_LOG = Path.home() / ".youtube" / "uploaded_log.json"

recipes = [
    {
        "file": SHORTS_DIR / "recipe_Lf44Fk7H24s.mp4",
        "title": "Kimchi Fried Rice 레시피 🔥 #Shorts",
        "desc": "#김치볶음밥 #kfood #shorts\n🛒 kstore.privseai.com\n🎬 @kpopinmyanmar",
        "tags": ["kfood", "kimchi", "fried rice", "korean food", "recipe", "shorts"]
    },
    {
        "file": SHORTS_DIR / "recipe_TA3Uo3a9674.mp4",
        "title": "Tteokbokki 떡볶이 레시피 🌶️ #Shorts",
        "desc": "#떡볶이 #kfood #shorts\n🛒 kstore.privseai.com\n🎬 @kpopinmyanmar",
        "tags": ["kfood", "tteokbokki", "korean food", "recipe", "shorts", "spicy"]
    },
    {
        "file": SHORTS_DIR / "recipe_roA-HHX9-GU.mp4",
        "title": "Authentic Tteokbokki 전통 떡볶이 🥘 #Shorts",
        "desc": "#떡볶이 #전통 #kfood #shorts\n🛒 kstore.privseai.com\n🎬 @kpopinmyanmar",
        "tags": ["kfood", "tteokbokki", "traditional", "korean food", "recipe", "shorts"]
    }
]

def load_uploaded():
    if UPLOADED_LOG.exists():
        try: return json.loads(UPLOADED_LOG.read_text())
        except: pass
    return []

def save_uploaded(uploaded):
    UPLOADED_LOG.write_text(json.dumps(uploaded, indent=2, ensure_ascii=False))

def main():
    print("=" * 50)
    print("🍳 Recipe Shorts Uploader")
    print("=" * 50)
    service, _ = get_authenticated_service()
    if not service:
        print("❌ Authentication failed!")
        return 1
    uploaded = load_uploaded()
    uploaded_names = {u.get("local_file") for u in uploaded}
    results = []
    for r in recipes:
        f = r["file"]
        if f.name in uploaded_names:
            print(f"⏭️  Already uploaded: {f.name}")
            continue
        if not f.exists():
            print(f"❌ File not found: {f.name}")
            continue
        print(f"\n📤 Uploading: {f.name} ({f.stat().st_size/1024/1024:.1f}MB)")
        vid = upload_short(service, str(f), r["title"], r["desc"], r["tags"], privacy="public")
        if vid:
            uploaded.append({
                "local_file": f.name, "video_id": vid,
                "title": r["title"], "channel": "@kpopinmyanmar",
                "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                "url": f"https://youtube.com/shorts/{vid}",
            })
            save_uploaded(uploaded)
            results.append((f.name, vid))
        if r != recipes[-1]:
            print("⏳ Waiting 30s...")
            time.sleep(30)
    print(f"\n{'=' * 50}")
    print(f"✅ Uploaded {len(results)}/{len(recipes)} shorts")
    for name, vid in results:
        print(f"  📹 {name} → https://youtube.com/shorts/{vid}")
    return 0

if __name__ == "__main__":
    sys.exit(main())

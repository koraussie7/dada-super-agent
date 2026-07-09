# Shorts → K-Store Product Linking

## Architecture

```
YouTube Short Description          kstore.privseai.com
┌─────────────────────────┐        ┌─────────────────┐
│ Kimchi Fried Rice 🍳    │   →    │ /product.php?id=kimchi │
│ 🛒 Get Bibigo Kimchi    │        │ Recipe: 김치볶음밥    │
│ 👉 kstore.privseai.com  │        │ Price: $17.99        │
└─────────────────────────┘        └─────────────────┘
```

## Three Scripts to Update in Parallel

When adding a new recipe short with a kstore product:

### 1. kfood_shorts_generator.py — KFOOD_PRODUCTS dict
```python
"레시피키": {
    "product": "Product Name",
    "price": "$XX.XX",
    "link": "https://kstore.privseai.com/product.php?id=xxx",
    "tags": ["#Tag1", "#Tag2"],
}
```

### 2. process_recipe_shorts.py — recipes[] array
```python
{"id": "short_id", "title_en": "Eng Title 🍳", "title_ko": "한국어 제목 🍳",
 "product": "Product Name", "price": "$XX.XX",
 "src": "/root/kfood_sources/date/ID.mp4",
 "url": "https://kstore.privseai.com/product.php?id=xxx",
 "store_name": "K-Store",
 "summary": "한국어 요약 텍스트",
 "narration_ko": "한국어 TTS 내레이션 텍스트..."}
```

### 3. upload_recipe_shorts.py — recipes[] array
```python
{"file": SHORTS_DIR / "recipe_ID.mp4",
 "title": "한국어 제목 🍳 #Shorts",
 "desc": "#tag1 #tag2\n설명 텍스트\n🛒 Get Product: https://kstore.privseai.com/product.php?id=xxx\n🎬 @kpopinmyanmar",
 "tags": ["tag1", "tag2"],
 "url": "https://kstore.privseai.com/product.php?id=xxx"}
```

### 4. index.php — product.php (if new product)
See SKILL.md → **kstore PHP Store Management** section for adding products.

## Current 10 K-Food Product Mappings

| YouTube ID | Short File | Korean | Store ID | Store URL |
|-----------|------------|--------|----------|-----------|
| Lf44Fk7H24s | recipe_Lf44Fk7H24s.mp4 | 김치볶음밥 | `kimchi` | /product.php?id=kimchi |
| TA3Uo3a9674 | recipe_TA3Uo3a9674.mp4 | 떡볶이 | `tteok` | /product.php?id=tteok |
| roA-HHX9-GU | recipe_roA-HHX9-GU.mp4 | 전통 떡볶이 | `tteok` | /product.php?id=tteok |
| _future_ | _future_ | 불닭볶음면 | `buldak` | /product.php?id=buldak |
| _future_ | _future_ | 불고기 | `bulgogi` | /product.php?id=bulgogi |
| _future_ | _future_ | 김밥 | `gimbap` | /product.php?id=gimbap |
| _future_ | _future_ | 된장찌개 | `doenjang` | /product.php?id=doenjang |
| _future_ | _future_ | 잡채 | `japchae` | /product.php?id=japchae |
| _future_ | _future_ | 호떡 | `hotteok` | /product.php?id=hotteok |
| _future_ | _future_ | 팥빙수 | `bingsu` | /product.php?id=bingsu |

## YouTube Channel

- **@kpopinmyanmar** — recipe shorts channel (17 uploaded)
- **@k-anim-d6l** — Korean recipe animation channel (target)
- Shorts uploaded via `youtube_shorts_uploader.py` with OAuth
- Upload log: `~/.youtube/uploaded_log.json`

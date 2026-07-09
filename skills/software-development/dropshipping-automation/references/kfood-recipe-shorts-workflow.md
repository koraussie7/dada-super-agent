# K-Food Recipe Shorts → Store Workflow

## Pipeline
```
1. TRENDING SEARCH (kfood_scraper.py)
   └→ Search YouTube/IG for high-view Korean recipe shorts
   └→ Sort by views + duration (15-60s ideal)
   └→ Download via yt-dlp

2. SHORT GENERATION (kfood_shorts_generator.py)
   └→ Take source video OR generate text-based short
   └→ 9:16 vertical crop, 15-20s duration
   └→ edge-tts narration (en-US-JennyNeural / ko-KR-SunHiNeural)
   └→ Sentence-boundary SRT subtitles burned into video
   └→ Product price overlay at end (🛒 Product Name $Price)
   └→ Output → /var/www/shorts/

3. STORE LINKING
   └→ Each short maps to kstore.privseai.com/product.php?id=X
   └→ Product page has Buy Now + social share buttons
   └→ Recipe link on product page ties back to the recipe

4. 3-PLATFORM PUBLISH
   └→ Instagram Reels (+ Infolink/AutoDM)
   └→ TikTok Shop (+ product tag)
   └→ YouTube Shorts (+ description link to kstore)
```

## Key Files

| File | Path | Purpose |
|------|------|---------|
| K-Food Generator | `/root/scripts/kfood_shorts_generator.py` | 10 recipes → narrated shorts with product overlay |
| Trending Scraper | `/root/scripts/kfood_scraper.py` | YouTube search → top 10 by views → download |
| Store Frontend | `/var/www/dropship/index.php` | 28 K-products grid, Apple-style |
| Product Detail | `/var/www/dropship/product.php?id=X` | Per-product page with Buy Now + social |
| Caddy Config | `/etc/caddy/Caddyfile` | `kstore.privseai.com` → `/var/www/dropship` |
| Shorts Dir | `/var/www/shorts/` | All generated shorts served here |

## Commands

```bash
# Generate a recipe short (English narration)
python3 /root/scripts/kfood_shorts_generator.py --recipe "떡볶이" --lang en

# Generate all 10 recipes (English + Korean = 20 shorts)
python3 /root/scripts/kfood_shorts_generator.py --batch

# Scrape trending Korean recipe shorts from YouTube
python3 /root/scripts/kfood_scraper.py --trending

# Download top trending videos
python3 /root/scripts/kfood_scraper.py --download
```

## Top K-Food Products (Margin Analysis)

| Recipe | Product | Cost | Sell | Margin | Weight |
|--------|---------|:----:|:----:|:------:|:------:|
| 떡볶이 | CJ Tteokbokki Sauce + Rice Cake | $3 | $11 | **73%** | 200g |
| 김치볶음밥 | Bibigo Kimchi 500g | $5 | $18 | **72%** | 500g |
| 불닭볶음면 | Samyang Buldak Noodle 5pk | $4 | $15 | **73%** | 150g |
| Korean Fried Chicken | KFC Sauce + Coating Mix | $4 | $12 | **67%** | 250g |
| 김밥 | Korean Seaweed 20pk | $2 | $8 | **75%** | 30g |
| 불고기 | CJ Bibigo Bulgogi Sauce | $5 | $14 | **64%** | 200g |
| 된장찌개 | Sempio Doenjang 500g | $3 | $10 | **70%** | 500g |
| 잡채 | Korean Sweet Potato Noodle 1kg | $4 | $10 | **60%** | 1kg |
| 호떡 | Sweet Rice Pancake Mix 500g | $3 | $10 | **70%** | 500g |
| 팥빙수 | Red Bean Paste + Condensed Milk | $5 | $12 | **58%** | 300g |

## Verified Trending Videos (2026-06-13)

| Recipe | Views | Channel | Downloaded | 
|--------|:-----:|:--------|:----------:|
| Korean Cheese Corn Dog | 17.7M | 먹방 | ❌ too large |
| Tteokbokki | 14.5M | 요리 | ❌ |
| Korean Fried Chicken | 7.6M | 요리 | ❌ |
| Kimchi Fried Rice | 6.0M | 요리 | ✅ 18MB |
| Tteokbokki (ASMR) | 5.3M | 요리 | ✅ 29MB |
| Korean Corn Dog | 4.4M | GoldenGully | ❌ |
| Korean side dishes | 4.4M | 윤이련 | ✅ 13MB |
| Doenjang Jjigae | 3.5M | 요리 | ❌ |
| Tteokbokki street | 3.2M | ASMR | ❌ |
| Tuna Kimchi Jjigae | 3.2M | 요리 | ❌ |
| Bulgogi | 3.1M | 요리 | ❌ |

## Pitfalls

1. **TTS asyncio**: `generate_tts()` is `async def`. Call with `await` from an async function. `main()` wraps everything in `asyncio.run()`. Never `asyncio.run()` inside an async function.

2. **PHP permissions**: Store PHP files must be 644 (not 600). PHP-FPM runs as www-data and cannot read 600 files.

3. **yt-dlp limits**: 10MB/min download cap on this server. Large videos (>50MB) will fail. Use `--max-filesize 50M` to avoid hanging.

4. **Multi-platform**: User expects ALL 3 platforms (Instagram + TikTok + YouTube) linked simultaneously. Never suggest just one.

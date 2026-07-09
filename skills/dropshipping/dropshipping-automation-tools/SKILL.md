---
name: dropshipping-automation-tools
description: K-dropshipping 자동화 툴킷 — 27개 GitHub 오픈소스 툴, supplier 가입 레시피, 브라우저 자동화 패턴, kstore PHP store, shorts product linking, Korean TTS/SRT enhancement
triggers:
  - kstore
  - dropshipping
  - supplier signup
  - social media automation
  - account automation
  - reddit marketing
  - product image generation
  - instagram automation
  - wechat publish
  - shorts store linking
  - product video link
  - recipe shorts product
  - drama torrent
  - election shorts
  - viral content
  - payment page
  - supply chain
  - Caddy subdomain
  - Korean SRT
  - TTS narration
  - recipe shorts enhancement
  - kfood
  - k-beauty
  - k-pop
  - product page
  - nyaa
  - torrent search
  - torrent download
---

# K-Dropshipping Automation Toolkit

kstore.privseai.com 자동화를 위한 통합 툴킷.

## Architecture: Dual-Domain Pattern

This store uses two separate domains for frontend + backend:

| Domain | Type | Tech | Status | Purpose |
|--------|------|------|--------|---------|
| **kstore.privseai.com** | Customer storefront | Custom PHP (`/var/www/dropship/`) | LIVE ✅ | Product browsing, 38 products |
| **k-store.privseai.com** | WooCommerce backend | WordPress Docker (`/data/www/k-store/`) | ⚠️ Docker must be running | Cart, checkout, payment, order mgmt |

**How they connect:** The PHP storefront at kstore.privseai.com has "Source →" buttons linking to Google search (not WooCommerce). Orders are fetched from k-store.privseai.com's WooCommerce REST API by `k-auto-order.py` (cron every 15 min). If the WooCommerce Docker is down, **no orders are processed** — $0 revenue regardless of storefront visitor counts.

**Diagnose when no orders come in despite store looking fine:**
```bash
docker ps | grep kstore-wp           # Docker running?
curl -sI https://k-store.privseai.com | head -1  # Expect 200, not 525
curl -s https://kstore.privseai.com/ | grep -oP '\d+ products'  # Products visible?
```

**To restart WooCommerce Docker:**
```bash
cd /mnt/storage/docker/wp-kstore && docker compose up -d
# Check logs: docker logs kstore-wp --tail 20
```

**Docker compose location:** `/mnt/storage/docker/wp-kstore/docker-compose.yml`
- WordPress: `kstore-wp` container, port 8084 (internal), files at `/data/www/k-store/`
- MariaDB: `kstore-db` container, data at `/data/db/k-store/`
- phpMyAdmin: `kstore-pma` container, port 8085

## Quick Links

| Reference | 내용 |
|-----------|------|
| `references/account-automation-tools.md` | 27개 툴 전체 목록 (Repo + 용도) |
| `references/supplier-signup-recipes.md` | Zendrop/Spocket 등 supplier 가입 레시피 |
| `references/gmail-creator-supplier-signup.md` | Gmail 생성 성공 패턴 + Spocket hCaptcha 이슈 |
| `references/shorts-store-linking.md` | 숏츠 영상 → kstore 상품 링크 연결 패턴 + 10개 레시피 매핑 |
| `references/korean-shorts-enhancement.md` | 한국어 텍스트/SRT/TTS 내레이션 workflow + FFmpeg drawtext 패턴 |
| `references/youtube-metadata-fallback.md` | YouTube oEmbed로 메타데이터 추출 (yt-dlp 차단시 fallback) |
| `references/drama-torrent-pipeline.md` | EZTV API + aria2c 드라마 토렌트 다운로드 파이프라인 |

## ✅ Installed Tools

| Tool | Location | How to Run |
|------|----------|------------|
| **Reddit Auto Promoter** | `/root/reddit-auto-promoter/` | `cd /root/reddit-auto-promoter && python3 bot.py` |
| **Flux Image Gen** | `/root/scripts/kstore_flux_gen.py` | `export REPLICATE_API_TOKEN='...' && python3 /root/scripts/kstore_flux_gen.py` |
| **Auto-Gmail-Creator** | `/root/Auto-Gmail-Creator/auto_gmail_creator_linux.py` | Selenium + webdriver-manager |
| **kstore_image_gen.py** | `/root/scripts/kstore_image_gen.py` | `python3 /root/scripts/kstore_image_gen.py` |
| **Recipe Shorts** | `/root/scripts/process_recipe_shorts.py` | `python3 /root/scripts/process_recipe_shorts.py` |
| **K-Food Generator** | `/root/scripts/kfood_shorts_generator.py` | `python3 /root/scripts/kfood_shorts_generator.py` |
| **YouTube Uploader** | `/root/scripts/upload_recipe_shorts.py` | `python3 /root/scripts/upload_recipe_shorts.py` |
| **Election Shorts** | `/root/scripts/election_fraud_shorts.py` | `python3 /root/scripts/election_fraud_shorts.py --list` |
| **Batch Download** | `scripts/batch-download.sh` | `bash ~/.hermes/skills/dropshipping/dropshipping-automation-tools/scripts/batch-download.sh` |

## ✅ Supplier Signed Up

- **Zendrop** — koreadrama999@gmail.com
- **CJ Dropshipping** — already linked via kstore

---

## kstore PHP Store Management

**Structure:** `/var/www/dropship/`
- `index.php` — main product grid: `$products[]` array + `$cats` + card rendering (241 lines, inline CSS)
- `product.php` — individual product detail page: `product.php?id=X` (180 lines, Astro-style design)
- `data/` — empty (all products inlined in PHP arrays — no DB)
- Caddy: `kstore.privseai.com { root * /var/www/dropship; php_fastcgi ... }` (in `/etc/caddy/Caddyfile`)

**K-Food Products (product.php, linked to recipe shorts):**

| ID | Product | Price | Recipe | Brand |
|----|---------|-------|--------|-------|
| `buldak` | Samyang Buldak Spicy Noodle 5pk | $14.99 | 떡볶이 | Samyang |
| `kimchi` | CJ Bibigo Kimchi 500g | $17.99 | 김치볶음밥 | Bibigo |
| `tteok` | CJ Tteokbokki Sauce + Rice Cake | $10.99 | 떡볶이 | CJ |
| `kfc` | Korean Fried Chicken Sauce | $11.99 | KFC | CJ |
| `bulgogi` | CJ Bibigo Bulgogi Sauce | $13.99 | 불고기 | Bibigo |
| `doenjang` | Sempio Doenjang 500g | $9.99 | 된장찌개 | Sempio |
| `gimbap` | Korean Seaweed 20pk + Kimbap Kit | $7.99 | 김밥 | Korean |
| `japchae` | Korean Sweet Potato Noodle 1kg | $9.99 | 잡채 | Korean |
| `hotteok` | Sweet Rice Pancake Mix 500g | $9.99 | 호떡 | Korean |
| `bingsu` | Red Bean Paste + Condensed Milk Set | $11.99 | 팥빙수 | Korean |

**Adding a product (parallel update: index.php + product.php):**
1. **index.php:** Add entry to `$products[]` with ALL fields: `'id' => 'xxx'`, `'recipe' => '레시피명'`, `'cat' => 'k-food'`, `'img' => '...'`
2. **product.php:** Add entry to `$products[]` with detail page data: `'id'`, `'recipe'`, `'desc'`, `'price'`, `'orig'`, `'img'`
3. Products with `'id'` auto-link to `/product.php?id=X` (the card button checks `isset($p['id'])`)
4. Products without `'id'` link to Google search (legacy fallback)
5. Verify: `curl -sI https://kstore.privseai.com/?cat=k-food` → HTTP/2 200
6. Verify: `curl -sI https://kstore.privseai.com/product.php?id=xxx` → HTTP/2 200

**Important:** The buy button on product.php points to `https://youtube.com/@kpopinmyanmar` (not CJ Dropshipping anymore). Update if checkout integration changes.

**Categories:** `$cats = ['k-beauty', 'k-snacks', 'k-food', 'k-pop']`
- K-Food was added June 14 2026 — maps to recipe shorts
- Adding new category = add string to `$cats` array + add `'cat' => 'new-cat'` to product entries
- The category appears as a pill button at the top of the store

**Full product-to-shorts linking checklist:** See `references/shorts-store-linking.md`

---

## Caddy Subdomain Linking Pattern

For serving the same static site on multiple subdomains (payment, supply, etc.):

```caddy
# Add to /etc/caddy/Caddyfile.kbizhub
payment1.privseai.com {
    encode zstd gzip
    root * /var/www/kbizhub/public
    file_server
}
supply.privseai.com {
    encode zstd gzip
    root * /var/www/kbizhub/public
    file_server
}
```

Then reload: `caddy reload --config /etc/caddy/Caddyfile`
Verify: `curl -sI https://subdomain.privseai.com` → expect **HTTP/2 200**

**Common SSL error (525):** Cloudflare can reach origin but origin has no matching Caddy config. Fix by adding the Caddy entry and reloading. The server responds with 525 when Caddy doesn't handle the subdomain even though Cloudflare proxies it.

**Cloudflare DNS check:** `dig +short subdomain.privseai.com` should show Cloudflare IPs (188.114.97.3, 188.114.96.3). If empty, add a DNS A record first.

**Caddyfile structure:** 
- `/etc/caddy/Caddyfile` imports `Caddyfile.kbizhub` 
- Edit the fragment file, then `caddy reload`

---

## Shorts → K-Store Product Linking

Three scripts must be updated in parallel when adding new recipe-content videos:

| Script | What to update | Key fields |
|--------|---------------|------------|
| `kfood_shorts_generator.py` | `KFOOD_PRODUCTS` dict | product, price, link (kstore product.php URL), tags |
| `process_recipe_shorts.py` | `recipes[]` array | src, url, store_name, title_ko, summary, narration_ko |
| `upload_recipe_shorts.py` | `recipes[]` array | file path, title, desc (with product-specific kstore link), url |

**Current 10 K-Food recipe mappings:** See `references/shorts-store-linking.md` for exact IDs and all 10 mappings.

---

## Korean Text + SRT + TTS Narration

`process_recipe_shorts.py` recipes now support full Korean enhancement. Details in `references/korean-shorts-enhancement.md`.

**Recipe metadata fields for Korean support:**
- `title_ko` — Korean recipe name (displayed top of video)
- `summary` — Korean summary text (mid-video overlay)
- `narration_ko` — Full Korean TTS narration text

**TTS Voice Selection:**
| Content Type | Voice | When to Use |
|-------------|-------|-------------|
| Recipe shorts (Korean) | `ko-KR-SunHiNeural` | Korean audience, kstore linked |
| Election shorts (English) | `en-US-JennyNeural` | Global audience, viral content |
| General English | `en-US-JennyNeural` or `en-GB-SoniaNeural` | International reach |

**Pipeline stages:**
1. edge-tts generates narration audio + SRT subtitles
2. FFmpeg drawtext: Korean title (top y=3%), product (y=82%), link (y=90%)
3. SRT burned into video via FFmpeg `subtitles` filter (force_style FontSize=18, MarginV=120)
4. BGM mixed with narration audio (BGM volume=0.25, narration volume=1.4)

**Pitfalls:**
- edge-tts requires internet to Microsoft servers. On this server it often times out → gracefully falls back to BGM-only
- YouTube CDN blocks yt-dlp video downloads from this server → use `--extractor-args "youtube:player_client=android"` (see YouTube Download Workaround)
- For election shorts, always use **English** TTS (`en-US-JennyNeural`) unless the user explicitly asks for Korean
- FFmpeg filter complex can get too complex with drawtext + subtitles + crop + scale + audio mixing all in one command → split into stages: crop first, then add text, then mix audio + burn SRT

---

## Payment Page Design

- **Domains:** `payment.kbizlink.com`, `payment1.privseai.com`, `supply.privseai.com`
- **Source:** `/var/www/kbizhub/public/` (Astro static build)
- **Content:** DADA Payment landing page with Korean text, PG integrations, Hyperswitch, pricing
- **Sub-pages:** `/payment/`, `/pricing/`

---

## Drama Torrent Pipeline (Content Acquisition)

Alternative content source when USADISK can't find specific K-dramas.
**Prefer Nyaa.si over EZTV for K-drama** — EZTV primarily hosts Western TV shows, while Nyaa is the primary source for Asian content. See `references/drama-torrent-pipeline.md` for search patterns.

**Script:** `/root/scripts/drama_torrent_pipeline.py`
**Downloader:** `aria2c` (BitTorrent support built-in)
**Search:** EZTV API (`https://eztvx.to/api/get-torrents?search=...&limit=10`)

**Workflow:** Search EZTV → pick highest-seeds → download via aria2c → process into 9:16 shorts

**Source files:** Downloaded to `/data/drama_torrent_downloads/`
**Output shorts:** `/var/www/shorts/drama_torrent/`

**Key command patterns:**
- `python3 drama_torrent_pipeline.py --search "drama name"` — find magnet links
- `python3 drama_torrent_pipeline.py --download "drama name"` — search + auto-download best result
- `python3 drama_torrent_pipeline.py --magnet "magnet:?xt=..."` — download from any source

**Pitfalls & limitations:** See `references/drama-torrent-pipeline.md`

**When EZTV search fails (fuzzy results):** Use `web_search` to find the magnet link externally, then pipe it into `--magnet`.

---

## YouTube Video Download Workaround (yt-dlp + Android Client)

YT-DLP **can** download on this server, but YouTube CDN throttles it heavily. Use the android player client extractor:

```bash
yt-dlp -f "worst[protocol=https]" \
  --extractor-args "youtube:player_client=android" \
  --socket-timeout 30 \
  --retries 5 \
  --retry-sleep 10 \
  --no-warnings \
  -o "/path/output.mp4" \
  "https://www.youtube.com/watch?v=VIDEO_ID"
```

**Key flags:**
- `--extractor-args "youtube:player_client=android"` — uses android API endpoint (not blocked by this server)
- `--retries 5 --retry-sleep 10` — handles the frequent stalls (speed can drop from 7MiB/s to 0)
- `-f "worst[protocol=https]"` — lowest quality to minimize download interruptions
- `--socket-timeout 30` — prevents hanging on stalled connections

**Pattern for batch downloads** — sequential with per-file retry, no parallelism (server bandwidth can't handle concurrent downloads):

```bash
for item in "${VIDEOS[@]}"; do
    VID="${item%%:*}"
    NAME="${item##*:}"
    OUT="$SRC_DIR/$NAME.mp4"
    if [ -f "$OUT" ] && [ -s "$OUT" ]; then continue; fi
    yt-dlp --extractor-args "youtube:player_client=android" \
      --retries 5 --retry-sleep 10 --socket-timeout 30 \
      -f "worst[protocol=https]" -o "$OUT" \
      "https://www.youtube.com/watch?v=$VID"
done
```

**Pitfalls:**
- Speed fluctuates wildly (35KiB/s → 7MiB/s → stall)
- Stalls are common at certain download percentages (36%, 71% observed)
- Retry handles stalls; `--retry-sleep 10` gives YouTube CDN time to recover
- Total download time per 30MiB video: ~3-10 minutes
- **Do NOT** run multiple downloads in parallel — server bandwidth can't sustain it
- For predictable results, process one video at a time sequentially

## YouTube Metadata Extraction (oEmbed Fallback)

When yt-dlp can't download from this server (YouTube CDN blocking), use youtube.com/oembed API:

```python
import urllib.request, json
url = f"https://www.youtube.com/oembed?url=https://youtube.com/watch?v={VIDEO_ID}&format=json"
req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
with urllib.request.urlopen(req, timeout=8) as resp:
    data = json.loads(resp.read())
    title = data.get('title', '?')
    channel = data.get('author_name', '?')
```

This provides: title, author_name (channel), thumbnail_url, type — no API key needed. Returns reliably even when yt-dlp is blocked. See `references/youtube-metadata-fallback.md` for full pattern.

---

## Election Fraud Shorts Generator

`/root/scripts/election_fraud_shorts.py` creates shorts from viral global election fraud videos:
- `--list` — show 10 curated videos with English summaries
- `--download N` — uses yt-dlp with android extractor (see YouTube Download Workaround above)
- `--process N` — create short from cached video
- `--process-all` — batch process all cached
- Narration uses **English** (`en-US-JennyNeural`) for global audience (contrast: recipe shorts use Korean)
- Each short: country-flagged title overlay + English summary + channel name + English TTS + English SRT + BGM

**Source mapping (10 videos):** Hardcoded in `VIDEOS` array. Each has: `id`, `vid` (YouTube), `title_en`, `title_ko`, `channel`, `country`, `summary`, `narration` (English TTS text).

**Pitfall — Server CPU overload:** This server runs `universe-hls-worker.service` that spawns 10+ ffmpeg HLS encoding processes concurrently. Check CPU load BEFORE running shorts generation:
```bash
uptime  # load average should be under 10
```
If load is 80+, stop the HLS worker first:
```bash
systemctl stop universe-hls-worker.service
systemctl disable universe-hls-worker.service --now
# Generate shorts, then re-enable:
systemctl enable universe-hls-worker.service --now
```
Use `nice -n 19` for shorts generation to avoid starving other processes.

**SSD/temp directory:** FFmpeg intermediate files go to `/tmp/`. Monitor space with `df -h /tmp`. Large source files (>200MB as with 2000 Mules doc) can fill tmp fast.

---

## Browser Automation Notes

- **Selenium + webdriver-manager** → Chrome 149 ✅ (preferred — user said "셀레니엄으로 잘해봐")
- **undetected-chromedriver** → Chrome 149 ❌ (crashes consistently)
- **Playwright** → fallback for Cloudflare-free SPAs
- **hCaptcha** → cannot bypass headlessly; user must complete on MacBook
- **Google login** → always blocked headless; use OAuth API

### ⚠️ Pitfall: Google Bot Detection

Google services (Blogger, AdSense, YouTube) are highly aggressive at detecting and blocking headless browser automation. Direct login attempts via Selenium/Playwright will almost always fail, resulting in timeouts or CAPTCHA loops. Prefer manual login on a physical device (MacBook) or using official OAuth APIs where available. Browser tools should be reserved for non-Google sites or very specific, non-login-dependent interactions.
- **Browser tool** → times out on Google/YouTube; curl/oEmbed work fine

---

## Reddit Auto Promoter Quick Config

Before first run, edit `/root/reddit-auto-promoter/.env`:
```env
PROMO_PRODUCT_NAME="K-Store Premium Products"
PROMO_PRODUCT_URL="https://kstore.privseai.com"
PROMO_PRODUCT_DESCRIPTION="Premium Korean products - skincare, food, and more"
OLLAMA_MODEL=llama3
COMMENTS_PER_HOUR=3
POSTS_PER_HOUR=1
TIMING_PROFILE=normal
```
First run requires manual Reddit login in Chrome windows (session saved to `chrome_profiles/`).

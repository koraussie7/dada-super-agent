# ktownstory.com Video Source Investigation

Investigation date: 2026-05-24
Site: https://ktownstory.com (Cloudways/Cloudflare hosted WordPress)
Sister site: https://ecouponville.com (이쿠폰빌)

## Site Architecture

- **Platform**: WordPress + Astra theme + Elementor + KBoard (Korean board plugin) + Cosmosfarm Members
- **Menu categories**: 핫이슈, 핫딜, 건강/다이어트, 영어공부, 생활/정보, 드라마, 예능/시사, 유머/트랜드
- **Content model**: Text articles + Amazon affiliate links + "k-vid 링크" buttons linking to third-party video sites
- **Consent popup**: GDPR-style privacy consent dialog that blocks page interaction until dismissed

## Menu URL Discovery

Menu items use obfuscated slugs (not Korean category names):
- `https://ktownstory.com/uwengnwo` → 예능/시사 (Entertainment/Current Affairs)
- `https://ktownstory.com/fqenqpeqnepq` → 드라마 (Drama)
- `https://ktownstory.com/hotdeal` → 핫딜 (Hot Deals)
- `https://ktownstory.com/hotissue` → 핫이슈 (Hot Issues)

Both "드라마" and "예능/시사" menu items in the nav pointed to `/uwengnwo` initially, but clicking the 드라마 link actually navigated to `/fqenqpeqnepq` (different page). The actual link was extracted from the HTML source:
```bash
curl -s "https://ktownstory.com/" | grep -i '드라마' | grep 'href='
```

## Video Source Chain (Drama Article Example)

Article: "로맨스의 절댓값 13회, 14회 5/22" (drama board, uid=112666)

### Layer 1: Article page
URL: `https://ktownstory.com/fqenqpeqnepq?mod=document&uid=112666`
Content structure: Text description + "k-vid 링크" buttons (episode 13 has 3 links, episode 14 has 3 links)

### Layer 2: Embed pages
Extracted via curl:
```bash
curl -s "https://ktownstory.com/fqenqpeqnepq?mod=document&uid=112666" | grep -oP 'href="https://[^"]*"'
```

Episode 13 links:
- `https://vidmoly.biz/embed-si8hivl57qyr.html`
- `https://kisskh.space/absolute-value-of-romance-2026-ep-13/`
- `https://www.vidspace3.xyz/share/HaX6hwEOtweiUFG4`

Episode 14 links:
- `https://vidmoly.biz/embed-12t89d574bef.html`
- `https://kisskh.space/absolute-value-of-romance-2026-ep-14/`
- `https://www.vidspace3.xyz/share/KRiQitTBEtsyT6Qz`

Other drama article (uid=112623) also used Dailymotion:
- `https://geo.dailymotion.com/player.html?video=xaao4by`

### Layer 3: vidmoly.biz internal chain
vidmoly.biz page loads:
1. Google AdSense ads
2. An iframe to `sunday960.videocdnmetrika29.com/f.php?sid=212021` (tracking/CDN metadata)
3. JW Player-like video player with HLS source

### Layer 4: HLS manifest
Extracted from vidmoly page JavaScript:
```
sources: [{ file: 'https://prx-...vmwesa.online/hls2/01/02412/qqqls5j9xh3h_,n,l,.urlset/master.m3u8?t=...' }]
```

### Layer 5: HLS segments
Master playlist had two qualities:
- 720p (1280×720, 1057kbps) — index at `.../qqqls5j9xh3h_n/index-v1-a1.m3u8`
- 360p (640×360, 385kbps) — index at `.../qqqls5j9xh3h_l/index-v1-a1.m3u8`

Segments are 10-second `.ts` files: `seg-1-v1-a1.ts` through seg-N, served from the same CDN.

## vmwesa.online CDN Analysis

### DNS
- `vmwesa.online`: **No A record** (intentionally hidden). Returns HINFO "RFC8482" for ANY queries.
- `prx-1317-ant.vmwesa.online`: Resolves to **185.235.184.235** (subdomain works!)
- Registered via NameCheap, created 2024-11-28, expires 2026-11-28

### IP
- **185.235.184.235** (185.235.184.0/23 network)
- Location: Dagenham, England, UK (but reverse DNS shows `.fra.d2cloud.net` = Frankfurt)
- Reverse DNS: `ip-185-235-184-235.fra.d2cloud.net`
- Host: **d2cloud** (data center in Frankfurt)
- Server: nginx, with cache system (X-Cache-Status: HIT)

### Stream authentication
URL has auth parameters: `t=...&s=...&e=43200&v=&srv=bck-1331-ant&i=0.4&sp=0&asn=35042`
- `t`: Auth token (time-based, HMAC)
- `e=43200`: Expiry in seconds (12 hours)
- `srv=bck-1331-ant`: Backend server identifier
- `asn=35042`: ASN identifier

### Video watermark
Video content had "kisskhweb.com" watermark overlay — original source appears to be from KissKH.

## Dailymotion Alternative

The simplest alternative to this complex chain is to use Dailymotion directly:
- Upload video to Dailymotion
- Embed via iframe or share link
- Dailymotion handles all HLS transcoding, CDN, and bandwidth

This was already seen in one drama article (uid=112623) which linked directly to `geo.dailymotion.com/player.html?video=xaao4by`.

# Drama Torrent Pipeline — EZTV API + aria2c

Alternative K-drama content source when USADISK pipeline can't find specific shows.
Drama downloaded via torrent → processed into 9:16 shorts → linked to kstore products.

## Tools

| Tool | Path / URL | Purpose |
|------|-----------|---------|
| Pipeline script | `/root/scripts/drama_torrent_pipeline.py` | Search + download + process |
| aria2c | `/usr/bin/aria2c 1.37.0` | BitTorrent download (supports magnet links natively) |
| EZTV API | `https://eztvx.to/api/get-torrents?search=QUERY&limit=N` | Public torrent search |
| Download dir | `/data/drama_torrent_downloads/` | Raw torrent files |
| Shorts output | `/var/www/shorts/drama_torrent/` | Processed shorts |
| State file | `/root/.drama_torrent_state.json` | Tracks downloaded + processed |

## Usage

```bash
# Show popular K-drama list
python3 /root/scripts/drama_torrent_pipeline.py --popular

# Search EZTV for a drama (uses Korean name or English name)
python3 /root/scripts/drama_torrent_pipeline.py --search "the glory"

# Auto search + download (picks highest-seed result)
python3 /root/scripts/drama_torrent_pipeline.py --download "queen of tears"

# Direct magnet download (from any source — web search, paste, etc.)
python3 /root/scripts/drama_torrent_pipeline.py --magnet "magnet:?xt=urn:btih:..."

# Re-process all downloaded but unprocessed files
python3 /root/scripts/drama_torrent_pipeline.py --process-all
```

## Nyaa.si Search (Preferred for Korean Drama)

[Nyaa.si](https://nyaa.si/) is a BitTorrent community for Eastern Asian media. Unlike EZTV (which focuses on Western TV), Nyaa has **substantially more Korean drama content** and is reachable from this server via curl.

**Why prefer Nyaa over EZTV for K-drama:**
- EZTV primarily hosts Western TV shows → K-drama search is very sparse
- Nyaa.si is the primary source for Asian content (K-drama, anime, J-drama, C-drama)
- Battle-tested on this server: curl + Python HTML parsing works reliably

**Search via curl + Python parsing:**

```bash
# Step 1: Fetch search results as HTML
curl -sL "https://nyaa.si/?f=0&c=0_0&q=Korean+2026" -o /tmp/nyaa_search.html

# Step 2: Extract torrent names, sizes, and seed/leech counts
python3 -c "
import re
with open('/tmp/nyaa_search.html') as f:
    html = f.read()
# Extract title attributes from torrent links (skipping menu items, comments, etc.)
titles = re.findall(r'<a[^>]*title=\"([^\"]+)\"[^>]*>', html)
sizes = re.findall(r'<td class=\"text-center\">([\d.]+ [KMGT]iB)</td>', html)
# Display clean results
for i, t in enumerate(titles):
    if t in ('Comments', 'Download', '0','1','2','3','4','5'): continue
    if len(t) < 10: continue
    if 'Live Action' in t or 'comment' in t: continue
    sz = sizes[i] if i < len(sizes) else '?'
    print(f'{t[:70]}')
    print(f'  {sz}')
"

# Step 3: Get magnet link from a specific torrent page
curl -sL "https://nyaa.si/?f=0&c=0_0&q=Drama+Name+2026" -o /tmp/nyaa.html
python3 -c "
import re
with open('/tmp/nyaa.html') as f: h = f.read()
magnets = re.findall(r'href=\"(magnet:[^\"]+)\"', h)
for m in magnets[:3]: print(m)
"
```

**Search URL patterns (all work from this server):**

| Query | URL | Best For |
|-------|-----|----------|
| `c=0_0&q=Korean+Drama` | `https://nyaa.si/?f=0&c=0_0&q=Korean+Drama` | General K-drama |
| `c=0_0&q=Korean+2026` | `https://nyaa.si/?f=0&c=0_0&q=Korean+2026` | Recent releases by year |
| `c=0_0&q=Pavane+2026+Korean` | `https://nyaa.si/?f=0&c=0_0&q=Pavane+2026+Korean` | Specific drama |
| sort by leechers | `https://nyaa.si/?s=leechers&o=desc&f=0&c=0_0&q=Korean` | Most active |

**Magnet → aria2c:**

```bash
aria2c --dir=/data/drama_torrent_downloads/DRAMA_NAME \
  --seed-time=0 --max-connection-per-server=16 --split=16 \
  "magnet:?xt=urn:btih:..."
```

## EZTV API (Legacy — use Nyaa first for K-drama)

Working endpoint (verified on this server):

```
https://eztvx.to/api/get-torrents?search=the+glory&limit=5
```

Returns JSON: `{"torrents_count": N, "limit": N, "page": 1, "torrents": [{...}]}`

Each torrent object:
- `title` / `filename` — display name
- `magnet_url` — full magnet:?xt=urn:btih:... link (ready for aria2c)
- `seeds` — seed count (sort results by this, highest first)
- `size_bytes` — file size
- `season` / `episode` — for TV series

**Key flags for aria2c (inside script):**
```bash
aria2c --dir=/data/drama_torrent_downloads/XXX --seed-time=0 \
  --max-connection-per-server=16 --split=16 --continue=true \
  "magnet:?xt=urn:btih:..."
```

`--seed-time=0`: Do NOT seed after download completes.
`--continue=true`: Resume partial downloads.

## Torrent Site Availability

| Site | DNS | HTTP | Notes |
|------|-----|------|-------|
| `eztvx.to` | ✅ | ✅ 200 | EZTV API works — primary source |
| `torrentz2.nz` | ❌ | — | DNS blocked from this server |
| `torrenthaja.com` | ❌ | — | DNS blocked (Korean govt filtering) |
| `torrentqq.com` | ❌ | 403 | IP blocked |
| KickassTorrents | ✅ | 403 | IP blocked |
| 1337x.to | ✅ | 403 | IP blocked |
| Pirate Bay | ✅ | 403 | IP blocked |

**Solution when EZTV doesn't have a drama:** Use web_search to find the magnet link, then:
```bash
python3 /root/scripts/drama_torrent_pipeline.py --magnet "magnet:?..."
```

## Pitfalls

- **EZTV API search is fuzzy** — "queen of tears" may return unrelated results (Love Island, etc.). Try English names + Korean names. EZTV primarily hosts Western TV shows, not Asian drama.
- **aria2c download time** — large episodes (1-2GB) take 30min-2h. Use `--continue=true` for resumability.
- **Disk space** — `/data/` is the big partition on this server. Monitor with `df -h /data`.
- **Seeding** — `--seed-time=0` is essential. Without it, aria2c will seed indefinitely.
- **No VPN** — This server downloads torrents without a VPN. The user is aware and accepts the risk.

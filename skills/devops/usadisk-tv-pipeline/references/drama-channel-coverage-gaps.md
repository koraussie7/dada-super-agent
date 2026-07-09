# Drama Pipeline — Channel Coverage Gaps

Discovered 2026-06-12 during a diagnostic run. The `usadisk_drama_download.py` script has channel-mapping gaps that cause it to silently miss some drama content.

## The Mapping

```python
CHANNEL_NAMES = {
    "1": "SBS", "2": "KBS1", "3": "KBS2", "4": "MBC", "5": "EBS",
    "7": "JTBC", "8": "MBN", "10": "TV CHOSUN", "11": "채널A",
    "14": "tvN", "16": "KBS Joy", "17": "XtvN", "18": "웹드라마",
}

DRAMA_CHANNELS = {"14": "tvN", "16": "KBS Joy", "17": "XtvN", "18": "웹드라마"}
```

## Gap 1: Web drama content on undocumented channels (45, 89, others)

The API returns episodes from channels whose IDs are **not** in `CHANNEL_NAMES`. For example:
- Channel **89** → `거짓말이 사는 집` (labeled `웹드라마 - 거짓말이 사는 집`)
- Channel **45** → `수업중입니다 3` (labeled `웹드라마 - 수업중입니다 시즌3`)

These have `웹드라마` in the episode title (the `tvContent.title` or `episode.title` field), but the script's **Method 2** (channel-based filter) only checks `ch in DRAMA_CHANNELS` — channels 89 and 45 are not in the dict, so these episodes are silently skipped.

**Impact:** Any web drama uploaded to channel IDs other than 18 is missed.

**Fix ideas:**
1. Expand `DRAMA_CHANNELS` with the actual channel IDs discovered via API introspection (query channel list endpoint if available).
2. Add a content-based fallback in Method 2: after filtering by channel ID, also check if `tvContent.title` or `episode.title` contains "웹드라마" and include those episodes regardless of channel.
3. Add "웹드라마" to Method 1's keyword list so the keyword search catches web dramas from any channel.

## Gap 2: Method 1 keyword search only uses "드라마"

The script's first search pass uses `keyword="드라마"`:

```python
eps = search_episodes(session, keyword="드라마", ...)
```

This finds content with "드라마" in the title (e.g. EBS's "AI 드라마 - 부활수업" series) but does **not** find content with "웹드라마" in the title. Since "웹드라마" content may live on channels outside the hardcoded `DRAMA_CHANNELS` set, adding it as a separate keyword search would broaden coverage.

## Gap 3: Single-page pagination limit

Both search methods only fetch **page 1** (offset=0, limit=30-50):

```python
search_episodes(session, keyword="드라마", ..., limit=30)  # Page 1
search_episodes(session, ..., limit=50)                     # Page 1
```

The API returns up to `limit` items per call. The 48-hour window can return 50+ items (especially weekends/prime time). If drama channel content is pushed to pages 2+, it's missed. A pagination loop (retry with offset += limit while results = limit) would eliminate this risk.

## Gap 4: Channel ID drift tracking

The `CHANNEL_NAMES` mapping was reverse-engineered from the USADISK desktop app (jar). New channels or channel re-mappings on the server side would silently break detection. Run a periodic diagnostic that lists all unique channel IDs from the last 7 days of API results and cross-references against `CHANNEL_NAMES`.

## Summary of Recommendations

| Priority | Fix | Effort |
|----------|-----|--------|
| P0 | Add content-based "웹드라마" detection in Method 2 fallback | ~5 min |
| P1 | Add "웹드라마" keyword to Method 1 search | ~2 min |
| P2 | Pagination loop in both search methods | ~15 min |
| P3 | Periodic channel ID drift detection | ~30 min |

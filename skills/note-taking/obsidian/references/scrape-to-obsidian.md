# Scrape website → Categorized Obsidian Notes

Pattern for scraping a structured listing page and saving as a set of categorized Obsidian notes with wikilinks.

## Workflow

1. **Fetch the page** — use `curl` with browser-like User-Agent for plain HTML endpoints (faster than browser tool)
2. **Parse the HTML** — extract items via regex or Python HTML parser
3. **Create an index note** — the master table of all items with wikilinks
4. **Create category notes** — group items by type/tag (e.g. Censored/Uncensored)
5. **Create per-item notes** — one `.md` per item with metadata + backlinks

## Notes structure

```
VAULT/
├── Project-Index.md          ← main table with wikilinks
├── 카테고리/                   ← category folder
│   ├── Category-A.md         ← filtered view + wikilinks
│   └── Category-B.md
└── 아이템/                     ← individual items
    ├── item-code-001.md
    ├── item-code-002.md
    └── ...
```

All notes use `[[Wikilink]]` syntax so Obsidian renders the graph.

## Batch file creation

For 10+ items, **do not use `write_file` inside `execute_code`** — it times out (~23 files = 300s+). Instead:

- Write a shell script to `/tmp/` via `write_file`, then run it with `terminal('bash /tmp/script.sh')`
- Or use a Python script that calls `open().write()` directly (the `execute_code` sandbox has filesystem access)

## Pitfalls

- **Quoting in heredocs**: use `<< 'EOF'` (quoted delimiter) to prevent shell variable expansion inside note bodies
- **HTML entities**: `&amp;` `&#039;` etc. need decoding before writing clean markdown
- **Wikilink filenames**: keep filenames simple (e.g. just the item code, not the full title) to avoid broken links
- **Category names**: use a short stable slug so category-note filenames don't break when labels change

## Example: JAV Vault from javtiful.com

Scraped `javtiful.com/videos?sort=most_viewed` → Obsidian vault with categorization.

### Categorization logic

The site uses labels (images/badges) on each video card to determine the category:

- **Censored (🔞 모자이크)** — Videos with a red "CENSORED" badge → `JAV-Censored.md`
- **Uncensored (🔓 무수정)** — Videos with a green "UNCENSORED" badge → `JAV-Uncensored.md`
- **Reducing Mosaic** — Videos with a blue "REDUCING MOSAIC" badge → `JAV-Reducing-Mosaic.md`

### Vault structure

```
JAV/
├── JAV-최다시청-인기순위.md    ← Index (all items ranked, with category badges)
├── 카테고리/
│   ├── JAV-Censored.md          ← 16 items
│   ├── JAV-Uncensored.md        ← 5 items
│   └── JAV-Reducing-Mosaic.md   ← 2 items
└── 비디오/
    ├── fc2ppv-3175924.md        ← per-video note
    ├── mdsr-0006-2.md
    └── ... (23 notes total)
```

### Per-video note format

Each video note contains:
```markdown
# fc2ppv-3175924

| 항목 | 내용 |
|------|------|
| 🔗 링크 | `https://javtiful.com/videos/fc2ppv-3175924` |
| 👁 조회수 | 22.9M |
| 🎬 화질 | 1080p |
| ⏱ 길이 | 60:14 |
| 🏷 유형 | Uncensored |
```

All notes use `[[Wikilink]]` to the index and their category, creating a fully connected Obsidian graph.

### Scraping approach for javtiful.com

javtiful.com is a **static HTML site** rendered server-side. Used `curl` with browser User-Agent + Python regex extraction (`re.findall` with `<div class="item">` patterns). No headless browser needed.

**Key extraction fields per card**: video code (from URL slug), title, view count, quality, duration, category badge (CSS class on the badge label).

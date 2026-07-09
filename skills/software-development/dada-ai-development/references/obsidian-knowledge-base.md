# Obsidian Knowledge Base → Project Dataset

When user says "옵시디언 내용 정리/데이타화" (organize Obsidian notes into project data):

## Workflow

### 1. Scan & Categorize
Use keyword-based categorization (not NLP) since filenames and first-lines are descriptive. Priority-ordered keyword matching works well.

### 2. Build Three Outputs
- `dada-knowledge-base.json` — Machine-readable JSON (categories + notes with metadata)
- `dada-knowledge-index.md` — Human-readable markdown index
- `dada-knowledge-map.html` — One-page visual diagram (dark theme, 4-layer architecture)

### 3. Create Search System
- **CLI**: `search-kb.py` — scores results by keyword match in title (10pts) + preview (5pts)
- **Web UI**: `search.html` — deploy alongside Flutter app, tag-based + free-text search

### 4. Deployment
```bash
cp /root/project-knowledge/search-index.json /var/www/privseai/build/web/
chown -R www-data:www-data /var/www/privseai/build/web/
# Purge Cloudflare cache for both files
```

## Pitfalls
- **Category overlap**: Use priority-ordered if/elif chain, not flat keyword detection
- **Large JSON transfer**: ~280KB for 570 notes — ok for web, paginate for 2000+
- **Cloudflare cache**: `search-index.json` needs explicit cache purge
- **Service Worker cache**: Flutter's SW caches old `search.html` — user must hard-refresh

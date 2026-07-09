# AI Links Project — IPFS Snapshot Workflow

Project at `/var/www/ai-links` — a FastAPI + SQLite web directory of 54 AI tools
with IPFS page archival for privacy-safe, untrackable links.

## Architecture

| Component | Detail |
|-----------|--------|
| **App** | FastAPI on port **8766** (`main.py`) |
| **DB** | SQLite at `data/ai_links.db` |
| **DB module** | `database.py` — `links` and `ipfs_snapshots` tables |
| **Seed data** | `seed_data.py` — 54 initial AI tool links |
| **IPFS API** | `http://127.0.0.1:5001` (kubo v0.32.0) |
| **IPFS gateway** | `http://127.0.0.1:8082` |
| **IPFS tool page** | `http://127.0.0.1:8766/ipfs/tool` |

## The `auto_snapshot_links()` limitation

The built-in function in `main.py:149` uses `wget --quiet --mirror` which performs
recursive crawling. On modern SPAs (ChatGPT, Claude, Figma, etc.) this **always
times out** because wget tries to crawl every linked CDN resource.

**Even without `--mirror`**, these sites fail because they serve only a JavaScript
bootstrap shell — there is no meaningful HTML to capture. A headless browser
(Playwright Chromium) with full JS execution is the only viable path.

## Working alternative: `simple_snapshot()`

```python
def simple_snapshot(url):
    tmpdir = tempfile.mkdtemp(dir="/tmp/ailink-snapshots")
    try:
        # Step 1: Main HTML only (no --mirror!)
        subprocess.run(["wget", "--quiet", "--timeout=20", "--tries=2",
            "-O", os.path.join(tmpdir, "index.html"), url], timeout=30)

        # Step 2: Page requisite assets
        subprocess.run(["wget", "--quiet", "--timeout=10", "--page-requisites",
            "--no-parent", "--directory-prefix", tmpdir, "--no-host-directories",
            url], timeout=30)

        # Step 3: Add to IPFS + pin
        cid = subprocess.run(["ipfs", "add", "-r", "-Q", "--cid-version=1", tmpdir],
            capture_output=True, text=True, timeout=120).stdout.strip()
        subprocess.run(["ipfs", "pin", "add", cid], timeout=30)
        return {"status": "completed", "cid": cid, ...}
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)
```

**Caveat:** Even this no-mirror approach still fails on genuine SPAs (ChatGPT,
Claude, Figma, etc.) — those sites send only a `<div id="root">` shell and load
all content via JS. The approach works for **simple static sites** (GitHub pages,
landing pages without JS rendering, docs sites).

## Links that snapshot successfully (tested)

- GitHub repos (AUTOMATIC1111, AutoGPT, GitHub Copilot page) — ✅
- Simple landing pages (suno.com, elevenlabs.io) — ✅
- Static doc sites — ✅

## Links that fail consistently (SPAs)

ALL 22 remaining unsnapshotted links are SPAs. No wget variant can help.

- chat.openai.com, claude.ai, perplexity.ai — dynamic web apps
- figma.com, n8n.io — require JS runtime
- suno.com CI/CD? — actually ✅, simpler landing page

## Stats (as of last run — 2026-07-07)

- 54 AI tools registered
- 159 total snapshots attempted
- 38 pinned (successful) — all static sites
- 121 failed — all JS-rendered SPAs or dynamic apps
- 22 links still unsnapshotted

## Run log — auto_snapshot_links() cron (2026-07-07)

All 10 new attempts failed in this run. The function creates a fresh DB record for
each attempt; it does NOT distinguish "ran before and failed" from "never tried."

| Link | Failure |
|------|---------|
| figma.com | ⏱ Download timeout (wget, 60s) |
| n8n.io | ⏱ Download timeout |
| hermes-agent.nousresearch.com | ⏱ Download timeout |
| openai.com/sora | No HTML content (JS shell only) |
| openai.com/dall-e-3 | No HTML content |
| midjourney.com | No HTML content |
| x.ai (Grok) | ⏱ Download timeout |
| perplexity.ai | No HTML content |
| claude.ai | No HTML content |
| chat.openai.com | No HTML content |

### Failure taxonomy

| Pattern | Count | Root cause |
|---------|-------|------------|
| No HTML content (JS shell) | ~60% | Server sends a `<div id="root">` skeleton; wget doesn't execute JS |
| Download timeout | ~35% | `wget --mirror` recursively follows CDN scripts/analytics — exponential crawl |
| Other (blocked, login wall, 403) | ~5% | Bot detection, auth-required, or explicit block |

The core problem: **all 22 remaining unsnapshotted links are SPAs.** No wget variant can
help. A headless browser (Playwright Chromium) with full JS execution is the only path
forward.

## Pre-flight checklist

Before running `auto_snapshot_links()` or any IPFS snapshot:

```bash
# 1. Verify IPFS daemon is running
ipfs id 2>/dev/null || {
    ipfs daemon --enable-gc &
    sleep 3
}

# 2. Check the web app is accessible (needed for /ipfs/tool verification)
curl -s http://127.0.0.1:8766/ 2>/dev/null || {
    cd /var/www/ai-links && python3 -m uvicorn main:app --host 127.0.0.1 --port 8766 &
}

# 3. Quick connectivity test
wget --quiet --timeout=10 -O /dev/null "https://github.com" 2>/dev/null && echo "wget OK"
```

## DB query for snapshot status

```sql
-- Links without a completed snapshot
SELECT l.id, l.name, l.url
FROM links l
WHERE NOT EXISTS (
  SELECT 1 FROM ipfs_snapshots s
  WHERE s.original_url = l.url AND s.status = 'completed'
)
ORDER BY l.is_featured DESC, l.click_count DESC;

-- Recent snapshot activity
SELECT s.id, l.name, s.status, s.message, s.created_at
FROM ipfs_snapshots s
JOIN links l ON l.url = s.original_url
WHERE s.id >= <last_known_id>
ORDER BY s.id DESC LIMIT 20;
```

## IPFS CLI quick reference for this project

```bash
# Add a directory to IPFS
ipfs add -r -Q --cid-version=1 /tmp/ailink-snapshots/xxx

# Pin a CID so garbage collection doesn't reclaim it
ipfs pin add bafybei...

# Verify CID is available locally
ipfs resolve /ipfs/<cid>

# List pinned content (recursive pins = snapshots)
ipfs pin ls --type=recursive | wc -l

# Check daemon health
ipfs swarm peers | wc -l
```

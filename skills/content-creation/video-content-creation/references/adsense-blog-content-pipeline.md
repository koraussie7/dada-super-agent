# AdSense/AdPost Blog Content Pipeline

Korean-language blog content monetization via Google AdSense + Naver AdPost.

## When to Use
- User asks to create blog content for ad revenue
- User watched a YouTube video about AdSense / online income and wants to execute the plan
- User says "돈 벌자" / "플랜생성" / "실전" after watching business content

## Core Concept (from alpha male Kim Ji-soo's method)
```
Blog → Ad approval → SEO keywords → AI writing → Cross-post (Blogger + Naver) → Ad revenue
```

## Pipeline Steps

### 1. Keyword Research (Korean Market)
Focus on **40+ demographic** keywords with high AdSense CPC:

| Category | Example Keywords | Search Intent |
|----------|-----------------|---------------|
| 🎬 드라마 | 드라마 시청률, OOO 몇부작, 출연진 | 정보 검색 |
| 🎵 트로트 | 미스트롯 투표하기, 문자투표 번호 | 투표 참여 |
| 📋 생활정보 | 기초연금 신청방법, 국민연금 조기수령 | 실용 정보 |
| 🏥 건강 | 대상포진 증상, 건강보험료 계산 | 건강 문의 |
| 💰 경제 | 소상공인 대출, 전세보증금 반환 | 금전 관련 |

### 2. SEO Article Generation
Use templates with these SEO hooks:
- **H2/H3 structure** with keyword-rich subheadings
- **FAQ section** (Google Featured Snippet target)
- **Comparison tables** (text-based, not actual <table> for Telegram)
- **Title formula**: `"[keyword] 완벽 정리 / 방법 / 총정리"`

Python pipeline at `~/blog-content/pipeline.py`:
- Reads `KEYWORDS` dict → selects template → generates article → saves to `~/blog-content/articles/`
- Templates: 드라마_정보, 드라마_시청률, 트로트_투표, 생활정보

### 3. Blog Creation & Publishing

**Google Blogger** (requires user OAuth once):
- Script: `~/blog-content/blogger_v4.py` (Playwright headless)
- Cookie persistence: `~/.blogger_cookies.pkl`
- First run: prompts user to open Google login URL + enter code
- After login: auto-creates 3 blogs (드라마 소식, 생활정보 꿀팁, 트로트 투표하기), posts all articles

**Limitation**: Google OAuth **requires user interaction** for first auth (device code flow). Cannot be fully automated.
- Workaround: Save cookies with `pickle` after first auth → subsequent runs are fully automated
- Approach: Use Playwright headless (`playwright install chromium`), save `context.cookies()` to `~/.blogger_cookies.pkl`, reload on next run
- Fallback if Playwright/headless fails: Generate a static HTML helper page with all articles formatted for copy-paste, serve via Caddy. File at `privseai.com/menu1/blog-helper.html`.

## Caddy Serving Pitfall
- **File permissions**: Caddy runs as a non-root user. Files at `644` (world-readable) work; `600` (root-only) gives 403.
- Always `chmod 644 /path/to/static/file` after writing templated HTML files to served directories.

### 4. Monetization Approval
- **Google AdSense**: Apply via `adsense.google.com` with the Blogger blog URL
- **Naver AdPost**: Apply via `adpost.naver.com`
- **Approval trick (from video)**: Write 10-15 "approval quality" posts first that look professional, then apply

### 5. Scaling Strategy
- Start with 3 blogs, post 2-3 articles/day each
- Target: 20 blogs → 400+ articles/month
- Cross-post each article to multiple platforms (Blogger + Naver + Daum + Threads)
- Use AI pipeline to generate articles in batches (pipeline.py generates 6 per run)

## Pitfalls
- **Naver caps revenue**: Unlike Google's unlimited ceiling, Naver caps AdPost revenue at ~30M won/month
- **Google OAuth device flow**: Must use Playwright headless. The `google_auth_oauthlib` flow with `run_console()` is deprecated in newer versions — use direct HTTP POST to `https://oauth2.googleapis.com/device/code` + polling instead
- **Playwright browser install**: Must run `playwright install chromium` after `pip install playwright` — two separate steps
- **Blogger editor**: Uses `[contenteditable="true"]` divs, not textarea/input — must locate by `page.locator('[contenteditable="true"]')` and use `keyboard.type()` not `fill()`
- **AdSense approval**: May take 1-2 weeks. Keep posting daily during wait period
- **Content is king**: AI-generated articles work but need human-quality appearance (FAQ sections, tables, images)

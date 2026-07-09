---
name: blogger-content-pipeline
title: Blogger Content Automation
description: "Automated daily blog content pipeline: generate 5 unique SEO articles from a drama database, post via Blogger API v3 with OAuth, manage state to avoid duplicates and quota limits."
version: 1.0.0
author: Hermes Agent
tags: [blogger, blog-automation, content-generation, seo, api]
---

# Blogger Content Automation Pipeline

## When to use

The user wants a daily automated blog that:
- Generates 5+ unique SEO-optimized articles per day
- Posts them automatically to Blogger
- Tracks which topics have been covered
- Avoids running out of API quota

## Architecture

```
daily_generator.py  →  5 article files (with date prefix)
        ↓
oauth_poster.py     →  Blogger API v3 (only today's files)
        ↓
       Blog posted!
```

## Content Generator Design

### Database
Maintain 30+ topics with structured fields:
- `id` (slug), `title`, `platform`, `genre`, `cast`, `episodes`, `release`, `rating`, `desc`

### Templates (5 minimum for variety)
1. **Review** — Basic info + synopsis + analysis
2. **Analysis** — Deep dive into ratings and success factors
3. **Cast Focus** — Actor profiles and chemistry
4. **News** — Latest updates and social media reactions
5. **Comparison** — Compare two dramas

### State Management
- `state.json` tracks: `generated_ids[]` (which dramas used), `last_date`, `daily_count`
- When all dramas exhausted, reset the list (start over)
- Files named with `YYYYMMDD_` prefix for daily filtering
- **Never delete existing files** — only append

## Blogger API v3 Posting

### Authentication\nOAuth 2.0 with refresh token (see `google-api-oauth` skill) for full access (posts + pages).\n**Service accounts** can also write posts if added as Author to the blog — use `blogger_service_key.json` for post-only automation without OAuth refresh. Service accounts CANNOT create pages (need Admin).

### Quota Management
- Safe limit: **5 posts/day** with 10-15s spacing
- Use today's date prefix filter to only post newly generated files

### Poster Script Pattern
```python
today_prefix = datetime.now().strftime("%Y%m%d")
articles = [f for f in os.listdir(ARTICLES_DIR)
            if f.endswith(".txt") and f.startswith(today_prefix)]
```

## Cron Job Setup

Use `no_agent=True` mode with a shell script wrapper:

```bash
#!/bin/bash
cd /root/blog-content
python3 daily_generator.py
python3 oauth_poster.py
```

Schedule daily (e.g. `0 8 * * *` for 8AM UTC = 5PM KST).

## SEO Optimization Patterns

### Title Structure
`"{Drama Title} 줄거리, 출연진, 시청률, 몇부작? 총정리 (방영일)"`

### Article Structure
1. **H2**: Basic Info (platform, genre, cast, episodes, dates, rating)
2. **H3**: Synopsis / Plot
3. **H3**: Cast Introduction
4. **H3**: Rating Analysis
5. **H3**: Where to Watch
6. **H3**: Final Verdict

### Required Pages (for AdSense)
- About / Privacy Policy / Contact pages

## Blogger API Limitations

### Blog Settings Are READ-ONLY via API

The Blogger API v3 exposes blog info (including locale) via `GET /blogs/{blogId}` but provides **no endpoint to modify** blog settings. The following can only be changed through the Blogger web UI:
- Blog language/locale
- Adult content flag
- Blog description / metadata
- Comment settings
- Post/page formatting options

### Checking Blog Locale (API-only)

```python
# GET /blogs/{blogId} returns locale info
{
  "locale": {"language": "kn", "country": "", "variant": ""}
}
# 'kn' = Kannada (India), 'ko' = Korean
```

If the blog language is wrong (e.g. `kn` instead of `ko`), the Blogger API cannot fix it — see workaround below.

### Workaround: Web UI Changes

Google consistently **blocks all headless browser automation** (Selenium, undetected-chromedriver, Playwright, browser tool) for login and settings changes. Confirmed across multiple methods — do not attempt automated Google login.

**Workflow for settings changes:**
1. Note down what needs to change (check via API first)
2. Provide the user with exact step-by-step instructions for their real browser (MacBook)
3. URL format: `https://www.blogger.com/blog/settings/basic/{BLOG_ID}`

### Confirmed Failures (do not attempt)

| Method | Result |
|--------|--------|
| Browser tool (headless Chrome) | ❌ Times out for all Google domains |
| Selenium headless | ❌ Google bot detection blocks |
| undetected-chromedriver v3.5.5 | ❌ Times out |
| Playwright Chromium | ❌ TImes out |
| OAuth Bearer token → web UI | ❌ 401 Unauthorized |
| curl with browser headers | ✅ Works for HTTP but can't navigate authenticated UI |

## AdSense Preparation Checklist

Before applying for AdSense, verify these blog settings (all require web UI, not API):

1. **Blog language** → `ko` (한국어). Check via `GET /blogs/{blogId}` → `locale.language`.
2. **Adult content** → `아니요` (No). NOT accessible via API.
3. **Required pages** → About, Privacy Policy, Contact (created via API `pages.insert()` with OAuth Admin token).
4. **Minimum posts** → 20+ posts recommended (26+ confirmed working).
5. **AdSense URL** → `https://adsense.google.com` → sign in with owner Google account → add blog URL → personal info → phone verification → tax info.

## Pitfalls

- **Service accounts CAN write posts** (if added as Author to the blog) — use `blogger_service_key.json` + `googleapiclient.discovery.build`. They CANNOT create pages (need Admin, OAuth only).
- **Pages require OAuth Admin token** — use the user OAuth flow (`blogger_token.pickle`) and call `pages.insert()` via the Blogger API. Service Account → `pages.insert()` yields 403.
- **Headless browser login is blocked** by Google. Do not attempt Selenium/Playwright login. Use API OAuth. See "Confirmed Failures" table above for methods tested.
- **Blog settings CANNOT be changed via any Google API** — locale, adult content, and other blog settings are read-only through API. User must use real browser.
- **Date-prefix filtering** prevents the poster from trying to re-post old files and hitting quota.
- **State file** tracks usage — when pool exhausted, articles repeat. Reset counter to restart.
- **API quota resets daily** (not rolling 24h). If you hit 429, wait until the next calendar day.

## References

See `references/` for:
- `blogger-setup.md` — Google Cloud project config specifics
- `sample-drama-dataset.md` — Example 30-drama dataset structure

## Templates

See `templates/` for:
- `generator.py` — Content generator base with 5 templates
- `poster.py` — Blogger API poster

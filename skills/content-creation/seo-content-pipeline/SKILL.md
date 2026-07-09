---
name: seo-content-pipeline
description: "Google AdSense + Naver AdPost SEO content creation pipeline. AI-generated Korean blog articles targeting high-volume search keywords (drama ratings, trot voting, lifestyle info). Multi-blog scaling strategy."
metadata:
  hermes:
    tags: [seo, adsense, blogging, content-pipeline, korean-seo]
    related_skills:
      - media/youtube-content
---

# SEO Content Pipeline (AdSense/AdPost)

## When to Use

Use when the user wants to:
- Generate SEO-optimized blog content for Google AdSense or Naver AdPost monetization
- Research high-volume Korean search keywords (드라마 시청률, 트로트 투표하기, 생활정보)
- Create an AI-powered content factory (daily batch generation)
- Scale content across multiple blogs (Blogger + Naver)

## User's Core Strategy

The user prefers:
1. **High-volume Korean keywords** — especially 드라마 시청률, 트로트 투표, 생활정보 (40대+ demographic)
2. **Multi-platform posting** — same article → Blogger (Google AdSense) + Naver Blog (AdPost) + Daum
3. **AI automation** — generate 5-10+ articles daily using AI writing pipeline
4. **Drama-only content** for USADISK pipeline (separate concern — see `usadisk-tv-pipeline` skill)
5. **Zero upfront cost** — free blog platforms, no paid ads

## Keyword Research Strategy

### High-Volume Korean Keyword Categories

| Category | Keyword Examples | Traffic |
|----------|-----------------|---------|
| 📺 Drama | "참교육 몇부작", "신입사원 강회장 시청률", "멋진 신세계 줄거리" | Very High |
| 🎵 Trot Voting | "미스트롯4 투표하기", "문자투표 번호", "결승 진출자" | Very High (seasonal) |
| 📋 Life Info | "기초연금 신청방법", "국민연금 조기수령", "건강보험료 계산" | High |
| 🏥 Health | "대상포진 증상", "치매 예방", "혈압 낮추는 방법" | High |
| 💰 Finance | "소상공인 대출", "전세보증금 반환", "주식 투자 방법" | Medium-High |
| 🍳 Food | "깻잎김치 구매처", "생활의 달인 레시피" | Medium |

### Keyword Research Sources
- Naver Search Ad Keyword Tool (네이버 검색광고 키워드도구)
- Google Trends (trends.google.co.kr)
- Current drama ratings (Nielsen Korea)
- Naver real-time search trends

## AI Content Pipeline

### Pipeline Structure

```
Keyword Research → SEO Title Generation → AI Article Writing → 
Image Generation → Multi-Platform Publishing → Performance Tracking
```

### SEO Article Template

Each article should have:
1. **SEO-optimized title** — includes target keyword, 20-40 chars
2. **H2/H3 structure** — clear sections for readability
3. **1500-2000 characters** — long enough for content value
4. **Keyword density** — 2-3% target keyword in body
5. **Meta description** — under 160 chars with keyword
6. **Related keywords** — 2-3 secondary keywords naturally included
7. **FAQ section** — 2-3 Q&A pairs for rich snippet targeting

### Article Types by Keyword

| Keyword Type | Best Article Format | Example |
|-------------|-------------------|---------|
| "몇부작" | Drama info table + airing schedule | "참교육 드라마 몇부작? 출연진 정보 총정리" |
| "시청률" | Ratings trend analysis + comparison | "신입사원 강회장 시청률 분석" |
| "투표하기" | How-to guide + current status | "미스트롯4 투표하기 방법 총정리" |
| "신청방법" | Step-by-step guide + FAQ | "기초연금 신청방법, 수급자격 완벽가이드" |
| "증상/치료" | Symptom guide + treatment options | "대상포진 초기 증상, 치료 방법" |

## Drama Review Niche (2026년 6월 기준)

For the user's "한국드라마 리뷰" blog, use this specific content format targeting AdSense approval:

### Current Hot Dramas (June 2026)

| Drama | Platform | Cast | Type |
|-------|----------|------|------|
| 참교육 | Netflix | 김무열, 이정은 | 학원 액션 |
| 신입사원 강회장 | JTBC | 김범, 설인아 | 로코 리마인드 |
| 멋진 신세계 | SBS | 박보검, 전지현 | SF 드라마 |
| 취사병 전설이 되다 | MBC | 박지훈, 안보현 | 코미디 |
| 닥터 섬보이 | Disney+ | 이재욱, 김향기 | 메디컬 |
| 신이랑 법률사무소 | SBS | 유연석, 이하늬 | 법정 |
| 오십프로 | MBC | 신하균, 오정세 | 가족 |
| 김부장 | Netflix | 이성민, 이유미 | 비즈니스 |
| 맨 끝줄 소년 | 티빙 | 여진구, 조이현 | 스릴러 |
| 아주르 스프링 | 웨이브 | 로운, 노윤서 | 청춘 로맨스 |

Use `scripts/drama-pipeline.py` to auto-generate 10 drama review articles at once.

## Blogger Publishing Automation

### ⚠️ Critical: Google blocks ALL browser automation login
As of 2026, Google actively blocks automated login attempts:
- ❌ **Selenium headless** — "This browser or app may not be secure"
- ❌ **Playwright headless** — same block
- ❌ **Playwright non-headless + Xvfb** — triggers CAPTCHA, then block
- ❌ **undetected-chromedriver** — still detected
- ❌ **App passwords** — IMAP/SMTP only, not for web login

**The only reliable approach: Google Blogger API v3 with OAuth 2.0.**

### ✅ Recommended: Blogger API v3 (two approaches)

**Choose one approach:**

**Option A: OAuth 2.0** (user approves once in browser, then auto-refreshes)
```python
from google_auth_oauthlib.flow import InstalledAppFlow
# See references/blogger-publishing.md for full setup
```

**Option B: Service Account** (no browser, no OAuth consent screen — cleanest for servers)
```python
from google.oauth2 import service_account
from googleapiclient.discovery import build
creds = service_account.Credentials.from_service_account_file(
    'blogger_service_key.json',
    scopes=['https://www.googleapis.com/auth/blogger'])
service = build('blogger', 'v3', credentials=creds)
```
Service accounts can READ blogs immediately. For WRITE (posting), the service account email must be invited as an **Admin** in Blogger → Settings → Permissions → + 초대.

See `references/blogger-publishing.md` for the complete step-by-step setup guide for both approaches.
### Headless server OAuth must save PKCE code_verifier
When generating the auth URL, the PKCE `code_verifier` is stored at `flow.code_verifier` (NOT `flow.oauth2session._client.code_verifier`). Save it to a text file before printing the URL. The flow cannot be pickled (contains a lambda). See `references/blogger-publishing.md` section "PKCE Code Verifier — Critical for Headless Server OAuth".

### Daily cron posting pattern
Use `no_agent: true` script mode (shell script that runs `generator.py` then `poster.py`). The poster must filter by today's date prefix to avoid exceeding the daily API quota (~5-6 posts/day). The generator uses a state file to rotate through 30+ drama topics without repeating.

### AdSense Approval Checklist
Before applying for Google AdSense, ensure:
- [ ] **10+ articles** published (20+ recommended)
- [ ] **About page** — who you are, what the blog is about
- [ ] **Contact page** — email or contact form
- [ ] **Privacy Policy page** — cookie/AdSense disclosures
- [ ] **2-3 weeks** of daily posting history
- [ ] **1500+ characters** per article minimum
- [ ] **Real data** — dates, names, specific numbers (not generic AI text)
- [ ] **Clean spelling** (맞춤법) — run through a Korean spell checker
- [ ] **성인 콘텐츠 = '아니요'** (Blogger 설정 → 기본 → 성인 콘텐츠)
- [ ] **언어 = '한국어'** (Blogger 설정 → 언어)
- [ ] **AdSense Growth Hub** — 승인 후 수익 최적화 참고: `references/adsense-growth-hub-optimization.md`

### Naver AdPost Priority
Naver AdPost (애드포스트) approval is easier and faster than Google AdSense. Start with Naver while building toward Google approval. See `references/blogger-publishing.md` for Naver Blog posting approaches.

## Daily Workflow

1. **Morning (5 min):** Check Naver real-time trends + drama ratings for today's hot keywords
2. **Keyword selection (5 min):** Pick 5-10 keywords from researched list
3. **AI batch generation (2 min):** Run `python3 /root/blog-content/pipeline.py` (or custom script)
4. **Review + post (15 min):** Copy each article to Blogger + Naver Blog
5. **Track:** Monitor AdSense/AdPost dashboard for approval + revenue

## Scaling Strategy

- **Week 1:** 3 blogs × 15 articles = 45 total → AdSense/AdPost approval
- **Week 2-4:** 10+ blogs × 5-10 articles/day = 50-100/day
- **Month 2:** Expand to 20-50 blogs, specialize by topic cluster
- **Month 3:** Add Taboola, Coupang Partners, Kakao AdFit for multi-revenue

## Automated Pipeline Script

`scripts/seo-pipeline.py` — a self-contained Python script that generates SEO-optimized Korean articles from templates + hot keyword data.

```bash
python3 SKILL_DIR/scripts/seo-pipeline.py
```

Articles are saved to `~/blog-content/articles/` as `.txt` files, ready for copy-paste to Blogger/Naver. The script includes ~6 hot articles by default; extend `ARTICLES` list in the script directly to add more.

## Pitfalls

- **Google AdSense approval** requires original content (AI content needs human review/editing pass)
- **Naver AdPost** is easier to approve than Google AdSense — start with Naver first
- **Korean platform caps:** Naver, Coupang impose revenue caps on high earners (3M won/month for Coupang). Google has no cap.
- **AI detection risk:** Make each AI-generated article unique — vary structure, add specific data points (dates, numbers, real references)
- **Keyword freshness:** Drama/trot keywords have limited shelf life (seasonal). Balance with evergreen lifestyle content (연금, 건강보험, 전세)
- **Blogger vs Naver:** Use Blogger for Google AdSense (global), Naver Blog for AdPost (Korean traffic). Daum/Tistory as bonus.
- **OAuth "Test user" required** — Apps in Testing mode block all users except explicitly added testers. Must add the blog owner's email to OAuth consent screen > Test users, otherwise user gets "Access blocked" 403 error.
- **Service Account needs blog WRITE permission** — READ (blogs.get) works immediately via service account, but posts.insert returns 403 "caller does not have permission" until the service account email is invited as Admin in Blogger Settings → Permissions.
- **Headless server OAuth** — Use `redirect_uri='urn:ietf:wg:oauth:2.0:oob'` + manual `flow.authorization_url()` + `input()` pattern. `flow.run_local_server()` needs a local browser. `run_console()` not available in google-auth-oauthlib <1.5.

## References & Related Skills

- `media/youtube-content` — YouTube transcript extraction for repurposing as blog content
- `whisper-srt` — Korean STT for video-to-article conversion
- `usadisk-tv-pipeline` — Separate pipeline for USADISK TV content downloading (drama-only config)
- `references/adsense-growth-hub-optimization.md` — AdSense Growth Hub optimization tips (tag all pages, auto ads, avoid over-blocking, stats check)

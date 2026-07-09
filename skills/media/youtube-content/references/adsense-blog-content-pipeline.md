# AdSense Blog Content Pipeline (Korean)

End-to-end pipeline for creating Google AdSense / Naver AdPost optimized blog content from YouTube business/wealth videos.

## Trigger

YouTube video about **Korean business/side-hustle content** (부업, 돈 버는, 수익, 재테크, 경제적 자유) → After summary → Generate actionable AdSense blog execution plan.

## Pipeline Stages

### Stage 1: Keyword Research (Day 1)
- **High-traffic categories** (Korean market):
  - 드라마 시청률/줄거리 (현재 방영중인 드라마 기준)
  - 트로트 투표하기 (미스트롯, 불후의 명곡 등)
  - 생활정보 (기초연금, 국민연금, 건강보험)
  - 재테크/경제 (소상공인 대출, 전세보증금)
  - 40대+ 검색 키워드 (신청방법, 자격, 금액, 조건)
- **Tools**: 네이버 검색광고 키워드도구, 구글 트렌드, Nielsen Korea 드라마 시청률

### Stage 2: Article Generation (Daily)
- AI-generated SEO-optimized articles with template system
- Templates per category: 드라마_정보, 드라마_시청률, 트로트_투표, 생활정보
- Format: title → H2/H3 structure → related content → FAQ

### Stage 3: Multi-Platform Publishing
- **Google Blogger**: Post via Blogger API (OAuth2 required) or copy-paste HTML
- **Naver Blog**: Post manually or via Naver API
- **Cross-posting**: Same article on both platforms increases AdSense/AdPost revenue

## Key Lessons

### AdSense Approval Optimization
- Blog needs 10-15 quality posts before applying
- SEO-optimized titles with question format ("몇부작?", "신청방법", "투표하기")
- Content targeting 40+ demographic keywords
- **Naver AdPost**: Easier approval than Google AdSense (near 100% with proper setup)

### Google OAuth Challenges
- App passwords do NOT work for Google web login (only IMAP/SMTP/CalDAV)
- Blogger API requires OAuth2 with device flow or pre-authorized refresh tokens
- Device flow: `google_auth_oauthlib` → user opens URL → enters code → authorizes
- Cookie persistence via Playwright: save context cookies after manual login once
- Cannot automate Google login in headless mode (2FA/complexity checks block it)

### Content Pipeline Script
- `~/blog-content/pipeline.py` — generates articles from templates + data
- `~/blog-content/blogger_*.py` — Playwright-based auto-poster (requires manual cookie init)
- Output: `~/blog-content/articles/` — one .txt file per article with YAML frontmatter

## File Locations
- Pipeline: `~/blog-content/pipeline.py`
- Articles: `~/blog-content/articles/`
- Blogger auto-poster: `~/blog-content/blogger_v*.py`
- Web helper: `privseai.com/menu1/blog-helper.html`

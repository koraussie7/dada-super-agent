# Blogger API — Reference

## Blog ID 확인
Blogger 대시보드 URL: `https://www.blogger.com/blog/posts/{BLOG_ID}`
- 또는 API: `service.blogs().getByUrl(url="https://YOURBLOG.blogspot.com").execute()`

## API Post — 필수 권한
- Scope: `https://www.googleapis.com/auth/blogger`
- Service account (Author): blogs.get() ✅ / posts.insert() ✅ / pages.insert() ❌ (403 — Admin 필요)
- Service account (Admin): blogs.get() ✅ / posts.insert() ✅ / pages.insert() ✅
- User OAuth (Admin): blogs.get() ✅ / posts.insert() ✅ / pages.insert() ✅

## Post via API

```python
from googleapiclient.discovery import build
service = build('blogger', 'v3', credentials=creds)

body = {
    'kind': 'blogger#post',
    'title': title,
    'content': html_content,
}
result = service.posts().insert(
    blogId=BLOG_ID,
    body=body,
    isDraft=False  # True = 임시저장
).execute()
print(f"Posted: {result.get('url')}")
```

## 마크다운 → HTML 변환 (Blogger 호환)
```python
import re

def md_to_html(md_text):
    text = md_text
    text = re.sub(r'^#### (.+)$', r'<h4>\1</h4>', text, flags=re.MULTILINE)
    text = re.sub(r'^### (.+)$', r'<h3>\1</h3>', text, flags=re.MULTILINE)
    text = re.sub(r'^## (.+)$', r'<h2>\1</h2>', text, flags=re.MULTILINE)
    text = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', text)

    # Bullet lists
    lines = text.split("\n")
    in_list = False
    result = []
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("- ") or stripped.startswith("• "):
            content = re.sub(r'^[-•] ', '', stripped)
            if not in_list:
                result.append("<ul>")
                in_list = True
            result.append(f"  <li>{content}</li>")
        else:
            if in_list:
                result.append("</ul>")
                in_list = False
            result.append(line)
    if in_list:
        result.append("</ul>")
    text = "\n".join(result)

    # Wrap remaining text in paragraphs
    import html as html_mod
    paragraphs = text.split("\n\n")
    html_parts = []
    for para in paragraphs:
        para = para.strip()
        if not para:
            continue
        if para.startswith("<h") or para.startswith("<ul") or para.startswith("</") or para.startswith("<li"):
            html_parts.append(para)
        else:
            html_parts.append(f"<p>{html_mod.escape(para)}</p>")
    return "\n".join(html_parts)
```

## Rate Limits (중요)

- **posts.insert**: ~5-6회/day → HTTP 429 rateLimitExceeded
- 전체 할당량: 10,000 req/day
- 429 발생 시 최소 60분 대기 후 재시도
- **하루 5개만 발행**하는 것이 안전 → 크론잡에서 오늘 날짜 파일만 필터링

## Daily Cron Pattern

```python
# poster.py — only post today's new files
today_prefix = datetime.now().strftime("%Y%m%d")
articles = sorted([f for f in os.listdir(ARTICLES_DIR)
                  if f.endswith(".txt") and f.startswith(today_prefix)])
```

```bash
# daily-blog-poster.sh — no_agent=True 크론 스크립트
cd /root/blog-content
python3 daily_drama_generator.py   # 5 new articles
python3 blogger_oauth_poster.py    # post via API
```

## No-op Safe Poster Pattern
```python
existing = set()
res = service.posts().list(blogId=BLOG_ID, maxResults=50).execute()
for p in res.get("items", []):
    existing.add(p["title"].strip().lower())

for fname in sorted(os.listdir(ARTICLES_DIR)):
    title, _ = read_article(fpath)
    if title.strip().lower() in existing:
        continue  # skip already posted
    # ... post new article
```

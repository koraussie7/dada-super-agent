# KakaoTalk-Style UI — 다낭 업소광고판

> A completely separate design language from DADA Universe yellow/iOS style.
> Used for the Da Nang business ad board at `privseai.com/danang/`.

## Project Architecture

- **Backend**: FastAPI + SQLite at `/var/www/danang/backend/main.py` (port 8771)
- **Frontend**: Static HTML/CSS/JS at `/var/www/danang/frontend/`
- **Proxy**: Caddy reverse proxy (`privseai.com/danang/*` → `127.0.0.1:8771`)
- **Original plan**: `/root/obsidian-vault/다낭 업소광고판 플랜.md` (authoritative source)
- **Restore command**: Write files from the plan's code blocks when user asks "처음 만든 UI 복구"

## Design Specs

### Color Palette

```css
/* Primary background (chat app green) */
background: #8CBA7A;  /* KakaoTalk-style chat background */

/* Header & status bar */
background: #4A7A3E;  /* Darker green header */
color: #fff;          /* White text on header */

/* Accent (KakaoTalk yellow) */
background: #FEE500;  /* Buttons, badges, profile backgrounds */
```

### Chat-Header (메인 페이지)

```css
background: #4A7A3E; color: #fff;
padding: 12px 16px; display: flex; align-items: center; gap: 12px;
position: sticky; top: 0; z-index: 10;
```

Elements:
- `.back` — back arrow (‹), font-size: 22px
- `.title` — 방 제목, font-size: 18px, font-weight: 600
- `.member-count` — 회원 수, font-size: 12px, opacity: 0.9
- `.menu-btn` — ✏️ edit button, font-size: 20px

### Filter Bar

```css
background: #fff; padding: 10px 16px;
display: flex; gap: 8px; overflow-x: auto;
border-bottom: 1px solid #e5e5e5;
```

- `.filter-btn` — rounded pills: border-radius: 20px, padding: 6px 14px, background: #f0f0f0
- `.filter-btn.active` — background: #FEE500, color: #333, font-weight: 500
- `.filter-btn.region` — background: #e8f5e9 (light green, for region filter)

### Chat Room List Item

```css
display: flex; padding: 14px 16px;
border-bottom: 1px solid #f0f0f0;
cursor: pointer;
```

- `.profile-img` — 50×50px, border-radius: 50%, background: #FEE500
- `.chat-name` — font-size: 15px, weight: 500
- `.chat-name .tag` — category label, font-size: 11px, color: #888
- `.chat-time` — time ago, font-size: 12px, color: #999
- `.chat-preview` — one-line preview, font-size: 13px, color: #888, text-overflow: ellipsis
- `.unread` — red badge (#ff3b30), min-width: 18px, border-radius: 9px
- `.hot-badge` — color: #ff3b30, font-size: 11px, font-weight: 600
- `.chat-views` — font-size: 11px, color: #ccc

### FAB (Floating Action Button)

```css
position: fixed; bottom: 24px; right: 24px;
width: 56px; height: 56px; border-radius: 50%;
background: #FEE500; box-shadow: 0 4px 12px rgba(0,0,0,0.2);
font-size: 28px; z-index: 20;
transition: transform 0.2s;
```

- `:hover` → transform: scale(1.05)
- `:active` → transform: scale(0.95)

### Detail Page (Chat Room Entry Style)

- `.profile-area` — white background, centered, padding: 24px 16px 16px
- `.profile-pic` — 80×80px circle, background: #FEE500
- `.profile-name` — font-size: 20px, font-weight: 600
- `.profile-category` — inline badge, background: #FEE500, border-radius: 12px, padding: 4px 12px

### Chat Message Bubbles

```css
.bubble              { max-width: 85%; margin-bottom: 10px; display: flex; }
.bubble.left         { justify-content: flex-start; }
.bubble.right        { justify-content: flex-end; }
.bubble .msg         { padding: 10px 14px; border-radius: 6px; font-size: 14px; }
.bubble.left .msg    { background: #f5f5f5; border-top-left-radius: 2px; }
.bubble.right .msg   { background: #FEE500; border-top-right-radius: 2px; }
```

### Action Bar (Detail Page Bottom)

```css
position: sticky; bottom: 0;
background: #fff; border-top: 1px solid #eee;
padding: 12px 16px; display: flex; gap: 8px;
```

- `.action-btn.call` — background: #FEE500 (call button)
- `.action-btn.kakao` — background: #FEE500 (KakaoTalk button)
- `.action-btn.zalo` — background: #0068FF, color: #fff (Zalo button)
- `.action-btn.copy` — background: #f5f5f5 (copy button)

### Category Icons

| Category | Icon |
|----------|------|
| 한식당 | 🍜 |
| 이발소/네일 | 💇 |
| 마사지/스파 | 💆 |
| 한인숙소 | 🏠 |
| 골프투어 | 🏌️ |
| 비자/행정 | 📋 |
| 부동산 | 🏢 |
| 학원/교육 | 📚 |
| 병원/약국 | 🏥 |
| 세탁/생활 | 👕 |
| 여행/투어 | ✈️ |
| 운송/픽업 | 🚗 |
| 통역/번역 | 🌐 |
| 기타 | 📌 |

## REST API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/danang/api/info` | Get categories + regions |
| GET | `/danang/api/listings?category=&region=&keyword=&page=` | List approved listings |
| GET | `/danang/api/listings/{id}` | Get single listing detail |
| POST | `/danang/api/listings` | Create new listing (multipart form) |
| POST | `/danang/api/admin/login` | Admin login |
| GET | `/danang/api/admin/listings?pending=true` | Admin list all (with auth) |
| POST | `/danang/api/admin/listings/{id}/approve` | Approve listing |
| DELETE | `/danang/api/admin/listings/{id}` | Delete listing |

## File Structure

```
/var/www/danang/
├── backend/
│   └── main.py          # FastAPI app (port 8771)
├── frontend/
│   ├── index.html       # Main chat room list
│   ├── detail.html      # Detail/chat room entry
│   ├── register.html    # Registration form
│   ├── admin.html       # Admin panel
│   └── puter-apps/      # Additional app pages
└── uploads/             # Image uploads
```

## Restore Procedure

When the user says "처음에 만든 UI 복구해" or equivalent:

1. Read the plan from Obsidian: `/root/obsidian-vault/다낭 업소광고판 플랜.md`
2. Extract code blocks from Tasks 5-8 (index/detail/register/admin)
3. Write each to `/var/www/danang/frontend/<filename>.html`
4. Verify backend health: `curl -s http://127.0.0.1:8771/danang/api/info`
5. Verify frontend: `curl -sk https://privseai.com/danang/` → HTTP 200

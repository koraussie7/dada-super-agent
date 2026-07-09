# nooo9.tv Site Layout Reference

This document captures the exact layout structure of nooo9.tv (누누티비) as analyzed during the 2026-05-22 session. Use this as a specification when building sites that match this style.

## Global Layout Structure

```
┌──────────────────────────────────────────────────────────────┐
│ HEADER: Logo | "예) 영화제목, 배우명 검색" | 로그인 회원가입 │ ← Fixed, 55px
├──────────────────────────────────────────────────────────────┤
│ ANNOUNCEMENT BAR: 빨간 배경, 도메인 변경 안내                │ ← 32px
├───────┬──────────────────────────────────────────────────────┤
│       │ PAGE HEADER: "전체보기" + "필터 선택" ▾              │
│       ├──────────────────────────────────────────────────────┤
│       │ GENRE TABS: 전체 | 서사/드라마 | 액션 | 코미디 | ...│
│ SIDE  ├──────────────────────────────────────────────────────┤
│ BAR   │ CONTENT GRID (5 columns)                            │
│       │ ┌────┬────┬────┬────┬────┐                          │
│ 220px  │ │ ①  │ ②  │ ③  │ ④  │ ⑤  │ ← Poster 2:3         │
│       │ │NEW │    │    │    │    │                          │
│       │ ├────┼────┼────┼────┼────┤                          │
│       │ │ ⑥  │ ⑦  │ ⑧  │ ⑨  │ ⑩  │                          │
│       │ └────┴────┴────┴────┴────┘                          │
│       ├──────────────────────────────────────────────────────┤
│       │ PAGINATION: ◀ 1 2 3 4 5 ... 10 다음 맨끝 ▶          │
├───────┴──────────────────────────────────────────────────────┤
│ FOOTER: 사이트 소개 | 이용약관 | 개인정보 | 고객센터 | ...   │
└──────────────────────────────────────────────────────────────┘
```

## Detailed Specifications

### Header (55px)
- Background: `#1a1a2e`
- Left: hamburger button (☰, hidden on desktop) + logo "MOVIE OTT" in `#e50914`
- Center: search input (dark bg `#2a2a3e`, border `#3a3a4e`) with red "검색" button
- Right: "로그인" link + "회원가입" red button (`#e50914`)

### Announcement Bar (~26px)
- Background: `#c0392b` (dark red)
- Text: white, 12px, two links with ">" separators
- First link: "접속 차단에 관한 새로운 주소 대피관련 안내 >"
- Second link: "2025.xx.xx 공식 도메인 주소가 변경되었습니다 - ontvkorea.com 참고 바랍니다."

### Sidebar (220px)
- Background: `#1a1a2e`, border-right `#2a2a3e`
- Position: fixed, top: 82px (55px header + 27px announcement)
- **Nav items:** 4 main + 3 collapsible sections
- Nav height: 14px font, 10px padding top/bottom, 12px padding left/right
- Active state: border-left 3px `#e50914`, background `#2a2a3e`
- Section headers: 13px bold, uppercase, color `#777`, with arrow `▶`/`▼`
- Sub-items: 13px, `#888`, padding-left 30px (indented: 50px, 12px, `#666`)
- Hover: background `#2a2a3e`, color `#ddd`/`#fff`

### Content Area
- Margin-left: 220px (sidebar width)
- Padding: 20px 25px 60px
- Background: `#141414`

### Page Header
- Title "전체보기": 22px, font-weight 700
- Filter: "필터 선택" label (12px, `#777`) + dropdown select

### Genre Tabs
- Container: flex-wrap, gap 6px, bottom border `#2a2a3e`
- Tab: 5px 14px padding, 12px font, `border-radius: 15px`
- Default: bg `#2a2a3e`, border `#3a3a4e`, color `#999`
- Active: bg `#e50914`, border `#e50914`, color `#fff`
- Hover: bg `#3a3a4e`, color `#ddd`

### Content Grid (5-column)
- Grid: `repeat(5, 1fr)`, gap 15px
- Card: block, hover translateY(-3px)
- Thumbnail: 2:3 aspect ratio, border-radius 5px, bg `#2a2a3e`
- Image: cover, hover scale(1.05)
- NEW badge: absolute, top 6px right 6px, 10px bold, `#e50914` bg, `border-radius: 3px`
- Overlay: inset 0, `rgba(0,0,0,0.4)`, play icon (40px), opacity 0→1 on hover
- Info: 8px 3px padding
- Title: 13px, 500 weight, `#ccc`, white-space nowrap, text-overflow ellipsis
- Meta: 11px, `#777`, rating in `#f5c518`, year in `#666`

### Pagination
- Centered, gap 5px, margin-top 35px, border-top `#2a2a3e`
- Page numbers: 32x32px, 13px, bg `#2a2a3e`, color `#999`
- Active: bg `#e50914`, color `#fff`
- Nav buttons: padding 6px 12px, 12px, same bg/color
- Full set: [이전] [1] [2] [3] [4] [5] ... [10] [다음] [맨끝]

### Footer
- Margin-left: 220px
- Background: `#1a1a2e`, border-top `#2a2a3e`
- Nav: centered, 12px, `#666` separators, `#888` links
- Info: 11px, `#555`

## Responsive Breakpoints

| Width | Columns | Sidebar | Search | Detail |
|-------|---------|---------|--------|--------|
| >1200px | 5 | visible | visible | side-by-side |
| 992-1200px | 4 | visible | visible | side-by-side |
| 768-992px | 3 | visible | visible | stacked |
| <768px | 2 | hidden (slide-in) | hidden | stacked |

### Mobile specifics (≤768px)
- Hamburger menu button visible
- Sidebar: `transform: translateX(-100%)`, `.active` slides to `translateX(0)`
- Content margin-left: 0
- Header search hidden
- Grid: 2 columns, gap 10px

## Sidebar Data for Routes

### Category mapping for sidebar links
```python
SIDEBAR_CATEGORIES = {
    "한국영화": "서사/드라마",  # Maps to TMDB genre "Drama"
    "해외영화": "액션",        # Maps to action
    "애니메이션": "애니메이션", # Maps to animation (genre_id: 16)
    "드라마": "서사/드라마",
    "해외드라마": "액션",
    "예능": "코미디",
    "다큐": "다큐멘터리",
}
```

## Template Context Variables

Pages need at minimum:
- `request`: FastAPI Request
- `tmdb`: TMDBClient instance (for `get_image_url()`, `get_backdrop_url()`)
- `genres`: List of Korean genre names
- For home: `items` (list of trending content)
- For /all: `items`, `current_genre`, `page`, `total_pages`

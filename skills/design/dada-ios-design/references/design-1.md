# iOS Home Screen Template (design-1.md)

Full iPhone-style home screen implementation for kbizhub.com.

## Structure

```
.iphone-frame (390×844, radius 56px, black bezel)
 ├── .dynamic-island (126×36px)
 ├── .status-bar (time + signal/wifi icons)
 ├── .scroll-content
 │    ├── .clock-area (72px time + date)
 │    ├── .search-wrap (glassmorphism 검색창)
 │    ├── .widgets (KBIZ 위젯 + 날씨)
 │    ├── .section-header ("서비스")
 │    ├── .icon-grid (4열, 16개 서비스 아이콘)
 │    ├── .section-header ("즐겨찾기")
 │    └── .icon-grid (4열, 4개 즐겨찾기)
 ├── .dock (고정 하단, 4개 아이콘)
 └── .home-indicator
```

## Key CSS Variables

```css
:root {
  --bg-1: #fef01b;
  --bg-2: #f9d423;
  --bg-3: #ffe082;
  --bg-4: #fff8e1;
  --text: #3e2723;
  --text-dim: #5d4037;
  --text-muted: #8d6e63;
  --label: #4e342e;
  --glass: rgba(255,255,255,0.6);
  --glass-heavy: rgba(255,255,255,0.8);
  --glass-border: rgba(255,255,255,0.7);
}
```

## Implementation Notes

- 업소 개수는 `/data.json`에서 실시간 로드
- 검색창은 `/biz`로 링크 (실제 업소록 페이지)
- 각 서비스 아이콘은 실제 URL로 연결
- 날씨 위젯은 정적 데이터 (추후 API 연동 가능)
- 시계는 JS로 30초마다 업데이트
- 모바일 반응형: max-width 420px에서 프레임 제거, 전체화면

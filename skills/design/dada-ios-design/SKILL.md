---
name: dada-ios-design
description: 'Danang님의 강력한 iOS/iPhone 스타일 디자인 선호 — DADA Universe + menu-1 브랜드. 오직 iOS 스타일만 사용할 것.'
trigger:
  - "kbizhub.com 디자인"
  - "privseai.com/menu-1 스타일 적용"
  - "iPhone/Apple 스타일 UI 요청"
  - "DADA Universe 디자인"
  - "glassmorphism / frosted glass 디자인"
---

# DADA iOS Design System

## ⚠️ 핵심 규칙 (절대 위반 금지)

**사용자는 오직 iOS/iPhone 스타일 디자인만 선호한다.**
- "나는 아이폰스타일 디자인만 선호해 너의 디자인을 쓰지마"
- 내가 임의로 디자인을 만들지 말고, menu-1의 스타일을 100% 따라야 함
- 모든 UI 변경은 먼저 menu-1의 스타일을 참고할 것
- **절대 "어떤 스타일로 할까요?"라고 묻지 말 것** — 정답은 항상 iOS 스타일
- 사용자가 디자인 파일(HTML)을 제공하면 그대로 구현, 수정/개선 금지

## JS 디버깅 팁 (React SPA 주의)

React/Vue SPA 페이지가 빈 화면으로 보일 때:
1. `browser_console`로 JS 에러 확인 — 대부분 **따옴표 이스케이프 문제** (특히 SVG를 JS 문자열에 넣을 때)
2. `node -e "new Function(scriptContent)"` 로 문법 검증
3. 이모지 → SVG 교체 시 따옴표 중첩 조심: SVG는 쌍따옴표, JS는 홑따옴표 사용
4. 페이지 복구("메뉴복구") 요청 시: JS 문법 에러 가장 먼저 확인

## 브랜드 컬러 (OKLch)

```css
:root {
  /* 배경: 웜 선라이즈 옐로우 그라디언트 */
  --bg-gradient: linear-gradient(180deg, #fef01b, #f9d423 40%, #ffe082 70%, #fff8e1);

  /* Glassmorphism 표면 */
  --surface:      rgba(255,255,255,0.55);
  --surface-solid: #fff;
  --glass-border: rgba(255,255,255,0.7);

  /* 텍스트 */
  --fg:       #3e2723;  /* warm brown */
  --muted:    #5d4037;
  --dim:      #8d6e63;

  /* 강조 — 퍼플-핑크-블루 그라디언트 */
  --accent-start: #667eea;
  --accent-mid:   #f093fb;
  --accent-end:   #f5576c;
}
```

## 아이콘 그라디언트 (menu-1 exact)

| 카테고리 | menu-1 출처 | 그라디언트 |
|:---------|:-----------|:----------|
| 한국식당 | .i-dtube | `#ff0000→#cc0000→#990000` |
| 중화요리 | .i-peertube | `#ffcc00→#ff9500` |
| 양식/로컬식 | .i-uni | `#f093fb→#f5576c→#f093fb` |
| 일식당 | .i-bot | `#af52de→#5856d6` |
| 씨푸드 | .i-dada | `#00d2ff→#3a7bd5→#1e5abc` |
| 마트/반찬가게 | .i-masto | `#6364ff→#563acc` |
| 커피/베이커리 | .i-hermes | `#ff6b35→#ff8c42→#ff6b35` |
| 스크린골프 | .i-shorts | `#000→#ff0050→#00f2ea` |
| 병원/약국 | .i-apps | `#5ac8fa→#007aff` |
| 학교/학원 | iOS 그린 | `#30d158→#248a3d` |

**모든 그라디언트 각도는 145deg, 3색 지원 필수**

## 레이아웃

1. **iPhone 프레임** (선택사항): 390×844, border-radius 56px, 검정 베젤
   - Dynamic Island (126×36px, #000, border-radius 20px)
   - 상태바 (56px, time + signal/wifi icons)
   - 홈 인디케이터 (136×5px, 하단 중앙)

2. **시간 표시**: 64~72px / font-weight 200 / letter-spacing -2~-3px

3. **아이콘**: 62×62px / border-radius 16px / `box-shadow: 0 4px 12px rgba(0,0,0,0.4)`
   - 3열(모바일) / 4열(태블릿) 그리드
   - 아이콘 글자 28px, 라벨 11px / font-weight 500

4. **Glassmorphism**: `rgba(255,255,255,0.55~0.75)` + `backdrop-filter: blur(20~30px)`
   - 흰색 테두리 `1px solid rgba(255,255,255,0.7)`
   - border-radius 16px (카드) / 30px (dock) / 14px (검색창)

5. **Dock**: 하단 고정, 프로스트 글라스, border-radius 30px, 4개 아이콘 (52×52px)

6. **바텀시트 모달**: 둥근 상단 모서리, 드래그 핸들바, blur 백드롭 오버레이

## 타이포그래피

```css
font-family: -apple-system, BlinkMacSystemFont, "SF Pro Display", "Segoe UI", Roboto, sans-serif;
-webkit-font-smoothing: antialiased;
```

- 제목: 34px / 700 weight / -0.5px tracking
- 본문: 14~17px / 400~600 weight
- 시계: 64~72px / 200 weight / -2~-3px tracking

## 피해야 할 디자인

- ❌ 다크/네온/사이버펑크 스타일
- ❌ 진한 어두운 배경 (DADA는 따뜻한 옐로우 배경)
- ❌ 복잡한 패턴이나 그라디언트 남용
- ❌ 내가 임의로 디자인하는 것 (항상 menu-1 참고)

## references

- `references/design-1.md` — iOS 홈화면 전체 구현 템플릿 (iPhone frame, clock, widgets, icon grid, dock)
- `references/menu-1-css-extract.md` — privseai.com/menu-1에서 추출한 CSS 변수 및 아이콘 그라디언트

# Hermes Agent Design Analysis (Reference Site)

**URL:** https://hermes-agent.org/ko/
**Date Analyzed:** 2026-05-20
**Style:** Minimalist white/gray, content-first, developer-focused

## Layout Structure (Linear, Single Column)

```
Nav (fixed, glass-effect)
  ├── Logo: "Hermes Agent" text (16px/600)
  ├── Links: 홈 기능 MLOps Quick Start GitHub
  └── Language switcher dropdown

Hero
  ├── Badge: "오픈소스 · MIT · Nous Research"
  ├── H1: "당신과 함께 성장하는 AI 에이전트" (48px→60px)
  ├── Description: 18px light weight, 600px max-width
  ├── CTAs: [무료로 시작하기 →] [자세히 알아보기]
  └── Stats: 4-col grid (40+ | 5 | MIT | 100%)

Feature Tagline
  └── "하나의 에이전트로 모든 것을" + subtitle

Feature Cards (3-column grid, 6 cards)
  ├── Card: icon + title + description
  ├── Style: bg-gray-50, rounded-xl, subtle border
  └── No hover effects beyond subtle shadow

Capabilities Table (3-column: category | detail | ✓)
  ├── 실행 환경 (4 items)
  ├── LLM 제공업체 (4 items)
  ├── 스킬 시스템 (4 items)
  └── 보안 및 개인정보 (4 items)

About Section (2-column text)
  └── "Hermes Agent란?" — 2 col text description

Dark Section (MLOps)
  ├── bg: linear-gradient to gray-900/800
  ├── Title: "MLOps 및 AI 훈련을 위해 구축"
  └── 3 cards: 배치처리 / RL훈련 / 궤적내보내기

Quick Start (5 numbered steps)
  ├── Step circle: 40px, gray-900 bg, white number
  ├── Title + Code block (dark bg, green commands) + Description
  └── Steps: 설치 → 구성 → 채팅 → 연결 → 업데이트

CTA (Dark gradient)
  ├── Title + subtitle + white button with arrow
  └── Same gradient as Dark Section

Footer
  ├── 4-col grid: brand + 3 link columns
  ├── Brand: logo + "당신과 함께 성장하는 AI 에이전트"
  └── Bottom: copyright + privacy/terms links

## Design Tokens

### Colors
- Page bg: #ffffff
- Section alt: #f9fafb (gray-50)
- Dark bg: #111827 → #1f2937 (gray-900→800 gradient)
- Text primary: #111827 (gray-900)
- Text secondary: #4b5563 (gray-600)
- Text muted: #6b7280 (gray-500)
- Text light: #9ca3af (gray-400)
- Borders: #e5e7eb (gray-200)
- Button (primary): #111827 bg → hover #1f2937
- Button (secondary): transparent, 1px #e5e7eb
- Button (CTA in dark): white bg → hover #f3f4f6
- Code bg: #111827
- Code command: #22c55e (green-400)
- Code comment: #6b7280 (gray-500)
- Link: #4b5563 → hover #111827
- Warning bg: #fef3c7 (amber-100)
- Warning text: #92400e (amber-800)

### Typography
- Font family: Inter only (no Korean-specific font)
- Hero H1: 48px→60px, font-bold (700)
- Section title: 36px, font-bold
- Section subtitle: 18px, font-light (300), text-gray-500
- Feature title: 16px, font-semibold
- Feature body: 14px, text-gray-600
- Stats number: 30px, font-bold, text-gray-900
- Code: 13px, font-mono
- Footer heading: 13px, font-semibold, uppercase
- Footer links: 14px

### Spacing
- Section padding: py-20 (80px) / py-24 for heroes
- Container max: max-w-7xl (1280px)
- Card padding: p-6 or p-8
- Grid gap: 8 (32px) or 6 (24px)
- Card gap: 6 (24px) or 8 (32px)

### Radius
- Buttons: rounded-lg (8px)
- Cards: rounded-xl (12px) or rounded-lg
- Badges: rounded-full (50px)
- Code blocks: rounded-lg (8px)

### Shadows
- Card: shadow-sm only (0 1px 2px rgba(0,0,0,0.05))
- Button hover: shadow-md
- No glow shadows

## Key Differences from DADA's Previous Design

| Aspect | Old DADA (Dark Purple) | Hermes Style (Current) |
|--------|----------------------|----------------------|
| Background | #0a0618 (dark purple) | #ffffff (white) |
| Cards | purple border + glow | gray border + subtle shadow |
| Hero | gradient + floating orbs | white + grid pattern overlay |
| Stats | gradient text, count-up | plain text, static |
| Icons | emoji | SVG line icons |
| Buttons | pill shape (50px) | rounded-lg (8px) |
| Feature count | 12 | 6 (compressed) |
| Code blocks | none | dark bg + green commands |
| Animation | scroll reveal, parallax | minimal hover only |
| Layout | center-aligned everything | cards left-aligned |

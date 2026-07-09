# Next.js Theme Injection

Injecting an external dark-theme card style into an existing Next.js 14 app (kbizlink case study).

## Approach

We took a standalone HTML/Flask app (오늘의베스트/todaybest) and injected its style into an existing Next.js project.

### 1. CSS Injection

Append new styles to `src/app/globals.css`. Use scoped class name prefix (`tb-`) to avoid conflicts:

```css
:root .todaybest-mode {
  --tb-bg: #0a0a0f;
  --tb-text: #e4e4e7;
  --tb-accent: #00ffa8;
  --tb-card-bg: rgba(255,255,255,0.03);
  --tb-card-border: rgba(255,255,255,0.06);
  /* ... */
}
.tb-post-card { /* card styles */ }
.tb-post-list { /* list styles */ }
```

### 2. New Route Page

Create `src/app/best/page.tsx` (or replace `src/app/page.tsx` for homepage):

```tsx
'use client';

export default function BestPage() {
  return (
    <div className="todaybest-mode" style={{ background: '#0a0a0f', minHeight: '100vh' }}>
      <div className="tb-hero">...</div>
      <div className="tb-post-list">...</div>
    </div>
  );
}
```

### 3. Navigation Update

Add nav item in the layout component:

```tsx
// In nav items array
{ href: "/best", label: "트렌딩" }
```

### 4. Building

```bash
npx next build    # builds static pages
```

Check the routes output in build summary — `/best` should appear with the correct size.

### 5. Restart

```bash
kill $(lsof -ti:3001)
npx next start -p 3001 > /tmp/app.log 2>&1 &
```

## Key Design Elements (todaybest style)

- Dark background: `#0a0a0f`
- Accent: `#00ffa8` (green gradient)
- Cards: `rgba(255,255,255,0.03)` with hover translateX(4px)
- Rank badges: gold/silver/bronze
- Glass-morphism header: `rgba(10,10,15,0.85)` + `backdrop-filter: blur(20px)`
- Section dividers: gradient line `transparent → green → transparent`

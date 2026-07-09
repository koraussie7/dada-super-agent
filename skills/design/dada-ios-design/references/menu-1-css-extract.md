# Menu-1 CSS Extract (privseai.com/menu-1)

Source: https://privseai.com/menu/_shared/menu.css (via curl)

## CSS Variables

```css
:root {
  --bg-gradient: linear-gradient(180deg, #fef01b, #f9d423 40%, #ffe082 70%, #fff8e1);
  --logo-start: #fef01b;
  --logo-mid:   #f9d423;
  --logo-end:   #f093fb;
  --h1-start:   #667eea;
  --h1-mid:     #f093fb;
  --h1-end:     #f5576c;
  --ear-start:  #764ba2;
  --ear-end:    #667eea;
  
  --text:           #3e2723;
  --text-dim:       #5d4037;
  --text-muted:     #8d6e63;
  --label:          #4e342e;
  --section-title:  #5d4037;
  --section-sub:    rgba(62, 39, 35, 0.5);
  --wrap-bg:        rgba(255, 255, 255, 0.55);
  --wrap-border:    rgba(255, 255, 255, 0.7);
}
```

## Icon Gradients (exact)

| Class | Gradient |
|:------|:---------|
| `.i-uni` | `linear-gradient(145deg, #f093fb, #f5576c, #f093fb)` |
| `.i-dtube` | `linear-gradient(145deg, #ff0000, #cc0000, #990000)` |
| `.i-masto` | `linear-gradient(145deg, #6364ff, #563acc)` |
| `.i-dada` | `linear-gradient(145deg, #00d2ff, #3a7bd5, #1e5abc)` |
| `.i-hermes` | `linear-gradient(145deg, #ff6b35, #ff8c42, #ff6b35)` |
| `.i-live` | `linear-gradient(145deg, #ff2d55, #ff3b30)` |
| `.i-shorts` | `linear-gradient(145deg, #000, #ff0050, #00f2ea)` |
| `.i-peertube` | `linear-gradient(145deg, #ffcc00, #ff9500)` |
| `.i-tv` | `linear-gradient(145deg, #48484a, #3a3a3c)` |
| `.i-apps` | `linear-gradient(145deg, #5ac8fa, #007aff)` |
| `.i-pay` | `linear-gradient(145deg, #34c759, #30b350)` |
| `.i-shopping` | `linear-gradient(145deg, #ff9500, #ff9f0a)` |
| `.i-dalink` | `linear-gradient(145deg, #007aff, #0051d5)` |
| `.i-puter` | `linear-gradient(145deg, #8e8e93, #636366)` |
| `.i-bot` | `linear-gradient(145deg, #af52de, #5856d6)` |

## Icon container (app-icon)

```css
.app-icon {
  width: 62px; height: 62px; border-radius: 16px;
  display: flex; align-items: center; justify-content: center;
  font-size: 28px;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.4);
  transition: transform 0.15s;
}
.app-icon:active { transform: scale(0.92); }
```

## App label

```css
.app-label {
  font-size: 11px; color: var(--label);
  text-align: center; max-width: 70px;
  overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
  font-weight: 500;
}
```

## Primary CTA (홈 → frosted glass card)

```css
.primary-cta {
  display: flex; align-items: center;
  padding: 14px 20px;
  background: var(--wrap-bg);           /* rgba(255,255,255,0.55) */
  border: 1px solid var(--wrap-border); /* rgba(255,255,255,0.7) */
  border-radius: 16px;
  backdrop-filter: blur(20px);
  -webkit-backdrop-filter: blur(20px);
  margin: 12px 0;
  box-shadow: 0 2px 20px rgba(0,0,0,0.08);
}
```

## Time/Date

```css
.time {
  font-size: 64px; font-weight: 200; text-align: center;
  letter-spacing: -2px; margin: 20px 0 4px;
  color: var(--text);
}
.date-str {
  font-size: 15px; color: var(--text-dim); font-weight: 400;
  text-align: center;
}
```

## Grid

```css
.grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 14px;
  padding: 24px 0;
}
```

## Note

All gradients use **145deg** angle. Some are 2-color, some are 3-color.
Always verify exact gradient strings — do not approximate.

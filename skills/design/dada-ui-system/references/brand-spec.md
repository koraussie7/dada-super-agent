# Brand Spec — Privseai / DADA Universe

Extracted from live CSS at `https://privseai.com/menu/_shared/menu.css`.

## Color Tokens (OKLch)

```css
:root {
  /* Background: warm sunrise yellow gradient */
  --bg-gradient: linear-gradient(180deg, oklch(92% 0.12 95), oklch(88% 0.14 85) 40%, oklch(90% 0.10 80) 70%, oklch(96% 0.04 85));

  /* Surface / glass */
  --surface:      oklch(100% 0 0 / 0.55);
  --surface-solid: oklch(100% 0 0);
  --glass-border: oklch(100% 0 0 / 0.7);

  /* Text */
  --fg:       oklch(32% 0.04 60);    /* #3e2723 */
  --muted:    oklch(42% 0.035 55);   /* #5d4037 */
  --dim:      oklch(54% 0.03 50);    /* #8d6e63 */

  /* Accent — purple-pink-blue gradient used in headings & CTA */
  --accent-start: oklch(55% 0.18 290);  /* #667eea */
  --accent-mid:   oklch(62% 0.20 340);  /* #f093fb */
  --accent-end:   oklch(58% 0.22 10);   /* #f5576c */

  /* Icon gradients (per category) */
  --icon-red:     linear-gradient(145deg, #ff0000, #cc0000, #990000);
  --icon-purple:  linear-gradient(145deg, #f093fb, #f5576c, #f093fb);
  --icon-blue:    linear-gradient(145deg, #6364ff, #563acc);
  --icon-cyan:    linear-gradient(145deg, #00d2ff, #3a7bd5, #1e5abc);
  --icon-orange:  linear-gradient(145deg, #ff6b35, #ff8c42, #ff6b35);
  --icon-pink:    linear-gradient(145deg, #ff2d55, #ff3b30);
  --icon-green:   linear-gradient(145deg, #34c759, #30b350);
  --icon-yellow:  linear-gradient(145deg, #ff9500, #ff9f0a);
  --icon-gray:    linear-gradient(145deg, #8e8e93, #636366);
  --icon-dark:    linear-gradient(145deg, #48484a, #3a3a3c);
  --icon-mint:    linear-gradient(145deg, #5ac8fa, #007aff);
}
```

## Typography

- Font stack: `-apple-system, BlinkMacSystemFont, "SF Pro Display", "Segoe UI", Roboto, sans-serif`
- Display: 34px / 700 weight / -0.5px tracking
- Body: 14–17px / 400–600 weight
- Clock: 64px / 200 weight / -2px tracking

## Layout Posture

1. iOS-native chrome: status bar, frosted glass elements, large clock, bottom dock with blur backdrop
2. 3-column icon grid with 14px gap, 62px icons with 16px radius and strong drop shadows
3. Glassmorphism: rgba(255,255,255,0.55–0.75) backgrounds with backdrop-filter: blur(20px) and white borders
4. Bottom sheet modals with drag handle, rounded top corners, blur backdrop overlay
5. Warm yellow gradient background — the defining visual signature; sunrise-to-cream sweep
6. Fixed dock at bottom center with frosted glass pill shape, 4 core service icons

# Glass-Morphism / Kinetic Typography Design System for HyperFrames

## When to Use This

Use this design system INSTEAD of CSS-only character art (stick figures / circle-head characters) when:
- The user expects polished, professional-looking video (not "조잡한" / crude animation)
- The content is educational, informative, or tips-based (not character-driven drama)
- No image generation API is available
- The user hasn't explicitly approved a "webtoon stick figure" style

This system produces results comparable to popular Korean infographic/self-improvement YouTube Shorts channels (YourCeline, 큰나래, etc.).

## Design Principles

1. **Dark gradient backgrounds** — create depth without artwork
2. **Glass card elements** — `backdrop-filter: blur()` with subtle borders for modern look
3. **Emoji-only characters** — replace CSS stick figures with emoji (💃 🧑 💬 🙋)
4. **Kinetic typography** — animated text reveals and emphasis
5. **Gradient accents** — colored highlights (blue, pink, green) for key terms
6. **No crude CSS art** — no circle heads, rectangle bodies, or hand-drawn CSS shapes

## CSS System

### Background Gradients

```css
.bg-dark { background: #0f0f23; }
.bg-gradient-1 { background: linear-gradient(135deg, #0f0f23 0%, #1a1a4e 50%, #2d1b69 100%); }
.bg-gradient-2 { background: linear-gradient(135deg, #1a1a4e 0%, #2d1b69 50%, #1a1a4e 100%); }
.bg-gradient-3 { background: linear-gradient(135deg, #0f0f23 0%, #1a1a4e 50%, #0f3460 100%); }
```

### Glass Card

```css
.glass-card {
  background: rgba(255,255,255,0.05);
  backdrop-filter: blur(20px);
  border: 1px solid rgba(255,255,255,0.1);
  border-radius: 30px;
  box-shadow: 0 8px 32px rgba(0,0,0,0.3);
}
```

### Floating Background Orbs

```css
.floating {
  position: absolute;
  border-radius: 50%;
  filter: blur(60px);
  opacity: 0.15;
}
.floating-1 { width: 300px; height: 300px; background: #60a5fa; }
.floating-2 { width: 200px; height: 200px; background: #f472b6; }
.floating-3 { width: 250px; height: 250px; background: #34d399; }
```

### Accent Colors

```css
.text-accent  { color: #60a5fa; }  /* Blue - primary highlight */
.text-green   { color: #34d399; }  /* Green - success/confirmation */
.text-pink    { color: #f472b6; }  /* Pink - emotional emphasis */
.text-yellow  { color: #fbbf24; }  /* Yellow - callout/attention */
.text-purple  { color: #a78bfa; }  /* Purple - secondary highlight */
.text-gray    { color: rgba(255,255,255,0.6); }  /* Muted/secondary text */
```

### Badges

```css
.badge {
  display: inline-flex; align-items: center; gap: 10px;
  padding: 12px 28px; border-radius: 50px;
  font-size: 28px; font-weight: 700;
}
.badge-blue  { background: rgba(96,165,250,0.2); color: #60a5fa; border: 1px solid rgba(96,165,250,0.3); }
.badge-green { background: rgba(52,211,153,0.2); color: #34d399; border: 1px solid rgba(52,211,153,0.3); }
.badge-pink  { background: rgba(244,114,182,0.2); color: #f472b6; border: 1px solid rgba(244,114,182,0.3); }
```

### Chat Message Bubbles

```css
.chat-row { display: flex; align-items: flex-start; gap: 16px; padding: 16px 24px; border-radius: 16px; }
.chat-left  { background: rgba(96,165,250,0.1); }
.chat-right { background: rgba(244,114,182,0.1); flex-direction: row-reverse; }

.chat-avatar { width: 48px; height: 48px; border-radius: 50%; display: flex; align-items: center; 
               justify-content: center; font-size: 24px; flex-shrink: 0; }
.chat-avatar.a { background: rgba(96,165,250,0.3); }
.chat-avatar.b { background: rgba(244,114,182,0.3); }
```

### Highlight Underline

```css
.highlight-accent {
  background: linear-gradient(180deg, transparent 60%, rgba(96,165,250,0.3) 60%);
  display: inline;
}
```

### Strike-Through for Bad Examples

```css
.strike { text-decoration: line-through; opacity: 0.4; }
```

### Bottom Progress Bar

```css
.bottom-bar {
  position: absolute; bottom: 0; left: 0; right: 0;
  height: 6px;
  background: linear-gradient(90deg, #60a5fa, #a78bfa, #f472b6);
}
```

## Scene Structure Template

```html
<!-- Each scene: clip + bg-gradient + audio -->
<div id="scene-name" class="clip scene bg-gradient-1" data-start="0" data-duration="8" data-track-index="N">
  <!-- Floating background orbs -->
  <div class="floating floating-1" style="top:-50px; right:-80px;"></div>
  
  <!-- Content centered vertically -->
  <div style="position:absolute; top:280px; left:80px; right:80px; text-align:center;">
    <div class="heading-text text-white">Main Message</div>
    <div class="badge badge-blue" style="margin:0 auto;">🏷️ Tag</div>
  </div>
  
  <!-- Glass card for detailed content -->
  <div class="glass-card" style="position:absolute; top:520px; left:80px; right:80px; padding:40px;">
    <div class="body-text text-white">Content here</div>
  </div>
  
  <!-- Audio with correct timing -->
  <audio id="audio1" data-start="0.5" data-duration="7.9" data-track-index="N+1" src="assets/s01.wav"></audio>
  
  <!-- Bottom progress bar -->
  <div class="bottom-bar"></div>
</div>
```

## Typography Scale

| Class | Usage | Size |
|-------|-------|------|
| `.display-text` | Hero/title | 72px, weight 900 |
| `.heading-text` | Section headings | 52px, weight 900 |
| `.body-text` | Body content | 36px, weight 700 |
| `.caption-text` | Footer/credits | 28px, weight 400 |
| `.keyword-tag` | Tag/chips | 28px, weight 700 |

All use `font-family: 'Noto Sans KR', sans-serif` via Google Fonts import.

## GSAP Animation Patterns

```js
// Title entrance
tl.from("#element .display-text", { y: 40, opacity: 0, duration: 0.6, ease: "power2.out" }, 0.8);

// Badge pop-in
tl.from("#element .badge", { scale: 0, opacity: 0, duration: 0.4, ease: "back.out(2)" }, 1.8);

// Glass card fade up
tl.from("#element .glass-card", { scale: 0.95, opacity: 0, duration: 0.4 }, 9.5);

// Keyword stagger
tl.from("#element .keyword-tag", { y: 20, opacity: 0, duration: 0.3, stagger: 0.1 }, 10.5);

// Chat message reveal
tl.to("#msg2", { opacity: 1, x: -10, duration: 0.4, ease: "power2.out" }, 16);

// Result card callout
tl.to("#callout", { opacity: 1, y: -10, duration: 0.5 }, 20);

// Step cards stagger
tl.from("#element .glass-card-light", { y: 20, opacity: 0, duration: 0.3, stagger: 0.1 }, 40);

// Glowing floating orbs (present, no animation needed)
```

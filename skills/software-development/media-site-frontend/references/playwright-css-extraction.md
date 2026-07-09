# Playwright CSS Extraction — Reverse-Engineer Any Site's Design

## When to Use
- User says "make the UI identical to [reference-site]"
- Need exact computed CSS values (font-size, color, spacing, border-radius, gap)
- Reference site uses CSS modules, Tailwind, or any framework — computed styles are always accurate
- Clone a competitor's design at pixel level

## Setup

```bash
pip install playwright
playwright install chromium
```

Single-file Python script pattern (no jest/puppeteer needed):

```python
from playwright.sync_api import sync_playwright
import json

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page(viewport={'width': 1920, 'height': 1080})
    page.goto('https://reference-site.com', timeout=30000, wait_until='networkidle')

    # Extract computed styles
    data = page.evaluate("""() => {
        const el = document.querySelector('.target-class');
        const cs = getComputedStyle(el);
        return {
            display: cs.display,
            fontSize: cs.fontSize,
            fontWeight: cs.fontWeight,
            lineHeight: cs.lineHeight,
            color: cs.color,
            background: cs.background,
            borderRadius: cs.borderRadius,
            padding: cs.padding,
            gap: cs.gap,
        };
    }""")

    print(json.dumps(data, indent=2))
    browser.close()
```

## Key Patterns

### 1. Extract Computed Styles from Any Element

The `page.evaluate()` function runs JS in the browser context. `getComputedStyle(el)` returns the **final resolved values** — no CSS module hash or Tailwind class mystery.

```python
# Bad: matching against className which has CSS module hashes
el.get_attribute('class')
# => "movieCard_movieCardImage__RH4ma" (changes every build)

# Good: reading computed style
page.evaluate("""() => {
    const el = document.querySelector('[class*=movieCardImage]');
    const cs = getComputedStyle(el);
    return {
        borderRadius: cs.borderRadius,  # "10px" — always accurate
        aspectRatio: cs.aspectRatio,    # "2 / 3"
        background: cs.background,      # "rgb(11, 15, 20)"
    };
}""")
```

### 2. Query by Substring of Class Name

CSS module hashes (`movieCard_movieCardImage__RH4ma`) look random but the readable prefix is stable. Use `[class*=partial-name]` in selectors:

```python
# Find cards
page.query_selector_all('[class*=movieCard], [class*=media-card], [class*=card]')

# Find swiper slides
page.query_selector_all('[class*=swiper-slide]')

# Find hero
page.query_selector_all('[class*=hero], [class*=banner], [class*=swiper]')
```

### 3. Extract Multiple Items at Once

```python
page.evaluate("""() => {
    const cards = document.querySelectorAll('a[href*=\"/title/\"], a[href*=\"/movie/\"], a[href*=\"/tv/\"]');
    const result = [];
    for (const a of cards) {
        const img = a.querySelector('img');
        const container = a.querySelector('[class*=movieCardImage]');
        if (!img || !container) continue;
        const cs = getComputedStyle(a);
        result.push({
            borderRadius: cs.borderRadius,
            aspectRatio: getComputedStyle(container).aspectRatio,
            imgSrc: img.getAttribute('src'),
            html: a.outerHTML.slice(0, 500),  # first 500 chars
        });
        if (result.length >= 3) break;
    }
    return result;
}""")
```

### 4. Get Full Layout Information

```python
# Grid layout
page.evaluate("""() => {
    const grids = document.querySelectorAll('*');
    for (const g of grids) {
        const cs = getComputedStyle(g);
        if (cs.display !== 'grid') continue;
        const children = Array.from(g.children);
        const hasImages = children.some(c => c.querySelector('img'));
        if (hasImages && children.length >= 4) {
            return {
                gridTemplateColumns: cs.gridTemplateColumns,
                gap: cs.gap,
                padding: cs.padding,
                childCount: children.length,
            };
        }
    }
    return null;
}""")

# Section heading container spacing
page.evaluate("""() => {
    const h2s = document.querySelectorAll('h2');
    for (const h of h2s) {
        if (h.innerText.includes('Trending') || h.innerText.includes('Popular')) {
            const parent = h.parentElement;
            const pCs = getComputedStyle(parent);
            return {
                headingText: h.innerText.slice(0, 30),
                headingFontSize: getComputedStyle(h).fontSize,
                headingFontWeight: getComputedStyle(h).fontWeight,
                parentDisplay: pCs.display,
                parentGap: pCs.gap,
                parentMarginBottom: pCs.marginBottom,
            };
        }
    }
    return null;
}""")
```

### 5. Hero Layout / Gap Between Sections

```python
page.evaluate("""() => {
    const hero = document.querySelector('[class*=swiper]');
    const sections = document.querySelectorAll('section');
    if (!hero || sections.length === 0) return null;
    const heroRect = hero.getBoundingClientRect();
    for (const s of sections) {
        const text = s.innerText || '';
        if (text.includes('Trending') || text.includes('TOP 10')) {
            const sRect = s.getBoundingClientRect();
            const sCs = getComputedStyle(s);
            return {
                heroBottom: heroRect.bottom,
                sectionTop: sRect.top,
                gap: sRect.top - heroRect.bottom,
                sectionMarginTop: sCs.marginTop,
            };
        }
    }
    return null;
}""")
```

### 6. Take Screenshot for Visual Reference

```python
page.screenshot(path='/tmp/reference.png', full_page=True)
# Full page = scroll capture. Remove full_page for viewport only.
```

## Attribute Extraction Quick Reference

| What you want | How to get it |
|--------------|---------------|
| Font size, weight, color | `getComputedStyle(el).fontSize` |
| Border radius | `getComputedStyle(el).borderRadius` |
| Background (incl. gradients) | `getComputedStyle(el).background` |
| Box shadow | `getComputedStyle(el).boxShadow` |
| Gap between grid/flex items | `getComputedStyle(el).gap` |
| Aspect ratio | `getComputedStyle(el).aspectRatio` |
| Inner text | `el.innerText` |
| Inner HTML | `el.innerHTML` or `el.outerHTML` |
| Link href | `el.getAttribute('href')` |
| Image src | `el.getAttribute('src')` |
| Element position on page | `el.getBoundingClientRect()` |

## Extracting Background Gradients

CSS gradients show in the `background` property but are truncated in the JSON. Get them separately:

```python
page.evaluate("""() => {
    const el = document.querySelector('.vignette');
    const cs = getComputedStyle(el);
    return { backgroundImage: cs.backgroundImage };
}""")
```

## Pitfalls

1. **CSS class name hashes change per build**: Never hardcode `className` values from the extracted HTML. Use `[class*=partial-name]` selectors or `getComputedStyle()` instead.

2. **wait_until='networkidle' may hang**: If the site has long-polling or websockets, use `'domcontentloaded'` + `page.wait_for_timeout(3000)` instead.

3. **Page might block headless browsers**: Some sites detect Playwright. Use `page.set_extra_http_headers({'User-Agent': 'Mozilla/5.0 ...'})` or `page.route()` to modify request headers.

4. **Viewport size affects layout**: Always set explicit viewport: `page.new_viewport({'width': 1920, 'height': 1080})`. The computed values (card width, grid columns) depend on viewport size.

5. **Animations delay measurements**: Use `page.wait_for_timeout(1000)` after navigation if CSS transitions/animations affect initial state.

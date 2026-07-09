# DADA Universe Shared Menu System: Cross-Domain Deployment

How to serve the DADA Universe menu UI (shell.html + menu.js) on multiple domains (e.g., privseai.com/menu1/ and kbizhub.com) using Caddy.

## Architecture

```
/var/www/privseai/menu/
  _shared/
    shell.html      ← DADA Universe root template
    menu.css         ← styles
    menu.js          ← DOM renderer (pathname-dependent)
    menu-data.js     ← menu content (MENU_DATA, MENU_THEMES)
    icons/           ← SVG icons for each menu item

/var/www/privseai/menu1/
  index.html         ← SYMLINK → ../menu/_shared/shell.html
```

## How menu.js Path Detection Works

`menu.js` checks the URL path to determine which menu to render:

```javascript
var match = location.pathname.match(/^\/menu(\d)\/?$/);
if (!match) return;                // ← silently exits if not /menuN/
var id = match[1];                 // → loads window.MENU_DATA[id]
```

This means:
- `privseai.com/menu1/` → pathname `/menu1/` → match → id=1 → renders DADA Universe
- `kbizhub.com/` → pathname `/` → NO match → page stays blank (empty #app div)

## Solution A: Caddy Redirect

Redirect the root path to `/menu1/` so menu.js matches:

```caddy
kbizhub.com {
    encode gzip zstd

    # Root → /menu1/ redirect (satisfies menu.js pathname check)
    redir / /menu1/ 302
    redir /menu1 /menu1/ 302

    # Shared menu assets (CSS, JS, SVG icons)
    handle_path /menu/* {
        root * /var/www/privseai/menu
        header Cache-Control "no-cache, no-store, must-revalidate"
        header Pragma "no-cache"
        header Expires "0"
        file_server
    }

    # Menu1 page (DADA Universe shell)
    handle_path /menu1/* {
        root * /var/www/privseai/menu1
        header Cache-Control "no-cache, no-store, must-revalidate"
        header Pragma "no-cache"
        header Expires "0"
        file_server
    }
}
```

**Trade-off:** URL in the browser shows `/menu1/` instead of root `/`.

## Solution B: Self-Contained Inline Renderer

For domains that need the SAME visual design (menu.css framework, elephant SVG, clock, dock) but with **different content** (e.g., a business directory instead of DADA service links), create a self-contained HTML page at the target domain's root:

### Caddy Config

```caddy
kbizhub.com {
    encode gzip zstd

    # Shared menu assets (CSS, SVG icons — still needed for visual framework)
    handle_path /menu/* {
        root * /var/www/privseai/menu
        header Cache-Control "no-cache, no-store, must-revalidate"
        file_server
    }

    # Custom page with inline renderer
    handle {
        root * /var/www/kbizhub
        header Cache-Control "no-cache, no-store, must-revalidate"
        file_server
    }
}
```

### HTML Page Pattern

The self-contained page:

1. **Loads `menu.css`** from shared path → gets all the visual framework (grid, sections, app cards, dock, header, primary-cta, clock)
2. **Loads `menu-data.js`** (for theme definitions: `MENU_THEMES`)
3. **Has inline JS** that copies the `menu.js` renderer but **bypasses the pathname check** (hardcodes `id = "1"`)
4. **Loads custom data** (e.g., `data.json`) and renders it using the same `.grid`, `.app`, `.app-icon`, `.app-label` classes

```html
<!DOCTYPE html>
<html lang="ko">
<head>
  <link rel="stylesheet" href="/menu/_shared/menu.css">
  <style>
    /* Dark theme override */
    :root {
      --bg-gradient: linear-gradient(135deg, #0f0c29, #302b63, #24243e);
      --text: #eee;
      --section-title: #4ecca3;
      --h1-start: #4ecca3;
      --h1-mid: #36d1dc;
      --h1-end: #5b86e5;
      --logo-start: #4ecca3;
      --logo-mid: #36d1dc;
      --logo-end: #5b86e5;
      --ear-start: #302b63;
      --ear-end: #0f0c29;
    }
    /* Custom search bar, category tabs, modal */
    .search-bar input { ... }
    .cat-tab.active { background: #4ecca3; color: #0f0c29; }
    .modal { background: linear-gradient(135deg, #1a1a2e, #16213e); }
  </style>
</head>
<body>
  <div id="app"></div>

  <script src="/menu/_shared/menu-data.js"></script>
  <script>
  // Hardcode menu1 — no pathname check
  var id = "1";
  var cfg = window.MENU_DATA && window.MENU_DATA[id];
  var t = window.MENU_THEMES && window.MENU_THEMES[cfg.theme];

  // Inject CSS variables (same as menu.js)
  var s = document.documentElement.style;
  s.setProperty("--bg-gradient", t.bg);
  s.setProperty("--logo-start", t.logoStart);
  // ... all theme vars

  // Copy the SECTIONS / DOCK arrays from menu.js (or replace with custom data)
  var SECTIONS = [ /* ... your data ... */ ];
  var DOCK = [ /* ... bottom dock links ... */ ];

  // Render using menu.css classes: .header, .grid, .app, .app-icon, .app-label, .dock, .primary-cta
  function render() { ... }
  function tick() { /* clock */ }
  render();
  setInterval(tick, 30000);
  </script>
</body>
</html>
```

### Advantages Over Redirect Approach

| Aspect | Redirect (Solution A) | Self-Contained (Solution B) |
|--------|----------------------|-----------------------------|
| URL | Shows `/menu1/` | Clean `/` root |
| Content | Fixed to MENU_DATA | Customizable with any data |
| menu.js dependency | Full (shared file) | Only CSS + theme data |
| Render control | Black box | Full control over rendering |
| Maintenance | Update menu.js → all domains update | Each domain has its own page |

### When to Use Each

- **Solution A** (redirect): The domain should show the EXACT same DADA Universe menu as privseai.com/menu1/, with no custom content. Fast to set up.
- **Solution B** (self-contained): The domain needs the same VISUAL DESIGN but different CONTENT (e.g., a business directory, a custom dashboard, a landing page with different sections). More work up front but gives full control.

### Category Tabs + Search (for Directory Pages)

When building a directory page with the menu.css grid, add category filter tabs and search:

```javascript
// Category tabs — render with count
var cats = groupByCategory(data);
var tabHtml = '<div class="cat-tab active" onclick="filterCategory(\'all\')">ALL</div>';
Object.keys(cats).sort().forEach(function(c) {
  tabHtml += '<div class="cat-tab" onclick="filterCategory(...)">' + c + ' (' + cats[c].length + ')</div>';
});

// Business grid — reuse menu.css `.grid` + `.app` + `.app-icon` + `.app-label`
cats[cat].forEach(function(biz) {
  html += '<a class="app" href="javascript:void(0)" onclick="showModal(...)">' +
          '<div class="biz-icon" style="background:linear-gradient(135deg,' + color0 + ',' + color1 + ')">' +
          '<span>' + emoji + '</span></div>' +
          '<div class="app-label">' + esc(biz.name) + '</div></a>';
});
```

## Key Points

| Aspect | Detail |
|--------|--------|
| `redir / /menu1/ 302` | Redirects root to `/menu1/` — the browser URL changes to `/menu1/` |
| `redir /menu1 /menu1/ 302` | Ensures trailing slash for `menu.js` regex |
| `handle_path /menu/*` | Strips `/menu` prefix, serves from shared directory — handles `/menu/_shared/menu.js`, `/menu/_shared/menu.css` |
| `handle_path /menu1/*` | Strips `/menu1` prefix, serves from `menu1` directory — `index.html` → `shell.html` via symlink |
| `menu1/index.html` | Symlinked to `_shared/shell.html` — single source of truth |
| Cache headers | `no-cache, no-store, must-revalidate` — the shell and JS are lightweight, no need to cache |

## Why NOT `history.replaceState` or JavaScript Hacks

Attempting to override `location.pathname` via:
```javascript
Object.defineProperty(location, 'pathname', { get: function() { return '/menu1/'; } });
```
**does NOT work** — `location` is a special host object whose properties cannot be overridden via `Object.defineProperty`.

Using `history.replaceState(null, '', '/menu1/')` BEFORE loading `menu.js` DOES work (changes the URL synchronously) but leaves the browser on the `/menu1/` URL. The Caddy redirect approach is cleaner — same result, no JS trickery.

## Common Pitfalls

### 1. Root page is blank (empty #app div)
Check if `menu.js`'s pathname regex matches the current URL. If `kbizhub.com/` is served directly without redirect, the regex `^\/menu(\d)\/?$` fails.
- **Fix:** Either use Solution A (redirect) or Solution B (self-contained inline renderer with hardcoded id).

### 2. menu.css / menu.js return 404
The `handle_path /menu/*` block must be present. Without it, the browser requests `https://domain.com/menu/_shared/menu.js` which has no handler.

### 3. Same hostname across imported Caddyfiles merges routes
If another imported Caddyfile also defines `kbizhub.com { ... }`, Caddy **merges** both blocks' handlers. The `handle_path /menu/*` block from one file and a `file_server` root from another combine. This caused a real debugging session where a simple `root * /var/www/kbizhub; file_server` block was unexpectedly merged with `/menu/_shared/*` and `/usdt*` routes from another config.

**Diagnose with:**
```bash
caddy adapt --config /etc/caddy/Caddyfile 2>/dev/null | python3 -c "
import sys, json
config = json.load(sys.stdin)
for app in config.get('apps',{}).get('http',{}).get('servers',{}).values():
    for route in app.get('routes',[]):
        for match in route.get('match',[]):
            if 'host' in match and 'kbizhub' in str(match['host']):
                r = json.dumps(route, indent=2)
                print(f'{match[\"host\"]}: {len(r)} chars')
"
```

**Prevention:**
```bash
grep -rn "^kbizhub.com {" /etc/caddy/Caddyfile /etc/caddy/Caddyfile.* 2>/dev/null | grep -v .bak
```

### 4. `menu1/index.html` is a symlink — check it
If `ls -la /var/www/privseai/menu1/index.html` shows a broken symlink, the page returns 404. Verify:
```bash
readlink -f /var/www/privseai/menu1/index.html
```

### 5. Other static paths (e.g., data.json) may be needed
If the custom page references additional data files (like `data.json` for a business directory), either:
- Copy the data file to the custom domain's root directory
- Or add a `handle_path /menu1/*` block for the shared data directory
- Or use `/data.json` (served from the custom root via the catch-all `handle` block)

### 6. `location.pathname` is NOT overridable via `Object.defineProperty`
The `location` object is a special host object. Attempting `Object.defineProperty(location, 'pathname', ...)` silently fails — no error, no effect. Don't rely on this approach.

## Verification

```bash
# Check redirect
curl -sI "https://kbizhub.com/" | grep -i "^location"
# → https://kbizhub.com/menu1/

# Check page renders
curl -sL "https://kbizhub.com/" | grep -o '<title>[^<]*</title>'

# Check shared assets load
curl -sI "https://kbizhub.com/menu/_shared/menu.js" | head -1
# → HTTP/2 200

# Caddy reload
caddy reload --config /etc/caddy/Caddyfile
```

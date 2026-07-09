# Static Monitor App Behind Caddy (Subpath)

Pattern for creating a self-contained HTML/JS monitoring app that polls a backend API and serves it under a Caddy subpath like `https://example.com/appname/`.

## Workflow

### 1. Create the App Directory

```bash
mkdir -p /var/www/privseai/puter-apps/<appname>
```

### 2. Write the App

Create a standalone `index.html` with embedded CSS + JS. Key design choices:

- **Self-contained** — No build step, no external dependencies beyond optional CDN fonts/icons
- **Polling** — `setInterval(fetchMessages, 3000)` for real-time feel
- **CSS-in-HTML** — Inline `<style>` block, no external stylesheet needed
- **Dark theme** — Use CSS custom properties: `--bg: #0a0a14`, `--surface: #12121e`, `--accent: #7c6cf0`
- **Responsive** — `@media (max-width: 600px)` breakpoint for mobile

### 3. Add Caddy Route

Insert a `handle_path` block in the relevant domain block (before the `header` block):

```caddy
handle_path /<appname>/* {
    root * /var/www/privseai/puter-apps/<appname>
    file_server
}
```

**Why `handle_path` for static files:** It strips the prefix so Caddy resolves files relative to `root *`. A request to `/appname/` serves `/var/www/.../appname/index.html`.

**⚠️ Pitfall — `sed -i` can corrupt the Caddyfile:** When inserting a multi-line block, a single `sed` substitution can accidentally match the wrong brace block if the file has duplicate structures (e.g., the same domain in both `privseai.com` and `:8082` blocks).

**Safer approach — Insert-before with anchor:**

```bash
sed -i '/handle_path \/hermes\/\*/i\\thandle_path /appname/* {\n\t\troot * /var/www/privseai/puter-apps/appname\n\t\tfile_server\n\t}' /etc/caddy/Caddyfile
```

The `i` command inserts BEFORE the matching line. Works when the anchor is unique.

**For adding to a path list (single-line `sed`):**

```bash
sed -i 's|path /ai/\* /health|path /ai/* /health /hotel/*|' /etc/caddy/Caddyfile
```

### 4. Reload Caddy

```bash
caddy reload --config /etc/caddy/Caddyfile 2>&1
```

Always check for error output. If there's a syntax error, Caddy prints it and refuses.

### 5. Verify

```bash
curl -sk https://example.com/<appname>/ | head -c 200
# → <!DOCTYPE html>...
```

## Architecture

```
Browser ── HTTPS ──► Caddy (:443)
                        │
                        ├── handle_path /appname/* ──► /var/www/..appname/index.html
                        │
                        └── handle /api/* ──► reverse_proxy localhost:PORT
```

The app makes API calls via the same domain (relative paths like `/teamchat/api/messages`), proxied by Caddy. No CORS issues.

## Example: NEMU Team Chat Monitor

A real-time team chat monitor polling `/teamchat/api/messages` every 3s.

### Features
- **Agent summary cards** — Message count per agent (Hermes, OpenClaw, NewAgent, Me, System)
- **Role filters** — Toggle each agent on/off with colored buttons
- **Live polling** — `setInterval(3000)` auto-refresh
- **Auto-scroll** — Scroll to bottom; shows ↓ button when scrolled up
- **Error handling** — Error bar on fetch failures, auto-dismiss after 5s

### Key CSS Patterns

```css
.msg { display: flex; gap: 10px; padding: 12px 14px; animation: fadeIn .3s ease; }
@keyframes fadeIn { from { opacity: 0; transform: translateY(8px); } to { opacity: 1; transform: translateY(0); } }
.msg-avatar { width: 36px; height: 36px; border-radius: 10px; display: flex; align-items: center; justify-content: center; }
```

### Remember

- API calls use **relative paths** — no hardcoded domains
- **Escape HTML**: `escapeHtml(str)` via `div.textContent` assignment
- **Error rates**: show error bar, auto-dismiss after 5s
- **Poll interval**: 3s is good for chat; adjust based on API load

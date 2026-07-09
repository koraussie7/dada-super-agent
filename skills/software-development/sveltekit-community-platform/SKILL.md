---
name: sveltekit-community-platform
description: |
  Build community/forum platforms with SvelteKit + SQLite (better-sqlite3).
  Covers the full stack: database schema for boards/posts/comments/users/auth,
  Svelte 5 runes-mode pitfalls (especially Tailwind CSS v4 class directives),
  damoang-style widget layout (hot posts tabs, board lists, groups/somoim sidebar),
  and Caddy reverse proxy deployment for Node.js SSR apps.
trigger:
  - "build a community site"
  - "forum with boards and posts"
  - "sveltekit forum"
  - "damoang style replica"
  - "korean community platform"
category: software-development
---

# SvelteKit Community Platform

Build a full-featured online community (forum/board system) with SvelteKit + SQLite backend, inspired by Korean community sites like damoang.net.

## Architecture

```
SvelteKit (SSR) → better-sqlite3 (SQLite) → Caddy reverse proxy
```

- **Frontend**: Svelte 5 runes mode + Tailwind CSS v4
- **Backend**: SvelteKit server routes (API endpoints)
- **Database**: SQLite via better-sqlite3 (WAL mode, foreign keys)
- **Auth**: Session-based (cookies, bcryptjs for passwords)
- **Deployment**: pm2 or systemd, behind Caddy reverse proxy

## Database Schema

### Core Tables

| Table | Purpose |
|-------|---------|
| `users` | Auth and profiles |
| `boards` | Board definitions (id, name, type, sort_order) |
| `posts` | Posts with board_id, title, content, user_id |
| `comments` | Comments on posts |
| `post_recommends` | User-post recommendation (like) tracking |
| `sessions` | Auth sessions |
| `gallery` | Gallery images |

### Board Types
- `board` — Standard discussion board (자유게시판, 공지사항, etc.)
- `gallery` — Image gallery board
- `group` — 소모임 (sub-community/club boards like 굴러간당, AI당)

### Key Indexes
```sql
CREATE INDEX idx_posts_board_id ON posts(board_id);
CREATE INDEX idx_posts_created_at ON posts(created_at DESC);
CREATE INDEX idx_posts_recommend ON posts(recommend_count DESC);
```

## ⚠️ CRITICAL: Svelte 5 Runes Mode Pitfalls

### DO NOT use `class:name` with CSS custom properties

**WRONG** (crashes at runtime with `ReferenceError: bg is not defined`):
```svelte
<button class:bg-(--color-primary)={active}>
```

In Svelte 5 runes mode, parentheses `()` are interpreted as JavaScript function calls, so `bg-(...)` is parsed as `bg(...)` → throws `ReferenceError: bg is not defined`.

**RIGHT** — use inline ternary in `class` attribute:
```svelte
<button class="px-2 py-1 {active ? 'bg-(--color-primary) text-white' : 'text-(--color-text-secondary) hover:bg-(--color-bg-hover)'}">
```

This applies to ALL `class:name` directives where `name` contains parentheses, hyphens, or special characters.

### Safe `class:name` patterns (only for simple CSS class names)
```svelte
<!-- These are OK — simple identifiers -->
<div class:active={isActive}>
<div class:hidden={!visible}>
```

### Other Svelte 5 Gotchas
- `$page.data?.user` in runes mode → use `($page.data as any)?.user || null`
- SSR `onMount` only runs in browser — don't put critical SSR data in onMount
- Use `$derived()` instead of `$:` reactive statements
- Use `$state()` instead of `let` for reactive variables

## Project Structure

```
src/
├── app.css              # Tailwind v4 + CSS custom properties theme
├── app.html             # Root HTML template
├── app.d.ts             # App types (Locals interface)
├── hooks.server.ts      # Session cookie middleware
├── lib/
│   ├── server/
│   │   ├── db.ts        # Database init, schema, queries
│   │   └── auth.ts      # Password hashing, session management
│   └── components/
│       ├── Header.svelte
│       └── Sidebar.svelte
├── routes/
│   ├── +layout.svelte   # Main layout (header + sidebar + footer)
│   ├── +layout.server.ts # Session data provider
│   ├── +page.svelte     # Homepage (hot posts, boards, gallery, groups)
│   ├── login/
│   ├── profile/
│   ├── search/
│   ├── gallery/
│   ├── board/
│   │   ├── [board]/     # Board list page
│   │   │   ├── write/   # Post creation
│   │   │   └── [id]/    # Post detail + comments
│   └── api/
│       ├── boards/
│       ├── posts/
│       │   ├── hot/
│       │   ├── free/
│       │   ├── notice/
│       │   ├── by-board/[boardId]/
│       │   └── [id]/
│       ├── comments/
│       ├── gallery/
│       ├── search/
│       ├── upload/
│       └── auth/
│           ├── login/
│           ├── register/
│           └── logout/
```

## Homepage Widget Layout (damoang-style)

Structure inspired by damoang.net's index page:

1. **Hot Posts Tab** — `1h` / `24h` / `week` / `month` tabs with ranked post list
2. **Notice Board** — Recent notices (left column)
3. **Free Board** — Recent free posts (right column)
4. **Gallery** — Image grid
5. **Board Links** — Grid of all boards
6. **Groups (소모임)** — Grid of all group boards

### Sidebar Widgets
1. **Notice** — Quick link to notice board
2. **Boards** — All board links
3. **Groups** — Group board links in 2-col grid
4. **Hot Posts** — Top 5 trending

## API Routes Pattern

```typescript
// lib/server/db.ts exports query functions
// Routes import and use them directly

// Example: GET /api/posts/hot?period=24h&limit=10
export async function GET({ url }) {
  const posts = getHotPosts(url.searchParams.get('period') || '24h', 10);
  return new Response(JSON.stringify({ posts }), {
    headers: { 'content-type': 'application/json' }
  });
}
```

## Caddy Reverse Proxy Configuration

```caddy
# SvelteKit SSR app behind Caddy (subdomain or main domain)
community.example.com {
    encode zstd gzip

    # Static uploads (served directly by Caddy, not proxied to Node)
    handle_path /uploads/* {
        root * /var/www/community/static/uploads
        file_server
    }

    # Proxy all other requests to the SvelteKit Node server
    handle {
        reverse_proxy 127.0.0.1:3002 {
            transport http {
                read_timeout 60s
                write_timeout 60s
            }
        }
    }
}
```

**Important**: Use a port NOT already used by Docker containers (common conflict: port 3000 is often taken).

## ⚠️ Multi-Framework Domain Routing

When your domain serves apps built with multiple frameworks (SvelteKit, Hugo, Next.js, etc.), Caddy route ordering is critical:

1. **Explicit `handle_path` blocks** take priority — define them for each framework's paths
2. **Most specific paths first** — e.g., `/uploads/*` before the generic `handle` block
3. **Separate `handle` blocks** per framework, not one catch-all

**Bad** (generic catch-all blocks routes from the SvelteKit app):
```caddy
handle_path /* {
    reverse_proxy ...nextjs...  # Catches everything
}
handle {
    reverse_proxy ...sveltekit...  # Never reached
}
```

**Good** (explicit path routing per framework):
```caddy
handle_path /app/* {
    root * /var/www/nextjs-app/public
    file_server
}
handle_path /uploads/* {
    root * /var/www/sveltekit/static/uploads
    file_server
}
handle {
    # SvelteKit handles all remaining routes
    reverse_proxy 127.0.0.1:3002
}
```

4. **When migrating away from SvelteKit** (e.g., replacing with Next.js), delete the old project files (`rm -rf /var/www/old-sveltekit-project`) and update or remove the old Caddy rules to prevent stale route conflicts.
5. **Test after every Caddy change**: `curl -s -o /dev/null -w '%{http_code}' http://localhost/<route-path>`

## Deployment

```bash
# Build
npm run build

# Run with pm2
PORT=3002 pm2 start build/index.js --name kbizhub-community

# Or save pm2 config
pm2 save
pm2 startup
```

## Analyzing Reference Sites

When analyzing a target site (like damoang.net) behind Cloudflare:

1. Use Googlebot user agent to bypass basic Cloudflare:
   ```bash
   curl -s -L -A "Googlebot/2.1 (+http://www.google.com/bot.html)" https://target.site/
   ```
2. Extract `__DATA__` scripts (JSON payloads containing board lists, posts, widget layout)
3. Identify the widget layout array → reproduce the homepage section ordering
4. Map board IDs and types → replicate in DB seeds

## Initial Admin User

After deployment, register via the UI at `/login`. To promote to admin:
```sql
UPDATE users SET role = 'admin' WHERE username = 'admin_username';
```

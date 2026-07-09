# Loops Vue SPA Navigation (TikTok-style Sidebar + Mobile Bottom Nav)

## Overview

Loops (PHP Laravel + Vue 3 SPA) has a TikTok-style navigation system:
- **Desktop:** 72px fixed left sidebar with icon + label nav items (Home, Explore, Following, Upload, Inbox, Search, 찍고팔고, Profile/Login)
- **Mobile:** Fixed bottom nav bar with 5-6 icon buttons (Home, Explore, Upload, 찍고팔고, Inbox, Profile/Login)

## Architecture

Unlike Mastodon (HAML + JS injector), Loops nav is entirely in **Vue SPA code**:

```
App.vue (root component)
  ├── Global sidebar (<aside>) — shown on all pages except /admin/*, /login, /register, /auth/*
  ├── Router view (<router-view>) — page content
  └── Mobile bottom nav (<nav>) — shown on mobile (<768px)
```

## Key File

**`/root/loops-fork/resources/js/App.vue`** — single source of truth for both desktop sidebar and mobile bottom nav.

## Nav Item Structure (Desktop Sidebar)

Each nav item in the `<aside>` section follows this pattern:

```html
<router-link to="/path" class="tiktok-nav-icon" :class="isActive('/path') ? 'text-white' : 'text-white/60'">
    <div class="flex flex-col items-center gap-0.5">
        <i class="text-2xl" :class="isActive('/path') ? 'bx bxs-icon' : 'bx bx-icon'"></i>
        <span class="text-[10px] font-medium">Label</span>
    </div>
</router-link>
```

For external links (not Vue routes), use `<a href="..." target="_blank">` instead of `<router-link>`:

```html
<a href="https://external-site.com" target="_blank" class="tiktok-nav-icon">
    <div class="flex flex-col items-center gap-0.5">
        <svg class="w-5 h-5 text-white" ...>icon path</svg>
        <span class="text-[10px] font-medium">라벨</span>
    </div>
</a>
```

## Nav Item Structure (Mobile Bottom Nav)

Each item in the mobile `<nav>` follows:

```html
<router-link to="/path" class="flex flex-col items-center justify-center flex-1 h-full transition-colors"
    :class="isActive('/path') ? 'text-white' : 'text-white/50'">
    <i class="text-2xl bx bxs-icon"></i>
</router-link>
```

For external links:

```html
<a href="https://external-site.com" target="_blank"
    class="flex flex-col items-center justify-center flex-1 h-full relative">
    <div class="w-10 h-10 rounded-full bg-gradient-to-br from-purple-500 to-pink-500 flex items-center justify-center shadow-lg">
        <svg class="w-5 h-5 text-white" ...>icon path</svg>
    </div>
</a>
```

## Icon Choices

- **Internal routes:** Use BoxIcons (`bx bx-*` / `bxs-*` families). Active state uses `bxs-` (solid), inactive uses `bx-` (outline).
- **External links:** Use inline SVG for custom icons (camera, shopping cart, etc.)

## Conditional Visibility

The sidebar/bottom nav is controlled by `showGlobalSidebar` computed in App.vue:

```javascript
const showGlobalSidebar = computed(() => {
    const path = route.path
    if (path.startsWith('/admin')) return false
    if (path.startsWith('/login') || path.startsWith('/register') || path.startsWith('/auth/')) return false
    if (path.startsWith('/password/')) return false
    return true
})
```

## Active Tab Detection

```javascript
const isActive = (path) => {
    if (path === '/') return route.path === '/'
    return route.path.startsWith(path)
}
```

## Build + Deploy Flow

### 1. Build the Vite frontend

```bash
cd /root/loops-fork
npm run build
# Output: public/build/assets/* + public/build/manifest.json
```

### 2. Ensure Docker volume mount exists

In `/root/dada-universe/services/loops/docker-compose.yml`, the `loops` service must have:

```yaml
volumes:
  - /root/loops-fork/public/build:/var/www/html/public/build
```

### 3. Restart the container

```bash
cd /root/dada-universe/services/loops
docker compose up -d loops
```

### Container lifecycle note

`docker compose restart` does NOT reload `.env` changes. For env changes, use `docker compose up -d <service>` (recreates container).

## Pitfalls

- **Build once, deploy twice** — After editing App.vue, you MUST rebuild (`npm run build`) AND restart the container. The volume mount only reflects what's in `public/build/` — stale builds show old nav.
- **Missing `@clappr/player` breaks build** — If `npm run build` fails with `Rollup failed to resolve import "@clappr/player"`, run `npm install @clappr/player@^0.9.0` first. This package is in `package.json` but may not be installed if `npm install` wasn't run fully.
- **Two sidebar problem** — The TikTokLayout.vue previously had its own sidebar. After moving the sidebar to App.vue, TikTokLayout was simplified to a pure wrapper (just background + slot). If you use TikTokLayout as a wrapper and App.vue also has a sidebar, the sidebar appears twice. Keep TikTokLayout as a minimal wrapper:

```vue
<template>
    <div class="tiktok-layout w-full h-full">
        <div class="w-full h-full"><slot /></div>
    </div>
</template>
<style scoped>
.tiktok-layout { width: 100%; height: 100%; background: #000; }
</style>
```

- **Docker image rebuild is unnecessary** — The `public/build/` directory is now volume-mounted. You only need to rebuild the Docker image if you change Laravel PHP code, not Vue frontend code.

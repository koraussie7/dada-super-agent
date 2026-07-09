# Loops Vite Circular Dependency Debugging

## Session: 2026-05-31

**Problem:** After fixing APP_URL and rebuilding frontend, the Vue app showed blank white page with JS error `"Class extends value undefined is not a constructor or null"`.

## Root Cause Analysis

### Architecture

Loops uses Laravel + Vite (v7) with Vue 3, where `vite.config.js` defines `manualChunks` in `rollupOptions.output` to split `node_modules` into named bundles:

- `vendor-vue` — Vue, Vue Router, Pinia, @vueuse
- `vendor-video` — video.js, @videojs, videojs-, mpd-parser, m3u8-parser, mux.js, aes-decrypter, @babel/runtime, global/window, global/document, mediabunny
- `vendor-data` — @tanstack, axios
- `vendor-meta` — @unhead, vue-i18n
- `vendor-charts` — echarts, zrender
- `vendor-media-tools` — vue-advanced-cropper, emoji-mart-vue-fast
- `vendor-editor` — @tiptap, prosemirror, md-editor-v3
- `vendor` — everything else

### The Circular Dependency

```
vendor-C1OWALer.js  ──imports──>  vendor-video-C0MTPwuA.js
       ^                                    │
       └───────────imports──────────────────┘
```

When ESM module loader evaluates these two chunks:

1. Starts loading `vendor` chunk
2. Encounters `import {g, c, r, n, U} from "./vendor-video-XXX.js"`
3. Starts loading `vendor-video` chunk
4. Encounters `import {nv} from "./vendor-C1OWALer.js"`
5. Since `vendor` chunk is still initializing, module system returns **partially initialized module**
6. Imported values from `vendor` are `undefined`
7. Classes extending these undefined values → `"Class extends value undefined"`

### Detection

```bash
# Check the first line of each vendor chunk for import statements
for f in public/build/assets/vendor-*.js; do
    import_line=$(head -1 "$f")
    if echo "$import_line" | grep -q "import.*vendor-"; then
        echo "❌ $f imports from another vendor chunk"
        echo "   $import_line" | head -c 200
    fi
done
```

### Fix Options

| Option | Complexity | Result | 
|--------|-----------|--------|
| **Merge all vendor chunks** (`vendor-all`) | Simple, 1 sed command | ~8MB single chunk (2.5MB gzip) |
| Remove only the conflicting chunk (e.g., `vendor-video`) | Medium | May still have other circular deps |
| Split differently to avoid cross-imports | Complex | Hard to guarantee no cycles |

**Recommended:** Merge ALL vendor chunks to `vendor-all` — guaranteed to eliminate all circular dependencies between vendor bundles.

### npm DevDependencies

Some Vite plugins (`unplugin-auto-import`, `unplugin-vue-components`) are in `devDependencies`. A standard `npm install` (without `--include=dev`) does NOT install them, causing `ERR_MODULE_NOT_FOUND` at build time.

```bash
# Fix — install devDependencies explicitly
npm install --include=dev
```

### Vite Build Verification

After rebuild, check that:
1. No `vendor-video-*.js` file exists (or whatever the conflicting chunk was)
2. The manifest at `public/build/manifest.json` references the new hashes
3. The HTML served by `@vite()` uses the correct asset URLs
4. Browser console shows no ESM errors

### Key Files

| File | Purpose |
|------|---------|
| `vite.config.js` | Vite build config with `manualChunks` |
| `public/build/manifest.json` | Asset hash map (read by Laravel Vite plugin) |
| `resources/js/app.js` | Vue app entry point |
| `resources/views/welcome.blade.php` | HTML template with `@vite()` directive |

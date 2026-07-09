# WordPress Blocksy Theme CSS Customization Notes

## Blocksy Header Structure

Blocksy renders the header as:
```html
<header id="header" class="ct-header" data-id="type-1">
```

The `data-header` attribute is on the `<body>` tag, NOT on the header element:
```html
<body data-header="type-1" ...>
```

This means:
- `body.home #header` ✅ works to hide the header
- `body.home header.ct-header` ✅ works
- `body.home [data-header]` ❌ does NOT match the header (matches body instead)

## Hiding Blocksy Header/Footer on Front Page (CSS)

```css
body.home #header,
body.home header.ct-header {
    display: none !important;
}
body.home #main-container {
    padding-top: 0 !important;
    margin-top: 0 !important;
}
body.home footer.ct-footer,
body.home .ct-footer {
    display: none !important;
}
```

## Blocksy Theme Options (via CSS Variables)

Blocksy uses CSS custom properties for theme options. Key variables:
- `--theme-palette-color-1` through `--theme-palette-color-8` — color palette
- `--header-height` — header height
- `--theme-container-width` — container max-width
- `--theme-font-family` — base font

## Custom CSS Location

For Blocksy, custom CSS can be added via:
1. **WordPress Customizer** → Additional CSS (stored in `theme_mods_blocksy` DB option)
2. **mu-plugin** (Add action to `wp_head` with priority 999)
3. **Child theme** `style.css`

## WordPress mu-plugin Permission Pitfall

Files in `wp-content/mu-plugins/` MUST have correct permissions:
```bash
chown www-data:www-data wp-content/mu-plugins/*.php
chmod 644 wp-content/mu-plugins/*.php
```

Without this, WordPress silently fails to load the plugin (logs: `Permission denied` in PHP error log). The plugin appears as "must-use" status in CLI but no code executes.

## HTML Content in WordPress Page Builder

When setting post content via `wp post update` or REST API, use straight quotes (`"`) not smart/curly quotes (`"` `"`). Smart quotes in HTML attributes break the DOM structure.

## Blocksy vs Kadence Theme Switching

- `wp theme activate kadence --allow-root` to switch themes
- Each theme has its own `theme_mods_{slug}` DB option
- Activating a new theme preserves existing page/post content but changes templates drastically

---
name: gnuboard-nariya-theme
description: Install, configure, and theme GNUBOARD5 (그누보드5) with Nariya builder on Ubuntu/PHP servers for Korean web communities. Covers damoang (다모앙) theme setup, compatibility fixes, and troubleshooting.
tags: [gnuboard, nariya, damoang, php, korean-cms, community-forum]
---

# GNUBOARD5 + Nariya + Theme Setup

Set up Korean community forum sites using GNUBOARD5 (그누보드5) with the Nariya (나리야) builder framework and custom themes like damoang (다모앙).

## Prerequisites

- Ubuntu server with nginx, PHP 8.1+, MariaDB/MySQL
- MySQL database and user already created
- Domain configured with SSL (Let's Encrypt)

## Core Components

| Component | Purpose | Source |
|-----------|---------|--------|
| **GNUBOARD5** | Korean CMS/forum engine | https://sir.kr |
| **Nariya Builder** | Theme/layout framework | https://amina.co.kr/nariya |
| **BS4 Basic Pack** | Bootstrap 4 base skin pack | https://amina.co.kr/nariya/bs4_pds |
| **Damoang Theme** | Clien-style community theme | https://github.com/damoang/theme |

## Installation Workflow

### 1. GNUBOARD5 Core

```bash
cd /var/www/<site>/public_html

# Download stable version 5.5.16
wget https://sir.kr/g5_pds/7170 -O gnuboard5.5.16.tar.gz
tar -xzf gnuboard5.5.16.tar.gz

# Create data directory with write permissions
mkdir data
chmod 707 data
```

Browse to the site URL and run the GNUBOARD5 installer (license agreement → DB credentials → admin account).

### 2. Nariya Core

Download NB-1.2.17 from https://amina.co.kr/nariya/download and extract. Overwrite these directories into the GNUBOARD5 root:

```
bbs/
extend/
nariya/
```

### 3. BS4 Basic Theme & Skin Pack

Download G55-BS4-Basic-Pack.zip and extract into the GNUBOARD5 root. This provides:
- `theme/BS4-Basic/` — base theme
- Skin directories for boards, members, etc.

### 4. Damoang Theme

```bash
cd /var/www/<site>/public_html/theme
git clone https://github.com/damoang/theme.git damoang
```

### 5. Admin Configuration

1. Login as admin → go to 관리자페이지 (admin page)
2. 환경설정 → 테마설정 → select "Nariya-Marigold 0.1a" (the damoang theme)
3. 나리야 빌더 → 나리야 설정 → click "나리야 설치하기"
4. 환경설정 → 기본환경설정 → set skins to **(테마) basic** (PC) and **PC-Skin** (mobile)
5. Short URL: 환경설정 → 기본환경설정 → 짧은주소 → enable (select numeric)

## Common Compatibility Fixes

### Issue: `Undefined constant "IS_YC"` in theme files

**Root cause:** `extend/_nariya.php` has a guard `if (!defined('NA_SHOP_FILE') && ...)` that prevents Nariya core from loading when no shop module (영카트/YC) is installed.

**Fix:** Patch `extend/_nariya.php` to load Nariya unconditionally for community-only sites:

```php
if (!defined('NA_URL')) {
    include_once(G5_PATH.'/nariya/nariya.php');
    if(!defined('IS_YC')) {
        define('IS_YC', false);
    }
}
```

### Issue: `Too few arguments to function na_menu()` / `na_menu()` called with 0 args

**Root cause:** The damoang theme calls `na_menu()` with no arguments (newer Nariya style), but the installed Nariya's `na_menu($id, $mid, $dm='')` requires 2 args.

**Fix:** Make `$id` and `$mid` optional with defaults in `nariya/lib/theme.lib.php`:

```php
function na_menu($id='bbs', $mid='', $dm='') {
    if(!$mid && isset($GLOBALS['pset']['mid'])) $mid = $GLOBALS['pset']['mid'];
    if(!$mid) $mid = 'menu_basic';
```

### Issue: `Undefined variable $page_id` in layout files

**Root cause:** The damoang theme's `layout/basic/head.sub.php` uses `$page_id` to determine 1-column vs 2-column layout, but this variable isn't set for non-board pages.

**Fix:** Define `$page_id` early in the layout file:

```php
if(!isset($page_id)) $page_id = '';
```

### Issue: Missing layout config (`layout_pc`, `layout_mo`)

**Root cause:** The damoang theme's `head.sub.php` reads `$nariya['layout_pc']` but the Nariya config file (`data/nariya/nariya.php`) doesn't have this key.

**Fix:** Add layout defaults to the Nariya config:

```php
$data['layout_pc'] = 'basic';
$data['layout_mo'] = 'basic';
$data['noti'] = 'basic';
```

### Issue: Warning flooding → "upstream sent too big header" 502

**Root cause:** PHP warnings flood the response buffer, causing nginx to reject oversized headers.

**Fix:** Suppress warnings early in the extend file:

```php
error_reporting(E_ALL & ~E_WARNING & ~E_NOTICE & ~E_DEPRECATED);
```

## Nginx Configuration

```nginx
server {
    server_name example.com www.example.com;

    root /var/www/example/public_html;
    index index.php index.html index.htm;

    location / {
        try_files $uri $uri/ /index.php?$query_string;
    }

    location ~ \.php$ {
        include snippets/fastcgi-php.conf;
        fastcgi_pass unix:/run/php/php8.1-fpm.sock;
    }

    # Assets: cache for 7 days
    location ~* \.(js|css|png|jpg|jpeg|gif|ico|svg|webp)$ {
        expires 7d;
        access_log off;
    }

    # Deny access to hidden files
    location ~ /\.(?!well-known).* {
        deny all;
    }

    listen 443 ssl;
    ssl_certificate /etc/letsencrypt/live/example.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/example.com/privkey.pem;
}
```

## Theme File Structure

```
theme/damoang/
├── _common.php          # Theme bootstrap / core loader
├── _index.php           # Index/entry point override
├── index.php            # Main index
├── head.php             # Page header (includes head.sub.php + layout)
├── head.sub.php         # Page metadata, CSS/JS, layout config
├── tail.php             # Page footer
├── tail.sub.php         # Footer scripts
├── theme.config.php     # Theme configuration (skins, device, Nariya mode)
├── css/                 # Theme CSS
├── js/                  # Theme JavaScript
├── img/                 # Theme images
├── layout/basic/        # Layout components (head, tail, sidebar, menus)
│   ├── head.php
│   ├── head.sub.php
│   ├── tail.php
│   ├── inc.menu.php     # Menu structure definition
│   ├── component/       # Reusable components (menu, sidebar, search, etc.)
│   └── js/
├── skin/                # Skins for boards, members, search, etc.
│   ├── board/
│   ├── member/
│   ├── connect/
│   ├── content/
│   ├── faq/
│   ├── new/
│   ├── search/
│   └── social/
├── mobile/              # Mobile-specific theme files
├── page/                # Custom page templates
└── shop/                # Shopping module (영카트)
```

## Verification

```bash
# Check theme is active in DB
mysql -u user -p dbname -e "SELECT cf_theme FROM g5_config"

# Test page loads locally (bypass Cloudflare)
curl -sk --resolve example.com:443:127.0.0.1 https://example.com/ | head -20

# Check for PHP errors
tail -20 /var/log/nginx/error.log

# Verify page size (should be 50KB+ for a full page with content)
curl -sk --resolve example.com:443:127.0.0.1 https://example.com/ | wc -c
```

## References

- `references/fix-nariya-compatibility.md` — Detailed error transcripts and fix patterns for Nariya/damoang theme integration

## Pitfalls

- **데이터(data) directory permissions:** Must be writable by www-data (chmod 707). Without this, GNUBOARD5 installer will fail silently.
- **Nariya loading guard:** The `extend/_nariya.php` file has a `NA_SHOP_FILE` guard that silently prevents Nariya from loading on community-only sites (no 영카트). Always patch this.
- **Theme name in admin:** The damoang theme displays as "Nariya-Marigold 0.1a" in the admin theme selector, not "damoang".
- **Skin settings must match:** Admin → 환경설정 → 기본환경설정 must set ALL skins to **(테마) basic** (PC) / **PC-Skin** (mobile). Login page skin must NOT be set to theme/basic — use 'basic' instead (or you'll get stuck without login form).
- **na_menu version mismatch:** The damoang theme calls `na_menu()` with 0 args (newer Nariya API). The installed Nariya requires 2 args. Patch the function signature.
- **PHP warning flood:** Many undefined variables in the damoang theme are just warnings, but they accumulate and can cause nginx 502 "upstream sent too big header". Suppress them.
- **Backup before theme switch:** Always backup `data/nariya/nariya.php` and DB before switching themes. The old theme config may have skin settings that differ from the new theme's expectations.
- **Short URL / rewrite:** If short URLs aren't configured, all board URLs use `?bo_table=name` format. The damoang theme has keyboard shortcuts that expect clean URLs.

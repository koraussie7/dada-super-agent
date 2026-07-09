---
name: php-community-site
description: Deploy and customize PHP-based Korean community/bulletin board sites (GNUBOARD5 + Nariya builder + custom themes like Damoang). Covers installation, Nginx/PHP configuration, theme compatibility fixes, and menu customization.
---

# PHP Community Site Deployment (GNUBOARD5 + Nariya)

Deploy Korean PHP community sites using GNUBOARD5 (그누보드5), Nariya builder (나리야), and custom themes (e.g., Damoang/다모앙).

## Prerequisites

- Ubuntu/Debian server with **Nginx**, **PHP 8.x**, **MariaDB/MySQL**
- Domain with SSL (Let's Encrypt)
- SSH access to the server

## Quick Install

```bash
# 1. Download & extract GNUBOARD5
wget https://sir.kr/g5_pds/7170 -O gnuboard5.tar.gz
tar xzf gnuboard5.tar.gz -C /var/www/<domain>/public_html/

# 2. Create data directory
mkdir /var/www/<domain>/public_html/data
chmod 707 /var/www/<domain>/public_html/data

# 3. Install Nariya core (NB-1.2.17+)
# Download from https://amina.co.kr/nariya/download
# Overwrite: bbs/, extend/, nariya/ folders

# 4. Install BS4-Basic theme & skin pack
# Download from https://amina.co.kr/nariya/bs4_pds/

# 5. (Optional) Install 신 Nariya test version
# Download Nariya-0.1.zip from amina.co.kr
# Overwrite nariya/ folder

# 6. Install custom theme (e.g., Damoang)
cd /var/www/<domain>/public_html/theme/
git clone https://github.com/damoang/theme.git damoang

# 7. Access domain in browser → follow GNUBOARD5 installer
# 8. Login as admin → Themes → Select damoang (listed as "Nariya-Marigold 0.1a")
# OR switch theme directly via DB:
mysql -u <user> -p <db> -e "UPDATE g5_config SET cf_theme = 'damoang' WHERE cf_theme = 'BS4-Basic'"
```

## Nginx Configuration

```nginx
server {
    server_name example.com www.example.com;
    root /var/www/example.com/public_html;
    index index.php index.html;

    location / {
        try_files $uri $uri/ /index.php?$query_string;
    }

    location ~ \.php$ {
        include snippets/fastcgi-php.conf;
        fastcgi_pass unix:/run/php/php8.1-fpm.sock;
    }

    location ~* \.(js|css|png|jpg|jpeg|gif|ico|svg|webp)$ {
        expires 7d;
        access_log off;
    }

    listen 443 ssl;
    ssl_certificate /etc/letsencrypt/live/example.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/example.com/privkey.pem;
}
```

## Common Compatibility Issues & Fixes

### 1. `IS_YC` undefined error
**Symptom:** `PHP Fatal error: Undefined constant "IS_YC"` in theme head files
**Root cause:** `extend/_nariya.php` requires `NA_SHOP_FILE` to be defined (for 영카트 shop), but community-only sites don't have it.
**Fix:** Modify `extend/_nariya.php` to load Nariya core unconditionally for community sites:

```php
if (!defined('NA_URL')) {
    include_once(G5_PATH.'/nariya/nariya.php');
    if(!defined('IS_YC')) {
        define('IS_YC', false);
    }
}
```

### 2. `na_menu()` called with no arguments
**Symptom:** `ArgumentCountError: Too few arguments to function na_menu()`
**Root cause:** Damoang theme calls `na_menu()` with 0 args, but installed Nariya's `na_menu($id, $mid, $dm='')` requires 2.
**Fix:** Update function signature in `nariya/lib/theme.lib.php`:

```php
function na_menu($id='bbs', $mid='', $dm='') {
    if(!$mid && isset($GLOBALS['pset']['mid'])) $mid = $GLOBALS['pset']['mid'];
    if(!$mid) $mid = 'menu_basic';
```

### 3. `layout_pc` / `layout_mo` missing in Nariya config
**Symptom:** `Undefined array key "layout_pc"` warnings
**Root cause:** Nariya config file `data/nariya/nariya.php` missing layout settings.
**Fix:** Add to config array:

```php
'layout_pc' => 'basic',
'layout_mo' => 'basic',
```

### 4. `$page_id` undefined
**Symptom:** `Undefined variable $page_id` in layout files
**Root cause:** Damoang theme's `layout/basic/head.sub.php` references `$page_id` before it's set.
**Fix:** Add at the top of `layout/basic/head.sub.php`:

```php
if(!isset($page_id)) $page_id = '';
```

### 5. Suppress warnings during setup
Add at the top of `extend/_nariya.php` during development:

```php
error_reporting(E_ALL & ~E_WARNING & ~E_NOTICE & ~E_DEPRECATED);
```

## Menu Customization

Edit `theme/<your-theme>/layout/basic/inc.menu.php` to match the site's actual boards.

**Get current boards:**
```sql
SELECT bo_table, bo_subject FROM g5_board ORDER BY bo_order;
```

**Get current groups:**
```sql
SELECT gr_id, gr_subject FROM g5_group;
```

**Menu structure format:**
```php
return [
    [
        'title' => '카테고리명',
        'items' => [
            '게시판이름' => [
                'url' => G5_BBS_URL . '/board.php?bo_table=<bo_table>',
                'icon' => 'bi-chat-dots',
            ],
        ]
    ],
];
```

## Keyboard Shortcuts

Damoang theme has keyboard shortcuts (KeyA-KeyZ) defined in:
- `theme/damoang/layout/basic/head.sub.php`
- `theme/damoang/layout/basic/_head.sub.php`

Remove or customize them for the target site — default shortcuts point to damoang.net URLs.

## Verify Installation

```bash
# Check page loads
curl -sk --resolve <domain>:443:127.0.0.1 https://<domain>/ | head -20

# Check mobile view
curl -sk -H 'User-Agent: Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X)' \
  --resolve <domain>:443:127.0.0.1 https://<domain>/ | wc -c

# Check error logs
tail -5 /var/log/nginx/error.log
tail -5 /var/log/php8.x-fpm.log

# Check PHP syntax
php -l /path/to/file.php
```

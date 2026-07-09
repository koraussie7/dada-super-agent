# Nariya/Damoang Theme Compatibility Fixes

## Error Trail from Session (May 2026)

### Issue Chain

Switching a production GNUBOARD5 site from BS4-Basic theme to damoang theme triggered three errors in sequence:

1. `Undefined constant "IS_YC"` → Page outputs `<body>` with no content
2. `Too few arguments to function na_menu()` → 502 Bad Gateway after fix #1
3. `Undefined variable $page_id` → "upstream sent too big header" → 502

Plus: `Undefined array key "layout_pc"` warning cascading to blank body.

### Root Cause Map

```
extend/_nariya.php guard
  └─ if (!defined('NA_SHOP_FILE') && NA_SHOP_FILE)
       └─ NA_SHOP_FILE not defined on community-only sites
            └─ nariya/nariya.php NEVER loaded
                 └─ IS_YC, NA_URL, na_menu(), nariya config all undefined
```

### One-Shot Fix

For a community-only site (no 영카트/YC shop), patch these files:

**1. `extend/_nariya.php`** — Remove NA_SHOP_FILE guard:
```php
if (!defined('NA_URL')) {
    include_once(G5_PATH.'/nariya/nariya.php');
    if(!defined('IS_YC')) {
        define('IS_YC', false);
    }
}
```

**2. `nariya/lib/theme.lib.php`** — Make na_menu() params optional:
```php
function na_menu($id='bbs', $mid='', $dm='') {
```

**3. `theme/damoang/layout/basic/head.sub.php`** — Define $page_id early:
```php
if(!isset($page_id)) $page_id = '';
```

**4. `data/nariya/nariya.php`** — Add layout keys:
```php
'layout_pc' => 'basic',
'layout_mo' => 'basic',
```

**5. `extend/_nariya.php`** — Suppress warnings:
```php
error_reporting(E_ALL & ~E_WARNING & ~E_NOTICE & ~E_DEPRECATED);
```

### Skin Setting Reference

After theme switch, reset ALL skins in Admin → 환경설정 → 기본환경설정:

| Setting | PC | Mobile |
|---------|----|--------|
| 최근게시물 스킨 | (테마) basic | PC-Skin |
| 검색 스킨 | (테마) basic | PC-Skin |
| 접속자 스킨 | (테마) basic | PC-Skin |
| FAQ 스킨 | (테마) basic | PC-Skin |
| 회원 스킨 | (테마) basic | PC-Skin |
| 게시판 스킨 | (테마) basic | PC-Skin |
| 1:1문의 | (테마) basic | basic |
| 내용관리 | (테마) basic | basic |

**CRITICAL:** 회원 스킨 (member skin) must be set to `basic` (NOT `(테마) basic`) for the login page to render. If set to `(테마) basic`, and the user logs out, the login form won't render and admin access is lost. Recovery: update `g5_config.cf_member_skin` and `cf_mobile_member_skin` to `basic` via MySQL.

### DB Recovery Query

If locked out of admin after theme switch:
```sql
UPDATE g5_config SET
  cf_member_skin = 'basic',
  cf_mobile_member_skin = 'basic',
  cf_new_skin = 'basic',
  cf_search_skin = 'basic',
  cf_connect_skin = 'basic',
  cf_faq_skin = 'basic'
WHERE cf_id = 1;
```

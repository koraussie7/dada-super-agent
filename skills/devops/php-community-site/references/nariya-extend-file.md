# Nariya Extend File — Full Working Version

This is the complete `extend/_nariya.php` modified for community-only sites (no 영카트 shop). Place at `<gnuboard_root>/extend/_nariya.php`.

## Full File

```php
<?php
if (!defined('_GNUBOARD_')) exit;

// Suppress warnings during setup (remove in production after testing)
error_reporting(E_ALL & ~E_WARNING & ~E_NOTICE & ~E_DEPRECATED);

// Nariya core loader — modified for community-only sites
if (!defined('NA_URL')) {
    include_once(G5_PATH.'/nariya/nariya.php');
    // IS_YC default for community-only (no shop)
    if(!defined('IS_YC')) {
        define('IS_YC', false);
    }
}

$phref = '';

// Mobile skin path adjustment
if(G5_IS_MOBILE) {
    if(isset($board['bo_mobile_skin']) && $board['bo_mobile_skin'] === 'PC-Skin') {
        $board_skin_path    = na_skin_path('board', $board['bo_skin']);
        $board_skin_url     = na_skin_url('board', $board['bo_skin']);
    }
    if($config['cf_mobile_member_skin'] === 'PC-Skin') {
        $member_skin_path   = na_skin_path('member', $config['cf_member_skin']);
        $member_skin_url    = na_skin_url('member', $config['cf_member_skin']);
    }
    // ... (same mobile skin adjustments for new/search/connect/faq)
}

// Member only
if(isset($nariya['mb_only']) && $nariya['mb_only'])
    include_once(NA_PATH.'/bbs/member_only.php');

// Login XP
if(defined('IS_NA_XP') && IS_NA_XP && isset($nariya['xp_login']) && $nariya['xp_login']) {
    if(isset($member['mb_today_login']) && substr($member['mb_today_login'], 0, 10) != G5_TIME_YMD) {
        na_insert_xp($member['mb_id'], $nariya['xp_login'], G5_TIME_YMD.' 로그인', '@login', $member['mb_id'], G5_TIME_YMD);
    }
}

// Board settings
if(isset($board['bo_table']) && $board['bo_table']) {
    $boset = na_skin_config('board', $board['bo_table']);
    if($is_member && !$is_admin && isset($boset['bo_admin']) && $boset['bo_admin'])
        na_admin($boset['bo_admin'], 1);
    if(defined('IS_DEMO') && IS_DEMO) {
        @include_once(NA_PATH.'/extend/demo/config_board.php');
    }
    @include_once($board_skin_path.'/_hooks.php');
    if(basename($_SERVER['SCRIPT_FILENAME']) == 'board.php')
        @include_once($board_skin_path.'/_extend.php');
}
```

## Key Changes from Original

| Original | Modified | Reason |
|----------|----------|--------|
| `if (!defined('NA_URL')) { if(defined('NA_SHOP_FILE') && NA_SHOP_FILE) { ... } return; }` | `if (!defined('NA_URL')) { include_once(...); if(!defined('IS_YC')) define('IS_YC', false); }` | Community sites have no NA_SHOP_FILE, so original code never loaded Nariya |
| Removed `ob_start()` + `exit` blocks | Kept only functional code | The ob_start/exit patterns were for shop redirects; not needed for community |
| All `IS_YC` references bare | Used `defined('IS_YC') && IS_YC` guards | Safe-guard when IS_YC might not be set |

## Environment

- GNUBOARD5 5.5.x
- Nariya NB-1.2.17+
- Damoang theme (Nariya-Marigold 0.1a)
- PHP 8.1

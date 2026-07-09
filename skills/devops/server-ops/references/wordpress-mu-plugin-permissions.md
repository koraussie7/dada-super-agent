# WordPress mu-plugin Permission Pitfall

## Symptom

Custom CSS/functionality added via `wp_head` or `wp_enqueue_scripts` in an mu-plugin doesn't appear on the page. No visible error — the plugin simply isn't executed.

## Root Cause

The `write_file` tool creates files as `root:root` with `600` permissions. WordPress (running as `www-data`) cannot read the file. The error log shows:

```
PHP Warning:  include_once(.../wp-content/mu-plugins/kstore-miraon-theme.php):
  Failed to open stream: Permission denied in /var/www/html/wp-settings.php on line 500
```

Check: `tail -f /var/www/html/wp-content/debug.log`

## Fix

```bash
chown www-data:www-data wp-content/mu-plugins/*.php
chmod 644 wp-content/mu-plugins/*.php
```

## Prevention

After every `write_file` call that creates an mu-plugin or any PHP file in the WordPress tree, always run:

```bash
find wp-content/mu-plugins/ -name '*.php' -exec chown www-data:www-data {} \; -exec chmod 644 {} \;
```

## LiteSpeed Cache Interaction

LiteSpeed Cache may combine/minify inline CSS from `wp_head()`. If the CSS loads correctly after permission fix but still doesn't appear:

1. Flush LiteSpeed Cache: `wp litespeed-purge all --allow-root`
2. Check with `curl -s https://site.com/ | grep "SELECTOR"`
3. If still missing, LiteSpeed's CSS combine may be stripping it — disable CSS combine during development

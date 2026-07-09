# Caddy + Mastodon Route Conflict Resolution

## The Problem

When a Mastodon instance and custom web apps share the same domain, Caddy's `handle` block ordering determines which service receives each request. Mastodon's catch-all `handle { reverse_proxy :3000 }` placed **before** your app's route intercepts all traffic and returns 404.

## Diagnosis

```bash
# Check if it's a Caddy routing issue
curl -sI https://example.com/myapp/
# HTTP/2 404
# server: Caddy
# content-type: text/html (Mastodon's 404 page = "찾으려는 페이지가 존재하지 않습니다")

# Compare with backend direct access
curl -s http://127.0.0.1:PORT/myapp/ | head -5
# Returns proper content → confirms Caddy routing issue
```

## Fix

Move the specific route `handle` block ABOVE the Mastodon catch-all:

```caddyfile
# ✅ CORRECT: App routes BEFORE Mastodon catch-all

handle /danang/* {
    reverse_proxy 127.0.0.1:8771
    encode gzip zstd
}

# ── Mastodon (Catch-all) ──
handle {
    reverse_proxy http://127.0.0.1:3000
}
```

```caddyfile
# ❌ WRONG: Mastodon catch-all BEFORE app routes

# ── Mastodon (Catch-all) ──
handle {
    reverse_proxy http://127.0.0.1:3000
}

handle /danang/* {         # ← NEVER REACHED
    reverse_proxy 127.0.0.1:8771
}
```

## How to Find the Correct Position

```bash
# Show all handle blocks in order
grep -n "handle\b" /etc/caddy/Caddyfile | head -30
```

Look for the line number of the Mastodon catch-all:
```
165:handle {              # ← Mastodon catch-all
    reverse_proxy http://127.0.0.1:3000
```

Any `handle` block defined **after** line 165 will never be reached for requests that match Mastodon.

## Verification After Fix

```bash
# Check Caddy config syntax
caddy validate --config /etc/caddy/Caddyfile

# Reload
caddy reload --config /etc/caddy/Caddyfile

# Test
curl -s https://example.com/myapp/ | head -5
# Should return your app's content, not Mastodon 404
```

## Full Caddy Route Ordering Rules

1. `handle` blocks are evaluated **top-to-bottom**
2. The **first matching** `handle` wins
3. Path-matched blocks (`handle /path/*`) match before catch-alls (`handle {}`)
4. BUT if a catch-all appears BEFORE a path-matched block, the catch-all wins
5. `handle_path` follows the same ordering rules as `handle`
6. Named matchers (`@matcher`) within `handle` are evaluated separately

## Background

The Mastodon frontend (Ruby on Rails Puma on port 3000) handles all its own routing internally. When Caddy passes a request to Mastodon, Mastodon returns its own 404 page if it doesn't recognize the path. This is distinct from a Caddy 404 — the response body says "찾으려는 페이지가 존재하지 않습니다" (Mastodon's Korean 404 text).

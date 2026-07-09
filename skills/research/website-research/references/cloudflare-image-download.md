# Downloading Images Behind Cloudflare Protection

## Problem

Cloudflare-protected image hosts (e.g., `i.aagag.com`, `i.imgur.com` behind CF) return:
- `000` status + connection timeout on direct curl
- `403 Forbidden` when queried without proper headers
- DNS resolves but TCP handshake fails or stalls at 10s+

This happens because Cloudflare's bot protection checks for a valid **Referer** header matching the originating site.

## Fix: Add Referer Header

```bash
# Without Referer → timeout / 403
curl -s -o image.jpg "https://i.example.com/o/image.jpg"
# → 000 / timeout after 10s

# With correct Referer → works
curl -s -o image.jpg \
  -H "Referer: https://example.com/" \
  "https://i.example.com/o/image.jpg"
# → 200 OK
```

## Python (subprocess) Example

```python
result = subprocess.run(
    ["curl", "-s", "-o", local_path, 
     "-H", "Referer: https://source-site.com/",
     img_url],
    capture_output=True, timeout=20
)
```

## Why This Works

Cloudflare's hotlink protection checks the `Referer` header. When a browser loads an image from `i.example.com`, it sends `Referer: https://example.com/page`. Without this header, Cloudflare treats the request as a direct hotlink or bot and blocks it.

## Diagnostic Flow

```
1. Check DNS:         host i.example.com       → resolves? ✓
2. Test homepage:     curl -s example.com       → 200? ✓
3. Test image direct: curl -s i.example.com/o/img.jpg → 000/403? → Referer needed
4. Test with referer: curl -s -H "Referer: https://example.com/" i.example.com/o/img.jpg → 200? ✓
```

## Pitfalls

- **Referer domain must match the site hosting the page**, not the image CDN. If the image is on `i.aagag.com` and shown on `aagag.com`, use `https://aagag.com/`.
- **Timeout increase**: Cloudflare may add intentional delay before responding. Use `--connect-timeout 5` and `--max-time 20` to balance reliability vs. speed.
- **User-Agent also matters**: Some CF configs check both Referer AND User-Agent. Add `-H "User-Agent: Mozilla/5.0 ..."` if Referer alone isn't enough.
- **Session cookies**: If the image requires login, you may also need `-b` or `--cookie` with session cookies from an authenticated browser session.
- **Signed URLs**: Some CF-protected image hosts also use time-limited signed URLs. The Referer fix won't help if the URL itself has expired.

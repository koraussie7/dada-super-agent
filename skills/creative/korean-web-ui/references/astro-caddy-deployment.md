# Astro + Caddy Deployment (privseai.com)

## Caddyfile Pattern for Astro Static Sites

Serving an Astro-built static site under a subpath on an existing domain:

```caddy
privseai.com {
    # Redirect for clean URLs
    redir /payment /payment/ 308
    
    # Serve Astro static build
    handle /payment/* {
        root * /var/www/privseai/astro-payment
        file_server
    }
    
    # Astro's built CSS/JS assets (hashed filenames under _astro/)
    handle /_astro/* {
        root * /var/www/privseai/astro-payment
        file_server
    }
    
    # Security headers
    header {
        Strict-Transport-Security "max-age=31536000; includeSubDomains"
        X-Content-Type-Options "nosniff"
        X-Frame-Options "DENY"
    }
    
    encode gzip zstd
}
```

## Build & Deploy Command

```bash
cd /root/dada-platform
npx astro build
cp -r /root/dada-platform/dist/* /var/www/privseai/astro-payment/
```

Note: `dist/*` (with asterisk) copies the contents, not the `dist/` directory itself.

## Troubleshooting

- **"Design is the same after update"** → The old build files were still at the Caddy serving path. Always run the `cp -r` step after building. A browser hard refresh (Ctrl+Shift+R) may also be needed.
- **CSS not loading** → Check that `/_astro/*` route is configured in Caddy to serve from the same directory.
- **Caddy not proxying** → The current setup uses `file_server` (not reverse proxy). Dev server on port 4321 is only for local development; production goes through static files.

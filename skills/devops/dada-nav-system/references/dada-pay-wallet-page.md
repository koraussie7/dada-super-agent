# DADA Pay Wallet Page (pay.privseai.com)

Created June 3, 2026 as a minimal wallet interface for the 송금 tab.

## Files

| File | Purpose |
|------|---------|
| `/var/www/pay/index.html` | Wallet web page (static HTML+JS) |
| `/etc/caddy/Caddyfile` | Caddy config: serve HTML + proxy `/api/*` |

## Caddy Config

```
pay.privseai.com {
    tls admin@privseai.com
    handle_path /api/* {
        reverse_proxy localhost:8000
    }
    handle {
        root * /var/www/pay
        file_server
    }
}
```

## API Endpoints Used

| Endpoint | Method | Purpose |
|----------|--------|---------|
| `/api/wallet/info` | POST | Get wallet info + address |
| `/api/wallet/balance` | POST | Get wallet balance |
| `/api/wallet/send` | POST | Send payment |
| `/api/payment/history` | POST | Get transaction history |

All use `{"vault": "dada-agent"}` as the body.

## Background

The 송금 tab was initially removed because pay.privseai.com had no Caddy entry (525 error). When the user said "안돼", the tab was restored and a minimal wallet page was created to give it a working backend. For a full payment UI, build the Flutter app at `/root/dada-payment-ui/`.

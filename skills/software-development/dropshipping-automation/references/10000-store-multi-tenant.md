# 10,000-Store Multi-Tenant Architecture (2026-05-19 Vision)

## One Codebase, Infinite Stores

```sql
INSERT INTO stores (domain, niche, theme, currency) 
VALUES ('store9999.mysystem.com', 'yoga', 'minimal', 'USD');
-- 5 seconds later: new store live!
```

## Base Architecture

```
                    🌐 Caddy Reverse Proxy
               *.mysystem.com → Auto SSL
                         │
               Next.js Multi-Tenant App
               (single deployment, N stores)
                         │
               ┌─────────┴─────────┐
               │  Shared DB        │
               │  (PostgreSQL)     │
               │                   │
               │ stores table      │
               │ products table    │
               │ orders table      │
               │ (all shared)      │
               └───────────────────┘
                         │
                  Openship (Order Router)
                         │
              ┌──────────┼──────────┐
         AliExpress   Spocket/CJ   Printful
```

## Key Design Decisions

| Decision | Why |
|----------|-----|
| Single Next.js codebase | All stores share the same code, differentiated by `niche` |
| Shared product DB with `WHERE niche='...'` filter | No product duplication — 1 product record serves N stores |
| Wildcard SSL (Caddy) | Auto-TLS for all 10,000 domains automatically |
| Single deployment | Updates/deploys once, all stores benefit |

## Store Creation Automation

1. Pick a niche (AI trend analysis or manual)
2. `INSERT INTO stores` — domain, theme, currency
3. Caddy detects new domain → auto SSL
4. AI generates: logo, brand copy, color scheme
5. Product DB auto-filters by niche
6. Store live in ~5 seconds

## Fulfillment

Openship centralizes all 10,000 stores' orders:
- One Openship instance
- Auto-routes each order to the correct supplier
- All stores share the same fulfillment pipeline

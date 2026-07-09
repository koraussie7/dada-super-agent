# Dashboard & Global Map Patterns (DADA Fintech Landing Page)

## Project Structure
```
/root/dada-platform/
├── src/
│   ├── layouts/PGLayout.astro    # All CSS + JS + nav/footer
│   └── pages/payment/index.astro # All sections (hero → dashboard → hyperswitch → integrations → map → pricing → developers → CTA)
├── dist/                          # Build output → /var/www/kbizhub/public/
└── astro.config.mjs               # Static export (no SSR)
```

## Deployment
```bash
npm run build
cp -r dist/* /var/www/kbizhub/public/
```

Nginx serves on port 8080, Caddy proxies kbizhub.com → nginx:8080 (because Caddy's file_server returns empty bodies).

## Key Build Artifacts

### Dashboard Section (inserted after Features)
- **KPI cards**: 98.7% 승인율, ₩12.4억 일일금액, 8,247 건수, 1.2s 처리시간
- **Chart**: 10 animated bar chart with gradient colors (purple/teal/amber/green/pink)
- **Transaction log**: 5 entries cycling every 3 seconds, new ones appear at top
- **Routing box**: Shows current Intelligent Routing decision (country → PG)

### Global Map Section (inserted after Integrations)
- SVG viewBox `0 0 800 400`
- 8 continent shapes (simplified bezier paths)
- 9 pulse dots on major cities (Seoul highlighted in cyan)
- 7 animated dashed route lines from Korea to other continents
- Stats: 1,247건/초, 60+ 프로세서, 40+ 국가, 12 활성연결

## Mobile Responsiveness
- Dashboard: `.dashboard-main` switches from 2-column to single-column at 768px
- KPIs: grid switches from 4-column to 2-column at 768px
- Map: SVG scales naturally with viewBox + 100% width

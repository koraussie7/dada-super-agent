# Session Benchmarks: Website Revenue Analysis (May 2026)

Real-world data points from the May 14, 2026 session, kept for calibrating future estimates.

## 1. Dailymotion (dailymotion.com)

| Metric | Value | Source |
|--------|-------|--------|
| Type | Legal video platform (Canal+ Group) | Direct visit |
| Status | 🟢 Online, global | curl + browser |
| Monthly active users | 300M–400M+ | Canal+ corporate filings |
| Monthly visits | 215M–568M | TechList.ai / Similarweb |
| Global rank | #203–#231 | Similarweb |
| Video views/mo | 4B+ | Dailymotion corporate |
| Avg. session | 8:36 | TechList.ai |
| Bounce rate | 63% | TechList.ai |
| Pages/visit | 2.6 | TechList.ai |
| Organic search % | 71% | TechList.ai |
| Top country | US 15.5% | Similarweb |
| Employees | 450–587 | Wikipedia / TechList |
| Est. annual revenue | **~$106M** | TechList.ai (2025 est.) |
| Est. RPM | $1.50–$3.00 | Derived from revenue/visits |
| Ad tech | Google AdSense, DoubleClick, programmatic | browser_console |
| Revenue growth | "Robust double-digit" in H1 2025 | Canal+ earnings report |
| Financial health | Positive revenue but negative equity (~£7.4M net liabilities) | UK filings (2023) |
| Revenue history | $0 (2005) → $19.6M (2021) → $106M (2025e) | GetLatka / TechList |

### Revenue Breakdown Estimate by Source
```
Video ads (pre/mid/post-roll):   60–70%
Display/banner:                  15–20%
Programmatic:                    10–15%
Other (API, partnerships):        5%
```

### Traffic Sources
```\nOrganic search:  71%  ← dominant channel\nDirect:          ~20%\nReferral:        ~5%\nSocial:          ~2%\nEmail:           ~1%\n```\n\n### Multi-Language Support (May 2026)\n\n| Feature | Count | Details |\n|---------|:-----:|---------|\n| 🇺🇳 Interface languages | 183 | Available in 183 languages, 43 localized homepage versions |\n| 🌍 Countries served | 191 | Global footprint per corporate filings |\n| 🎤 AI original-language subtitles | **47 languages** | Auto-generated on upload. **Includes Korean (ko)**. Free feature. |\n| 🔄 AI subtitle translation | **140+ languages** | Premium Creators & Pro only. From Abkhazian to Bhojpuri. |\n| 📍 Location settings | Footer selector | IP-based auto-detect + manual override in footer |\n\n**Key insight:** Dailymotion targets India aggressively — 7 Indian languages supported for AI subtitles (Hindi, Bengali, Marathi, Tamil, Telugu, Punjabi, Urdu). India is the #2 traffic source (9.22%).\n\n### Korean Content Revenue Estimation\n\n| Scenario | Traffic Share | Est. Annual Revenue |\n|:--------:|:------------:|:------------------:|\n| 🟢 Conservative | 2–3% | ~$2M–$3M |\n| 🟡 Neutral | 4–6% | ~$4M–$6M |\n| 🔴 Optimistic | 7–10% | ~$7M–$10M |\n\n**Caveats:** \n- Korea itself is <1% of DM traffic, but K-content is consumed globally\n- Most K-drama uploads are pirated → low CPM + may be demonetized by Content ID\n- K-Pop official content (MVs) has better monetization but revenue shared with labels\n- DM is not a primary K-content platform (Netflix, Disney+, Viki dominate)

## 2. nooo9.tv (누누티비)

| Metric | Value | Source |
|--------|-------|--------|
| Type | 🇰🇷 Korean piracy streaming site | Direct visit |
| Status | 🟢 Online | browser_navigate |
| IP | 141.164.43.9 | curl |
| Server location | Netherlands | whois |
| Domain created | 2025-10-03 | whois |
| Domain expires | 2026-10-03 | whois |
| Registrar | OpenProvider (Hosting Concepts) | whois |
| Registrant privacy | Whois Privacy Protection Foundation | whois |
| SSL | Valid | curl |
| Language | Korean | direct visit |
| Content | Korean movies, dramas, variety shows | direct visit |
| Ad elements detected | 33+ | browser_console (ad iframes, divs, ins) |
| Scripts iframes | 19 | browser_console |
| Original 누누티비 sentence | 3yr prison + 700M KRW fine (~$500K) | Korean news (2025) |
| Original 누누티비 peak users | ~10M monthly | 뽐뿌 / 루리웹 |
| Estimated monthly visits | 5M–10M | Conservative based on original + successors |
| Estimated annual revenue | **$240K–$1.2M** | Very rough — low CPM piracy ads |

### Piracy Site Revenue Notes
- CPM for piracy ad networks: $0.30–$1.50 (vs $5–$15 for legitimate video)
- Uses aggressive formats: popunders, redirects, overlay ads — high RPM per session but low-quality
- Korean news reported original 누누티비 had an estimated copyright damage of **5 trillion KRW** (~$3.8B)
- Successor sites (nooo9.tv, nooo8.tv, ntnt.tv, noonoo.kr) form a cluster of similar domains

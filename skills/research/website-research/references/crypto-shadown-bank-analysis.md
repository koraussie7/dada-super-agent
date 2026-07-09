# Crypto / Shadow-Government Bank Analysis Reference

Example methodology from springdevelopmentbank.com analysis (Jun 2026).

## Site Profile
- **Domain**: springdevelopmentbank.com (created 2023-06-26)
- **Entity**: Spring Development Bank (SDB)
- **Claims**: "Official banking partner of National Unity Government (NUG) of Myanmar"
- **App IDs**: iOS 6479963336, Android com.springdevelopmentbank.sdbankmobile

## Analysis Signals Found

### Red Flags
| Signal | Evidence |
|--------|----------|
| Shadow legal framework | Governing law = "Interim Central Bank" under NUG (unrecognized government) |
| Crypto-only | USDT-native platform, no fiat banking license |
| High yield promise | Fixed deposit with "competitive rates" — common in crypto lending schemes |
| No named CEO | Spokesperson "Calvin T" only named persona; no full executive team |
| Small exchange listing | SDB listed only on MEXC (low listing bar exchange) |
| Political risk | NUG operates in armed conflict with Myanmar military junta that banned crypto |

### Green Flags
| Signal | Evidence |
|--------|----------|
| App Store presence | 4.8 rating with 327 reviews, both iOS + Android |
| Named high-profile supporter | Duwa Lashi La (NUG Acting President) publicly endorsed |
| Detailed legal docs | 17-page T&C + AML Policy (updated May 2026) |
| Real media coverage | Covered by Yahoo Finance, Irrawaddy, Crisis Group |
| Exchange listing | SDB token trades on MEXC with real volume |
| Academic supporter | Sean Turnell (former Myanmar economic advisor) promoted the listing |

## Query Patterns That Worked

Each query delivered different signal types:

```
"Spring Development Bank" "NUG" → regulatory/legal context
"SDB token" MEXC → exchange verification
"springdevelopmentbank.com" review OR scam → trust assessment
"springdevelopmentbank.com" TrustPilot OR Sitejabber → review aggregators
"National Unity Government" Myanmar crypto → political risk context
```

## Console Extraction Patterns Used

```javascript
// Extract governing law section from T&C page
const fullText = document.body.innerText;
const lawIndex = fullText.indexOf('28. Governing Law');
if (lawIndex > -1) fullText.substring(lawIndex, lawIndex + 2000);

// Find specific legal headings
Array.from(document.querySelectorAll('h2'))
  .filter(h2 => /governing|jurisdiction|dispute|limitation/i.test(h2.textContent))
  .map(h2 => h2.textContent);
```

## When to Use This Reference

This pattern applies to any site that:
- Claims association with a disputed/unrecognized government entity
- Combines traditional banking language with crypto infrastructure
- Targets users in politically unstable regions
- Promises high yields with minimal regulatory clarity

# Data Loading Debug Guide

When a user reports "데이터 업데이트 안됌" (data not updating) or "데이터 로딩 실패" (data loading failed), follow this systematic debug flow:

## 1. Check the API Endpoint

```bash
# Is the backend process alive?
pm2 list | grep dashboard

# Is the API returning valid data?
curl -s --max-time 10 http://localhost:3002/api/dashboard?t=$(date +%s) | python3 -m json.tool | head -20

# Expected: JSON with updated timestamp, countries[], exchanges[], fx_rates[], arbitrage[]
# If empty/timeout: check backend logs
tail -30 /root/.pm2/logs/dashboard-error.log
```

## 2. Check JS Console in Browser

Open browser DevTools and check for:
- **JS Errors**: `c is not a function` → variable shadowing (see Pitfalls below)
- **Network Errors**: `/api/dashboard` returns 4xx/5xx
- **Console Warnings**: CDN warnings are harmless

## 3. Common Failure Modes

### A. Variable Shadowing (`c` vs `c()`)

**Error:** `c is not a function. (In 'c(c.price_local,c.currency)', 'c' is an instance of Object)`

**Cause:** Global formatting function `c(val, cur)` is shadowed by `.map((c, i) => ...)` callback parameter.

```javascript
// ❌ BROKEN: c is the country object, not the function
d.countries.map((c,i) => `... ${c(c.price_local,c.currency)} ...`).join('')

// ✅ FIXED: rename callback parameter
d.countries.map((ctry,i) => `... ${c(ctry.price_local,ctry.currency)} ...`).join('')
```

### B. Missing Country Data

**Symptom:** Page loads but country X isn't in the list. "트래킹 국가 N개" shows wrong count.

**Check:** Is the country in the backend data? The API might not have data for that country.

```bash
curl -s http://localhost:3002/api/dashboard | python3 -c "import json,sys; d=json.load(sys.stdin); countries=[c['code'] for c in d['countries']]; print(f'Tracked: {len(countries)} countries: {countries}')"
```

**Fix:** Add the country to the backend's data sources and regenerate.

### C. `\\n` in Template Literals (Python→JS escape)

**Context:** Template literal HTML is embedded in a Python f-string or triple-quoted string.

**Problem:** In Python, `\\n` is the literal string `\n` (two chars: backslash + n). In JavaScript template literals, `\n` is a newline. If you write `\\n` in the Python source intending it to become `\n` in the JS output, it works correctly. BUT if you're generating the JS template literal content and the backtick spans multiple lines, Python string escaping interacts differently.

**Pattern that works:**
```python
# Python source has literal backslash-n which JS interprets as newline
html = """<script>
d.countries.map((ctry,i)=>`\\n    <div>...`).join('')
</script>"""
```

The output HTML will contain `\n` in the JS, which JS template literals interpret as actual newlines.

**Avoid:** Don't try to embed actual newlines inside the backtick template literal in Python strings unless you're very careful about indentation — it usually produces broken JS.

### D. Browser Cache / Stale Content

**Symptom:** API returns new data but page shows old values.

**Check:** Add `?t=${Date.now()}` cache-busting to API fetch URL.

```javascript
// ✅ Cache-busting pattern
async function fetchData() {
  const r = await fetch('/api/dashboard?t=' + Date.now());
  // ...
}
```

## 4. Quick Verification Flow

```bash
# 1. Check API health
curl -s http://localhost:3002/health
# → {"status":"ok","service":"dashboard"}

# 2. Check data freshness  
curl -s http://localhost:3002/api/dashboard | python3 -c "import json,sys; d=json.load(sys.stdin); print(f'Updated: {d[\"updated\"]}')"

# 3. Check browser: open DevTools → Console → no errors
# 4. Check browser: open DevTools → Network → /api/dashboard → 200
```

"""
FastAPI Business Dashboard — Starter Template
Replace placeholders (TITLE, YOUR_API, etc.) and add routes.
"""
import time
from datetime import datetime
import httpx
from fastapi import FastAPI
from fastapi.responses import HTMLResponse

_cache = {"data": None, "ts": 0, "ttl": 30}
app = FastAPI()

async def _get(url: str, timeout=10):
    async with httpx.AsyncClient(timeout=timeout) as c:
        r = await c.get(url, headers={"User-Agent": "Mozilla/5.0"})
        return r.json() if r.status_code == 200 else None

# ── Your API endpoints here ──
@app.get("/api/data")
async def api_data():
    """Fetch and cache your data"""
    now = time.time()
    if now - _cache["ts"] < _cache["ttl"] and _cache["data"]:
        return _cache["data"]

    # Fetch your data here
    result = {"updated": datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ"), "items": []}

    _cache["data"] = result
    _cache["ts"] = now
    return result

# ── Health ──
@app.get("/health")
async def health():
    return {"status": "ok", "service": "dashboard"}

# ── HTML Pages ──
@app.get("/", response_class=HTMLResponse)
async def index():
    return HTMLResponse(LANDING)

@app.get("/dashboard", response_class=HTMLResponse)
async def dashboard():
    return HTMLResponse(DASHBOARD)

# ── Templates ──
LANDING = """<!DOCTYPE html>
<html lang="ko">
<head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1.0"><title>Dashboard</title>
<script src="https://cdn.tailwindcss.com"></script>
<style>body{background:#0b0f1c;color:#e2e8f0;font-family:Inter,sans-serif}a{color:#60a5fa}</style>
</head>
<body class="min-h-screen flex items-center justify-center">
<div class="text-center"><h1 class="text-3xl font-bold">Dashboard</h1>
<a href="/dashboard" class="mt-4 inline-block px-6 py-3 bg-blue-600 rounded-xl text-white">View Dashboard</a>
</div></body></html>"""

DASHBOARD = """<!DOCTYPE html>
<html lang="ko">
<head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1.0"><title>Dashboard</title>
<script src="https://cdn.tailwindcss.com"></script>
<style>
body{background:#0b0f1c;color:#e2e8f0;font-family:Inter,sans-serif}
.card{background:linear-gradient(165deg,rgba(30,41,59,0.4),rgba(15,23,42,0.85));border:1px solid rgba(255,255,255,0.05);border-radius:16px;padding:1.25rem}
.stat-num{font-size:1.6rem;font-weight:700}
.stat-lbl{font-size:.7rem;color:#64748b;text-transform:uppercase}
</style>
</head>
<body><div class="max-w-6xl mx-auto px-3 py-5">
  <header class="flex justify-between items-center mb-6">
    <h1 class="text-xl font-bold">Dashboard</h1>
    <button onclick="fetchData()" class="px-3 py-1.5 bg-blue-600/20 text-blue-400 rounded-lg text-xs">Refresh</button>
  </header>
  <div id="content" class="text-center py-20 text-gray-500">Loading...</div>
</div>
<script>
async function fetchData(){
  const r=await fetch('/api/data?t='+Date.now());
  const d=await r.json();
  document.getElementById('content').innerHTML=JSON.stringify(d,null,2);
}
fetchData();setInterval(fetchData,30000);
</script></body></html>"""

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=3002, log_level="info")

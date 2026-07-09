# Code Analysis Cron → API Report Pattern

## Problem

You want a scheduled cron job that inspects a Flutter app's code (analysis, route integrity, widget existence) and posts structured results to a local HTTP chat or API endpoint — rather than relying solely on the cron job's built-in delivery mechanism or writing to a dashboard JSON file.

## Why Not Just Use `deliver: 'origin'`?

The built-in `deliver` sends the agent's final response text to the user's chat. This is fine for human-readable alerts, but for structured/non-intrusive monitoring:

- **Silent on success** — Use the `[SILENT]` pattern when everything is normal; only speak up on failure.
- **Structured delivery** — POSTing JSON to an API endpoint lets downstream tools (TeamChat, a web dashboard, another worker) consume the data programmatically.
- **Team/chat-room reporting** — Multiple workers can post to the same channel, creating a shared log of analysis results over time.

## Architecture

```
Hermes cronjob (every 60m)
    │
    ├── 1. flutter analyze → capture output
    ├── 2. grep source files for structure/patterns
    ├── 3. compile structured report (status + details)
    └── 4. POST report to local HTTP API
              │
              ▼
        TeamChat API (localhost:8765/api/messages)
        or any local HTTP endpoint
```

## Implementation

### Step 1: Create the Cron Job

Use `cronjob(action='create', ...)`:

```python
cronjob(
    action='create',
    name='worker-name-description',
    prompt='''# Worker Description

1. Run flutter analyze on the project
2. Check specific source files for patterns
3. Compile a structured report
4. POST the report to TeamChat API:

   POST http://127.0.0.1:8765/api/messages
   Content-Type: application/json
   Body: {"sender":"Worker Name", "text":"...report..."}
''',
    schedule='every 60m',
    deliver='origin',  # also delivers to user
    workdir='/path/to/flutter/app',
    enabled_toolsets=['terminal', 'file'],
)
```

### Step 2: Worker Prompt Structure

The prompt should include:

1. **What to check** — specific files, patterns, thresholds
2. **How to compile the report** — markdown format (HEADING, ✅/❌ badges, tables)
3. **Where to send it** — the exact curl/Python POST command for the local API
4. **Silence condition** — `[SILENT]` when nothing is wrong

Example report structure:
```
## Worker Report — Menu Button Health Check ✅

| Check | Status |
|-------|--------|
| Menu button exists | ✅ bottom_nav.dart:162 |
| Drawer opens via scaffoldKey | ✅ |
| Routes mapped (14/14) | ✅ All drawer routes found in main.dart |

Drawer items:
- Services: 4 items (DS, Reward, Wallet, Blockchain) ✅
- Hyperspace: 3 items (AI Chat, Pod, Earnings) ✅
- More: 6 items (Create Account, Contacts, Settings, ...) ✅
```

### Step 3: Report Delivery via HTTP POST

In the worker prompt, include the exact command or Python code to POST the report:

```bash
curl -s -X POST http://127.0.0.1:8765/api/messages \
  -H "Content-Type: application/json" \
  -d '{"sender":"Worker Name", "text":"...report..."}'
```

Or using Python (more flexible for multi-line reports):

```python
import urllib.request, json
data = json.dumps({"sender": "Worker Name", "text": "report here"}).encode()
urllib.request.urlopen("http://127.0.0.1:8765/api/messages", data)
```

### Step 4: SILENT for Green Runs

If all checks pass, the worker outputs `[SILENT]` which suppresses both the cron delivery AND skips the API POST. Only problem reports reach the chat.

## When to Use This vs Dashboard JSON

| Approach | Best For |
|----------|----------|
| **Dashboard JSON** | Long-lived data that a web UI fetches every N seconds (server metrics, build status) |
| **API POST to chat** | Event-driven reports that should appear as messages (code health alerts, route breakage, periodic audit summaries) |
| **deliver='origin'** | Time-sensitive human alerts the user must see immediately |

## Pitfalls

- **API endpoint availability** — The worker assumes the local API is running. If TeamChat or the target service is down, the POST silently fails. Add a fallback: log the error and let the `deliver='origin'` mechanism still work.
- **Report size** — Keep reports under a reasonable length. Very long reports (>4000 chars) may be truncated by the API or overwhelm the chat. Prefer summaries with drill-down links.
- **Token/API key** — If the API requires auth, include it in the worker prompt or environment variable. The TeamChat API on this setup has no auth since it binds to 127.0.0.1.
- **Concurrent POSTs** — Multiple workers firing at the same time may interleave in the chat. Offset schedules (e.g., Worker 1 at :00, Worker 2 at :05) to spread them out.
- **`[SILENT]` + API POST is contradictory** — If the worker says `[SILENT]`, DON'T POST to the API. Either report or stay silent.

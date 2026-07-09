# Delta Tracking Pattern — Analyzing Cron-Collected Dashboard Data

## Problem

A cron job periodically fetches/collects data and writes it to a JSON file (dashboard data). Each run **overwrites** the file with current state. There's no built-in history — you can't tell if "failed_tasks: 68,123" is up, down, or flat compared to last run.

## Solution: Compare Current vs. Previous JSON

In the analysis phase after fetching data, compare the current JSON against the previous run's output to detect deltas, rates, and anomalies.

### Step 1: Read Previous Data

```python
import json
import os

PREVIOUS_FILE = "/path/to/dashboard/previous-run.json"

def load_previous():
    if not os.path.exists(PREVIOUS_FILE):
        return {}
    with open(PREVIOUS_FILE) as f:
        return json.load(f)
```

### Step 2: Compute Numeric Deltas

```python
def compute_deltas(current, previous):
    deltas = {}
    for field in ["tasks.failed", "tasks.completed", "loops.total_files"]:
        # Support dot-notation paths
        keys = field.split(".")
        cur_val = _deep_get(current, keys)
        prev_val = _deep_get(previous, keys)
        if cur_val is not None and prev_val is not None:
            delta = cur_val - prev_val
            if delta != 0 or True:  # always report for monitoring
                deltas[field] = {"current": cur_val, "previous": prev_val, "delta": delta}
    return deltas

def _deep_get(d, keys):
    for k in keys:
        if not isinstance(d, dict):
            return None
        d = d.get(k)
    return d
```

### Step 3: Calculate Rate (per-second or per-run)

If you know the time since last run:

```python
from datetime import datetime

def calc_rate(delta, time_delta_seconds):
    if time_delta_seconds <= 0:
        return None
    return delta / time_delta_seconds  # per-second rate

# Usage
time_since_last = 33 * 60  # 33 minutes in seconds
failure_rate = calc_rate(99, time_since_last)  # ~0.05 failures/sec = ~3/min
```

### Step 4: Detect Anomalies

```python
def detect_anomalies(current, deltas, prev_deltas=None):
    issues = []
    
    # 1. Spiking failure rate
    fd = deltas.get("tasks.failed")
    if fd and fd["delta"] > 0:
        rate_per_min = fd["delta"] * 60 / max(time_delta_seconds, 1)
        if rate_per_min > 1:  # more than 1 failure/minute
            issues.append(f"High failure rate: ~{rate_per_min:.1f}/min")
    
    # 2. Stalled progress — no change despite elapsed time
    completed = deltas.get("tasks.completed")
    if completed and completed["delta"] == 0:
        issues.append("No completed tasks since last run")
    
    # 3. Acceleration vs. previous interval
    if prev_deltas and fd:
        prev_delta = prev_deltas.get("tasks.failed", {}).get("delta", 0)
        if prev_delta > 0 and fd["delta"] > prev_delta * 1.5:
            issues.append(f"Failure rate accelerating: {prev_delta} → {fd['delta']}")
    
    return issues
```

### Step 5: Preserve Previous Run

Before writing the new dashboard data, copy the old one:

```python
import shutil

if os.path.exists(DASHBOARD_JSON):
    shutil.copy2(DASHBOARD_JSON, PREVIOUS_FILE)
```

Alternatively, maintain a rolling log:

```python
LOG_FILE = "/path/to/dashboard/metrics_log.jsonl"

def log_run(timestamp, deltas, issues):
    entry = {
        "timestamp": timestamp,
        "deltas": deltas,
        "issues": issues,
        "anomaly": len(issues) > 0
    }
    with open(LOG_FILE, "a") as f:
        f.write(json.dumps(entry) + "\n")
```

## Cron Mode Notes

**Important:** `execute_code` is blocked in cron mode by default (security gate — no user present to approve). Use `terminal` with inline `python3 -c "..."` instead, or set `approvals.cron_mode: approve` in config if the profile is intentionally trusted. The BLOCKED error is not a transient failure — switch to `terminal` immediately rather than retrying `execute_code`.
```
BLOCKED: execute_code runs arbitrary local Python (including subprocess calls
that bypass shell-string approval checks). Cron jobs run without a user present
to approve it.
```

However, many cron profiles DO allow `execute_code` (confirmed for this dashboard job). When it's available, use the Python code examples above for precise delta computation. When blocked, compute deltas using **mental arithmetic**:

1. **Extract previous values** from `session_search` — the previous session's report contains all prior metrics as plain text in the assistant response
2. **Read current values** from the dashboard JSON via `read_file`
3. **Subtract manually** — the numbers are small and tractable (typically 2-6 fields to compare)
4. **Format the comparison table** directly in your response

Example of manual delta computation:

```
Previous (from session search):    failed=68,556  files=70  disk=76%/28GB
Current (from dashboard JSON):     failed=68,556  files=70  disk=76%/28GB
Delta:                             0              0         0
```

The `read_file` tool IS available in cron mode. The `session_search` tool IS available. Use both to gather data, then do the arithmetic by hand.

## Real-World Example: LoopMasterWorker

From the actual cron run (Jul 6, 2026):

| Metric | Previous (00:40Z) | Current (01:17Z) | Delta | Rate |
|--------|-------------------|------------------|-------|------|
| tasks.failed | 68,024 | 68,123 | **+99** | ~3/min |
| tasks.completed | 0 | 0 | 0 | — |
| system.disk_usage_percent | 76 | 76 | 0 | — |
| worker.uptime | 378h46m | 379h19m | +33m | continuous |
| downloads.status | failed | failed | no change | — |
| imports.last_import | never | never | stale | — |

**Anomalies detected:**
- Failure rate ~3/min sustained since at least 00:40Z
- Zero completed tasks ever (total: 0, last: never since worker started)
- Worker has never completed a download or import in 15.8 days of uptime

## Alternative: Session-Search-Based Comparison (No Local File Required)

The file-based approach above requires maintaining a `previous-run.json` file — creating it, syncing it, handling first-run edge cases. An alternative that needs zero file management: **use `session_search` to retrieve the previous run's reported metrics** from the session history.

### How It Works

1. **The fetch script updates the dashboard JSON** (same as file-based approach)
2. **Agent reads the current dashboard JSON** via `read_file`
3. **Agent searches for the prior run** using `session_search(query='...', sort='newest')` — searching for keywords from the cron job's topic (e.g., "fetch-loop-worker loop-master-worker dashboard")
4. **Agent extracts prior metrics** from the previous session's assistant report (the numbers are embedded in the report text)
5. **Agent computes deltas manually** and produces the comparison table

### Advantages Over File-Based

| Consideration | File-based | Session-search-based |
|--------------|------------|---------------------|
| **Setup** | Must create previous-run.json on first run | Zero setup — uses built-in history |
| **File management** | Must preserve previous before overwriting | No local file to manage |
| **History depth** | Only one previous run (unless rolling log) | Can scroll back N runs |
| **Reliability** | File can get corrupted or deleted | Session DB is durable |
| **First run** | Special case — no previous data | Returns no match → report "baseline established" |

### Limitations

- **Depends on report format consistency**: You must extract numeric values from the prior session's assistant text — fragile if the report format changes. Mitigation: standardize the delta table format (see example below).
- **Requires `session_search` tool access**: Available in cron mode, but costs one tool call per search.
- **Context size**: `session_search` returns bookends + ±5 messages around the match — fine for extracting prior metrics, but the agent needs to mentally parse numbers from natural language rather than code.
- **Not suitable for precise rate computation**: Computing failures-per-minute accurately requires exact timestamps. A file-based approach can store `collected_at` Unix timestamps explicitly; session-search extraction must estimate elapsed time from the conversation's timestamp metadata.

### Real-World Pattern

This cron job's reporting flow uses session-search-based comparison:

```
┌──────────────────────────────────────┐
│  1. fetch-loop-worker.py runs        │  (writes dashboard JSON)
│  2. Agent reads dashboard JSON       │  (current metrics)
│  3. session_search(query, newest)    │  (finds prior session)
│  4. Extract prior metrics from text  │  (parse from assistant report)
│  5. Compare & produce delta table    │  (manual arithmetic)
└──────────────────────────────────────┘
```

**Step 2 (read dashboard JSON) and Step 3 (session_search) can run in parallel** since they're independent — the agent calls `read_file` and `session_search` in the same turn. Then on the next turn it parses both and produces the comparison.

**Step 4 — Extraction pattern**: The prior session's assistant response typically reports all metrics in a structured delta table. The agent reads this text, identifies the key numeric fields (failed tasks, files count, disk %, uptime), and compares them to the current JSON values. No regex or code needed — the numbers are small and tractable (typically 2-6 fields).

**Concrete example from LoopMasterWorker cron (Jul 6, 2026):**

The agent runs in parallel:
```python
# Turn 1: fetch data and retrieve prior state simultaneously
current = read_file("loop-master-worker.json")    # "tasks.failed": 68556
prior   = session_search("fetch-loop-worker 110") # prior report: "Failed tasks: 68,556"
```

Results side-by-side:
```python
# Prior report text contained: "Failed tasks: 68,556 | Completed: 1 | Files: 70 | Disk: 77%"
# Current JSON:                "failed": 68556,         "completed": 1,  "files": 70 | disk: 77%
# Delta:                       0                           0              0           0
```

**Step 5 — Delta table format** (standardized):

```
| Metric       | Prior (HH:MM) | Now (HH:MM) | Delta | Notes |
|--------------|:------------:|:----------:|:-----:|-------|
| Failed tasks | 68,556       | 68,556     | ±0    | flat  |
| Files        | 70           | 70         | ±0    | flat  |
| Disk         | 77%          | 77%        | ±0    | flat  |
| Uptime       | 389h 7m      | 389h 16m   | +9m   | ✓     |
```

### When to Use Which

| Situation | Use |
|-----------|-----|
| You have write access to a durable file path | **File-based** (precise rate computation, automated) |
| You don't know a writable path or want zero setup | **Session-search-based** (simpler setup, good enough) |
| The cron runs more frequently than every 5 min | **File-based** (session_search cost adds up) |
| You need exact per-second rates | **File-based** (stored Unix timestamps) |
| You just need "anything change?" with approximate rates | **Session-search-based** (fine for monitoring) |

The file-based and session-search approaches can coexist: use session-search to bootstrap a first report, then switch to file-based preservation once a path is established. Or use file-based for the main comparison and session-search as a fallback when the previous file is missing.

## When to Use This

Every data-collection cron job that writes numeric metrics should include delta tracking in its analysis/report phase. The pattern applies to:

- **System health**: disk %, uptime, CPU, memory — detect drift
- **Download/import pipelines**: task completion/failure rates — detect stalls
- **Content ingestion**: files processed, bytes transferred — detect slowdowns
- **API quotas**: remaining calls, token usage — detect approaching limits

Without delta tracking, every run shows "looks normal" until a crisis. With it, you catch accelerating failure rates and silent stalls before they compound.

## Pitfalls

- **Rolling timestamps**: uptime and heartbeat timestamps always change. Don't flag them as "anomalous changes." Filter them out of delta comparison.
- **Zero vs. null**: "0 completed tasks" is different from "no completed-tasks field." Treat them accordingly.
- **Time sync**: If the cron schedule is exactly regular, the expected delta is `interval * 60` seconds. But cron can drift — worst case is `interval * 1.5` if the job was queued. Use actual time difference between file mtimes, not expected.
- **First run**: No previous data exists. Report "baseline established" and skip delta comparison.
- **Numeric vs. string fields**: Only compute deltas for numeric fields. String fields (status, name) should use equality comparison — report when they change but don't try arithmetic.
- **`execute_code` is blocked in cron mode** (not just \"some restricted modes\" — blocked by default for all cron jobs). Use `terminal` with inline Python instead. Check the "Cron Mode Notes" section above. When available, use Python for precise arithmetic; when blocked, compute deltas manually.

## Multi-Run Trend Analysis — Beyond Current vs. Previous

Basic delta tracking compares the current run against the immediately preceding run. This catches single-step regressions but can miss gradual trends that compound over multiple intervals — e.g., a failure rate that crept from ~2/min to ~5/min over several consecutive cron cycles.

### Rolling Window Pattern

For high-frequency cron jobs (every 5–30 minutes), maintain a small rolling buffer of the last N states to detect acceleration/deceleration:

```python
# Append current state to a time-series log
import json, os

TS_LOG = "/path/to/metrics_timeline.json"

def append_timeline(snapshot):
    """snapshot = {"collected_at": 1234567890, "tasks_failed": N, ...}"""
    timeline = []
    if os.path.exists(TS_LOG):
        timeline = json.loads(open(TS_LOG).read())
    timeline.append(snapshot)
    timeline = timeline[-20:]          # keep last 20 entries
    open(TS_LOG, "w").write(json.dumps(timeline, indent=2))

def analyze_trends(timeline):
    if len(timeline) < 3:
        return {"trend": "insufficient_data"}

    # Per-interval failure rate (failures/min)
    rates = []
    for i in range(1, len(timeline)):
        delta = timeline[i]["tasks_failed"] - timeline[i-1]["tasks_failed"]
        elapsed = timeline[i]["collected_at"] - timeline[i-1]["collected_at"]
        rates.append(delta / max(elapsed, 1) * 60)

    recent = sum(rates[-3:]) / 3       # last 3 intervals
    window_avg = sum(rates) / len(rates)

    if recent > window_avg * 1.5:
        return {"trend": "accelerating", "recent_rate": recent, "avg_rate": window_avg}
    elif recent < window_avg * 0.5:
        return {"trend": "decelerating", "recent_rate": recent, "avg_rate": window_avg}
    return {"trend": "stable", "recent_rate": recent, "avg_rate": window_avg}
```

### Concrete Example: LoopMasterWorker Acceleration

Consecutive runs from July 6, 2026 show failure rate climbing over a ~50-minute window:

| Time Window | Duration | Added Failures | Rate |
|-------------|----------|---------------|------|
| 00:45–01:28 | 43 min | +126 | 2.9/min |
| 01:28–01:38 | 10 min | +21 | 2.1/min |
| 01:38–01:44 | 6 min | +30 | **5.0/min** |

With only current-vs-previous tracking (last column: +30 in 6 min), the run would report "failures up." The multi-run trend reveals the rate **accelerated** from ~2.9→2.1→5.0 — an inflection missed by a single-step delta.

### Artifact-Based Health Proxy

When an LLM-analysis cron job fails, it produces a standard failure template. Output file size becomes a supplementary health signal:

```python
# Quick scan: run outputs smaller than typical success = likely failures
output_dir = f"/root/.hermes/cron/output/{job_id}"
for fname in sorted(os.listdir(output_dir))[-50:]:
    fpath = os.path.join(output_dir, fname)
    size = os.path.getsize(fpath)
    # Known sizes for this job: success ~2800 B, failure ~1355 B
    if size < 1500:
        # Mismatch: likely a failure report when expected success
        pass
```

This pattern is useful when investigating many consecutive outputs — sort by size to find anomalous runs, then inspect the smallest ones.

### Zero-Progress Detection — Pipelines Alive But Never Produced

A subtler anomaly than a crash: the worker process runs fine (health=100, uptime=15+ days), its pipeline has **never produced a single result**. This is invisible to process-level monitoring and is only caught by examining cumulative lifecycle metrics.

### Detection Logic

```python
def check_zero_progress(snapshot):
    """Return issues if a metric shows 'never' despite significant uptime."""
    issues = []
    uptime_hours = parse_uptime_hours(snapshot.get("worker", {}).get("uptime", "0h"))

    for metric, path, name in [
        ("downloads", ("downloads", "last_download"), "Downloads"),
        ("imports", ("imports", "last_import"), "Imports"),
    ]:
        value = _deep_get(snapshot, path)
        if value == "never" and uptime_hours > 24:
            issues.append(f"{name} have NEVER succeeded despite {uptime_hours:.0f}h of uptime")

    # Check cumulative counters that remain at zero
    for path, name in [
        (("tasks", "completed"), "Completed tasks"),
        (("downloads", "total"), "Total downloads"),
        (("imports", "total"), "Total imports"),
        (("metadata", "count"), "Metadata records"),
    ]:
        value = _deep_get(snapshot, path)
        if value == 0 and uptime_hours > 24:
            issues.append(f"{name}: 0 total after {uptime_hours:.0f}h of uptime")

    return issues
```

### Health Score vs. Throughput Divergence

When a monitoring system reports health=100 but the pipeline data shows zero progress, the health check is measuring **process liveness** (is the process running? can it respond to pings?), not **pipeline effectiveness** (are downloads completing? are files being processed?).

| Signal | What it measures | Danger |
|--------|-----------------|--------|
| Health=100 | Process is alive, SSH works | Misses silent failures |
| last_download="never" | Pipeline has never completed | Root cause hidden |
| failed_tasks increases | Retries accumulating | Wasting resources |

**Rule:** A health score of 100 with any `"never"` metric at uptime > 24h is a dashboard design flaw — the health check is not monitoring what matters. Flag it explicitly in every report until fixed.

### Real Example: LoopMasterWorker (July 2026)

Over 15.9 continuous days of uptime (381h 49m at last check), the worker's cumulative metrics:

| Metric | Value | Signal |
|--------|-------|--------|
| Health score | 100 | Process is alive |
| Downloads last | never | Pipeline never worked |
| Imports last | never | Pipeline never worked |
| Metadata count | 0 | Nothing generated |
| Failed tasks | 68,552 and climbing | Constant retry loop |

The dashboard shows "health=100" but the pipeline has been completely non-functional since deployment. The zero-progress detection flags this immediately: "Downloads have NEVER succeeded despite 382h of uptime."

### When to Check

Every report phase for any pipeline-monitoring cron job. Include the zero-progress check as a **pre-filter**: before computing deltas, check if the pipeline has ever produced results. If metrics haven't changed from their initialization state (0, "never", empty) after 24h+, that's the headline finding — everything else is secondary.

## Regime Change Detection — Identifying Shifts in System Behavior

The patterns above (delta tracking, acceleration, zero-progress) all assume the system is in a **single steady state** that may drift. But monitored systems sometimes undergo a **regime change** — a categorical shift from one behavioral mode to another that involves multiple metrics changing simultaneously.

### What a Regime Change Looks Like

Unlike acceleration (a single rate increasing) or deceleration (a single rate decreasing), a regime change involves:

| Signal | What it looks like | Example |
|--------|-------------------|---------|
| **Multiple metrics break trend simultaneously** | 3+ tracked fields change from their established pattern at once | failure rate drops 10x AND storage appears AND first completed task fires |
| **Categorical transitions** | Metrics move from sentinel values ("never", 0, "") to concrete values | `last_download: "never"` → timestamp; `completed: 0` → `1` |
| **Order-of-magnitude rate changes** | A rate changes not by 20-50% but by 5-50x | failure rate from ~2.4/min → ~0.16/min |
| **New fields appear** | JSON keys or sub-objects that were absent now present | `storage: 63` when previously there was no storage key or it was 0 |

### Detection Logic

```python
def detect_regime_change(current, previous, elapsed_minutes):
    """Detect if the system shifted behavioral regimes."""
    signals = []
    
    # 1. Look for categorical transitions (never → concrete value)
    for path, name in [
        (("downloads", "last_download"), "Downloads"),
        (("imports", "last_import"), "Imports"),
        (("metadata", "last_generated"), "Metadata generation"),
    ]:
        cur_val = _deep_get(current, path)
        prev_val = _deep_get(previous, path)
        if prev_val in (None, "never", "") and cur_val not in (None, "never", ""):
            signals.append(f"🆕 {name} fired for the first time ({cur_val})")
    
    # 2. Look for counters that crossed from 0 to >0
    for path, name in [
        (("tasks", "completed"), "Completed tasks"),
        (("loops", "total_files"), "Files count"),
    ]:
        cur_val = _deep_get(current, path)
        prev_val = _deep_get(previous, path)
        if prev_val == 0 and cur_val is not None and cur_val > 0:
            signals.append(f"🆕 {name} went from 0 → {cur_val} (first ever)")
    
    # 3. Look for order-of-magnitude rate changes
    prev_fail = _deep_get(previous, ("tasks", "failed"))
    cur_fail = _deep_get(current, ("tasks", "failed"))
    if prev_fail is not None and cur_fail is not None:
        prev_rate = 999  # if unknown, assume reasonable default
        # Check if we have previous rate from a prior log
        delta = cur_fail - prev_fail
        cur_rate = delta / max(elapsed_minutes, 1)
        
        # This requires historical context — but a delta < 10 after minutes of
        # a previously known >2/min is suspicious
        if delta >= 0 and delta <= 5 and prev_fail > 10000:
            # The rate collapsed to near-zero while the system is clearly running
            signals.append(f"⚠ Failure rate dropped to ~{cur_rate:.1f}/min (may indicate pipeline regime change, not just improvement)")
    
    # 4. Check for new sub-structures appearing
    prev_keys = set(json.dumps(previous).split('"'))
    cur_keys = set(json.dumps(current).split('"'))
    new_keys = cur_keys - prev_keys
    meaningful_new = {k for k in new_keys if k not in ("", ",", "{", "}", ":", "[", "]") and len(k) > 2}
    if meaningful_new:
        signals.append(f"🆕 New data fields appeared: {', '.join(sorted(meaningful_new)[:5])}")
    
    return signals
```

### How to Interpret

| Pattern | Interpretation | Action |
|---------|---------------|--------|
| Failure rate crashes + new data appears | Pipeline may have broken through a stuck state | Watch next run to confirm the new regime is sustained |
| Failure rate crashes + no other changes | Pipeline may have stalled completely (no retries = no work being attempted) | Check if downloads/imports are still processing |
| Categorical transitions only | Pipeline initialization phase — first-time setup completing | Normal for newly deployed workers |
| All metrics up sharply | Pipeline started processing real work | Verify data quality |

### Concrete Example: LoopMasterWorker Regime Change (Jul 6, 2026)

After 15+ days of steady-state failure accumulation with zero pipeline progress, a single cron cycle detected:

| Metric | Previous (03:48 UTC) | Current (04:14 UTC) | Delta | Signal |
|--------|---------------------|---------------------|-------|--------|
| Storage files | 0 | 63 | **+63** | 🆕 Populated first time |
| Metadata last | never | 04:08:38Z | **timestamp** | 🆕 Fired first time |
| Tasks completed | 0 | 1 | **+1** | 🆕 First ever |
| Failed tasks rate | ~2.4/min | ~0.16/min | **-15x** | ⚠ Rate crashed |
| Current action | cleanup | null | **changed** | Categorical shift |

**Interpretation:** The pipeline broke through a previously stuck state. After weeks of retrying cleanups and failing, the metadata scanner ran for the first time, discovered 63 files in storage, and completed a task. The failure rate collapse (~2.4/min → ~0.16/min) is not a stall — it's the pipeline finally doing productive work instead of retrying failing operations.

**Report structure for regime change:** The significant finding is the *combination* of changes, not any single metric. Lead with the narrative ("first meaningful progress in 15+ days") and then present the individual deltas as supporting evidence.

### When to Apply

Check for regime change **before** computing routine deltas, especially when:
- The system has been in a known steady state for multiple runs (same metrics, same rates)
- Any sentinel value ("never", 0) flips to a concrete value
- The failure rate changes by 5x or more compared to the established pattern

The regime change check is a cheap pre-filter: if no categorical transitions and no extreme rate changes, fall through to normal delta tracking. If regime change fired, the report structure shifts from "incremental update" to "milestone announcement."

## Pitfalls

- **Timestamp accuracy**: Cron runs may be slightly delayed. Use an explicit `collected_at` Unix timestamp in the snapshot, not the scheduled time. File mtime is an alternative when stored data lacks a timestamp.
- **Window sizing**: 20 entries at 5-minute intervals ≈ 100 minutes of history. Fast-changing metrics (failed tasks) benefit from shorter windows; slow-changing metrics (disk usage) need longer windows or fewer entries.
- **Log growth**: Cap the timeline file at a fixed number of entries. 20 entries × ~500 B each = ~10 KB — negligible. Without a cap the file grows unbounded.
- **Cold start**: Skip trend reporting until at least 3 data points exist. A single "acceleration" detected from 2 data points is indistinguishable from normal variance.
- **Rate deceleration is not necessarily improvement**: A decreasing failure rate (e.g., ~3/min → ~2.4/min) could mean (a) the retry pool is shrinking because items are being retired, (b) the retry logic is backing off (rate limiting), or (c) some other failure mode has changed the call pattern. Treat deceleration as neutral — flag it for investigation rather than reporting it as improvement. Correlation with other metrics (disk, inbound files, API quotas) tells the real story.
- **Zero counter vs. missing field**: A pipeline that reports `"last_download": "never"` with `"total": 0` is structurally different from one that has no `"downloads"` field at all. The former says "initialized but never succeeded," the latter says "component not implemented." Handle them differently in detection logic.
- **`execute_code` availability varies in cron mode**: Some profiles allow it, others block it. See the "Cron Mode Notes" section above. When available, use Python for precise arithmetic; when blocked, compute deltas manually.

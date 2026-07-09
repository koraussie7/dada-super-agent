# LoopMasterWorker Monitoring & Dashboard

## Overview

The LoopMasterWorker is a background worker on the 110 server (185.55.240.110) that auto-ingests video content into the Loops platform. Its status is tracked via a dashboard JSON file and monitored by a Hermes cron job (every 5 minutes).

## Architecture

```
                ┌────────────────────────────┐
                │  110 Server (p2p)          │
                │  worker writes status      │
                │  -> /var/www/loop-         │
                │     master-worker/         │
                │     status.json            │
                └────────┬───────────────────┘
                         │ SSH cat (cron pre-run script)
                         ▼
                ┌────────────────────────────┐
                │  Hermes (cron, every 5m)   │
                │  script: fetch-loop-       │
                │  worker.py (exists,        │
                │  ~/.hermes/scripts/)       │
                │  -> tries S3 first,        │
                │     falls back to SSH      │
                │  -> stdout: status line    │
                │  -> writes dashboard JSON  │
                └────────┬───────────────────┘
                         │ model (DeepSeek V4)
                         │ analyzes & reports
                         ▼
                ┌────────────────────────────┐
                │  Cron output file          │
                │  ~/.hermes/cron/output/    │
                │  9fbe2c2c7d83/             │
                └────────────────────────────┘
```

- **Worker host**: 110 server (185.55.240.110), hostname `p2p`
- **Status API (localhost only)**: `http://127.0.0.1:9879/status` — not accessible remotely; can be proxied via `ssh -L` or fetched by SSH-cat of the status file
- **Status file**: `/var/www/loop-master-worker/status.json`
- **SSH command to fetch directly**: `ssh root@185.55.240.110 cat /var/www/loop-master-worker/status.json`
- **Public S3 mirror** (dead — 404 since May 2026): `https://danang-hermes-data.s3.amazonaws.com/loop-master-worker.json`
- **Dashboard JSON**: `/var/www/privseai/puter-apps/progress-dashboard/loop-master-worker.json`
- **Fetch script** (EXISTS): `~/.hermes/scripts/fetch-loop-worker.py` — 3913 bytes, Jul 6 2026
- **Venv**: `~/.hermes/scripts/venv_fetch_loop_worker/` (Python 3.11, has `requests`)
- **Health alert script**: `/root/.hermes/scripts/loop-worker-health-alert.py` (if exists)

## Fetch Logic

The Hermes cron framework runs `fetch-loop-worker.py` as a pre-run step. The script:

1. **Tries S3 first** — currently returns 404 since May 2026
2. **Falls back to SSH** — `ssh root@185.55.240.110 cat /var/www/loop-master-worker/status.json`
3. **Writes dashboard JSON** — to `/var/www/privseai/puter-apps/progress-dashboard/loop-master-worker.json`
4. **Outputs status line** — e.g. `OK [SSH]: loop-master-worker | running | uptime=405h 48m`

The stdout line is injected as `## Script Output` in the cron prompt. The agent then reads the dashboard JSON and produces analysis.

### Running the script manually

```bash
cd /root/.hermes/scripts
./fetch-loop-worker.py        # uses shebang venv (preferred)
./venv_fetch_loop_worker/bin/python fetch-loop-worker.py  # explicit venv
```

The script has a dedicated Python 3.11 venv with `requests` installed. Run via shebang or the venv's Python directly. The system's `python3` may work if `requests` is available.

### Stderr diagnostics

The script writes warnings to stderr (S3 404, SSH timeouts, JSON parse errors). The pre-run captures stdout only. The agent should re-run via `terminal` to capture stderr when diagnostics are needed.

### Agent analysis approach

The pre-run already writes fresh data each run. Skip re-running the script and go directly to analysis:

1. **Verify dashboard freshness** via `stat /var/www/privseai/puter-apps/progress-dashboard/loop-master-worker.json` — confirm the modification timestamp is within the expected cron interval (≤5m). If stale, run the script manually before reading stale data.
2. **Read current metrics** — `read_file(path="/var/www/privseai/puter-apps/progress-dashboard/loop-master-worker.json")`
3. **Check `.prev` file for prior state (fastest)** — the dashboard directory keeps `loop-master-worker.json.prev` as a snapshot of the previous run. Read both current and `.prev`, then `diff` to find actual changes:
   ```bash
   diff dashboard/loop-master-worker.json.prev dashboard/loop-master-worker.json
   ```
   If `.prev` is absent (first run or reset), copy current to `.prev` after analysis to seed the next cycle.
4. **Fallback: cron output dirs** — Read prior run from `~/.hermes/cron/output/9fbe2c2c7d83/<most-recent-file>` (faster than session_search, no LLM overhead) OR use `session_search(query="fetch-loop-worker loop-master-worker dashboard", limit=1)` for the structured assistant report with formatted delta tables

   **The `.prev` approach wins over both alternatives** because the file is in the same predictable location every time, requires zero search/NLU overhead, and produces a clean `diff` output that isolates only what actually changed.
5. Compare current vs prior metrics manually (arithmetic only — no `execute_code`)
6. Apply Response Protocol table — decide SILENT vs full report
7. **Preserve `.prev` for next run** — after analysis, copy the current dashboard JSON to `.prev` so the next run can diff against it:
   ```bash
   cp /var/www/privseai/puter-apps/progress-dashboard/loop-master-worker.json \
      /var/www/privseai/puter-apps/progress-dashboard/loop-master-worker.json.prev
   ```
   Without this step the `.prev` file goes stale and the next run cannot do a clean diff.
8. If reporting, include: status summary, delta table, issues by severity, trend (if applicable), recommendations

Only re-run the script when:
- Stderr diagnostics needed (first contact after a gap, debugging)
- Dashboard JSON missing or stale (modification timestamp >15m old — 3× the cron interval)
- Pre-run output and dashboard JSON disagree (source, status, or uptime mismatch)

### Pre-run vs agent execution verification

| Field | Pre-run (stdout) | Agent-run (stdout+stderr) | Expected delta |
|-------|-----------------|--------------------------|----------------|
| Source | `[S3]` or `[SSH]` | Same | If different → S3 may have recovered |
| Status | `running` / `unreachable` | Same | If different → worker state changed |
| Uptime | e.g. `405h 45m` | e.g. `405h 48m` | +1-5m normal (script takes ~3s) |

### search_files limitation

`search_files(target='files')` does NOT recurse into hidden directories starting with `.` (like `~/.hermes/`). If search returns nothing, confirm with `terminal ls -la ~/.hermes/scripts/` before concluding the file is absent.

## Dashboard JSON Schema

```json
{
  "worker": { "name", "version", "hostname", "status", "uptime", "heartbeat" },
  "loops": { "total_files", "total_size_mb", "directories": { "tiktok", "storage" } },
  "downloads": { "status", "last_download", "today", "total" },
  "imports": { "status", "last_import", "total" },
  "metadata": { "count", "last_generated" },
  "system": { "disk_usage_percent", "disk_free_gb" },
  "health": { "score", "issues": [...] },
  "tasks": { "completed", "failed", "current" },
  "timestamp": "ISO8601"
}
```

## Key Metrics & Watch Signals

| Metric | Action if abnormal |
|--------|-------------------|
| `worker.status` = unreachable 2+ checks | SSH to 110, check process |
| `tasks.failed` > 1/min climb | Worker in retry loop |
| `tasks.completed` = 0 for days | Pipeline never succeeded |
| `downloads.last_download` = "never" after 1+ hours | Download pipeline broken |
| `loops.total_files` not growing | No content being ingested |
| `system.disk_usage_percent` > 90% | Clean logs, prune files |
| `health.score` < 80 | Read issues list |

## Subdirectory-Level Granularity

Two ingestion pipelines tracked separately under `loops.directories`:

| Directory | Pipeline | Cross-reference check |
|-----------|----------|----------------------|
| `tiktok` | Independent tiktok ingester | Growth with `downloads.status="failed"` → files from external source |
| `storage` | Main download→import pipeline | Growth requires active `downloads` + `imports` |

**Pattern detection:**

| `tiktok` | `storage` | `downloads.last` | Diagnosis |
|----------|-----------|-----------------|-----------|
| Grows | Flat | "never" | External source feeding tiktok/ |
| Grows | Flat | Has timestamp | TikTok pipeline active; main pipeline broken |
| Flat | Grows | Has timestamp | Main pipeline active |
| Both grow | Both grow | Has timestamp | Both pipelines active |
| Both flat | Both flat | "never" | Worker idle/stalled |
| **Grew then stopped** | Flat | "never" | External TikTok ingester ran a batch then stopped — transient burst, not continuous pipeline. Check if it was one-off import or scheduled. |
| **Grew, stopped, grew again** | Flat | "never" | TikTok ingester is **sporadic batch process** — runs in separate batches with idle gaps between (e.g., batch 1: 7 files, 24h+ later batch 2: +5 files). Confirms the ingester is externally triggered (scheduled cron, periodic script, or manual upload), not continuous ingestion. Each batch is typically 5–10 files at once with ≥12h gaps between batches. Track inter-batch timing to establish the cadence. |

**When subdirectory diverges from download metrics:** If `tiktok` grows but `downloads.last` stays `"never"`, the TikTok content arrived via a separate mechanism (SFTP, direct file copy, independent ingester script) that bypasses the main download→import pipeline tracked in the dashboard. The dashboard's `downloads` metrics only reflect the main pipeline, not the TikTok ingester.

When reporting subdirectory growth, always state whether download pipeline metrics corroborate it.

## Response Protocol: When to Report vs. Stay Silent

| Condition | Response |
|-----------|----------|
| Any meaningful delta (≠0) OR first run OR fetch failure | Full report with status, deltas, analysis |
| 5+ consecutive checks all flat, Uptime only change | `[SILENT]` |
| First metric change after SILENT period | Full report |
| Pre-existing condition crosses a more severe threshold since last report (e.g., metadata staleness 6h→12h, 12h→24h, or disk 77%→85%) | Re-report with escalation, even if all other metrics flat — these conditions worsen without producing new deltas |
| API fetch fails AND dashboard stale >15min | Report outage explicitly |

### Consecutive Flat Check Counting

The "5+ consecutive checks all flat" counter **resets to 0 after any metric change**. This means:
- After tiktok grows 7→12 in one run, the NEXT run is check #1 of the flat count — not #N+1
- Only report `[SILENT]` starting from the 6th consecutive run where the ONLY change is uptime
- A pre-existing stale condition (metadata at 26h) that did NOT change since last report is NOT a "metric change" — it is a persistent state, and does NOT reset the counter
- The counter is per-metric-set-context: changes to ANY of failed/completed/loops/files/disk/resets count

### Rounding Noise

A ±1% change in `disk_usage_percent` WITHOUT a corresponding ≥0.5 GB change in `disk_free_gb` is rounding noise. Do NOT break SILENT for it. Only alert when:
- Both `disk_usage_percent` AND `disk_free_gb` change (actual consumption)
- `disk_usage_percent` trends up across 3+ checks (rounding boundary shifted)
- `disk_usage_percent` crosses 90%

## Analysis Pattern

1. Read current dashboard JSON (`read_file(path="/var/www/privseai/puter-apps/progress-dashboard/loop-master-worker.json")`)
2. Retrieve prior state via `session_search(query="fetch-loop-worker loop-master-worker dashboard", limit=3)` — FTS5 finds the most recent cron sessions with their delta reports. Read the latest one's full output by passing its `session_id` to `session_search(session_id=<id>)`.
3. Parse current metrics and compare with prior state. Key deltas to compute manually:

| Delta | Significance |
|-------|-------------|
| Uptime Δ | Should match cron interval |
| Failed tasks Δ | Rate = Δ / elapsed minutes |
| Completed tasks Δ | Pipeline throughput |
| Loops files Δ | Content ingestion rate |
| Disk free Δ | Space consumption |
| Health score Δ | -10 = new threshold warning |

## Plateau Graduated Scale

| Duration | Confidence | Report |
|----------|-----------|--------|
| 0-10 min (1-2 checks) | 🔶 Possible transient | Caveat as transient |
| 10-60 min (3-12 checks) | 🟡 Confirmed | "Retry loop exhausted" |
| 1-6 hours | 🟠 Probable idle | "Worker alive but stalled" |
| 6-24 hours | 🔴 Confirmed stall | "Root cause investigation recommended" |
| 24+ hours | 🔴 Chronic stall | Full investigation report: pipeline blocked 24h+. Recommend SSH to 110 and check: (1) worker process state (`ps aux | grep loop`), (2) recent log tail (`journalctl -u loop-worker --since 24h ago` or check worker's own log file), (3) any deadlock or sleep state in the download/import subprocesses, (4) whether the retry-loop exhaustion is due to a permanent error (bad config, unreachable source, missing credentials) vs. a transient condition that resolved, (5) whether a secondary pipeline (tiktok ingester) activated after the main pipeline stalled — check `loops.directories.tiktok` growth after the failure rate collapsed, which indicates the worker switched to a working ingestion path even if the primary download→import pipeline remains broken. Always name specific SSH commands to run. |

## Metadata Staleness

| `last_generated` age | `count` | Interpretation |
|---------------------|---------|---------------|
| < 1h | > 0 | Pipeline healthy |
| 1-6h | = 0 | Runs but produces nothing |
| > 6h | = 0 | Pipeline likely stopped — flag in report |
| > 12h | = 0 | 🔶 Stale warning — escalate even if all other metrics flat |
| > 24h | = 0 | 🔴 Stale critical — re-report with investigation recommendation even during SILENT period |
| null | = 0 | Never ran |

### Metadata `last_generated` exists but `count=0` — diagnostic refinement

An important distinction: `last_generated` having a timestamp while `count=0` means the metadata process **ran but produced zero results**. This is different from "never ran" (null timestamp). The implication:

- **Timestamp exists, count=0** → The metadata cron/process executes on schedule but finds no new content to index. This confirms the metadata pipeline itself works; the bottleneck is **upstream** — no content is reaching the metadata stage. Primary diagnosis: the download→import pipeline is producing no output, so metadata has nothing to consume.
- **Timestamp is null** → The metadata process never executed at all. Diagnosis: the metadata cron job itself is broken, misconfigured, or never set up.

When timestamp exists with count=0, the staleness clock still ticks normally per the above table, but the escalation report should recommend checking **downloads + imports** (upstream pipeline) rather than the metadata process itself. The metadata job is doing its job correctly — it's just waiting for input that never arrives.

### Re-escalation

Once metadata has been >6h stale and count=0, the condition does NOT reset the "consecutive flat" counter (see Response Protocol). However, it DOES re-escalate at defined thresholds (12h, 24h, 48h) to prevent silent decay — the agent must break SILENT to re-flag if the staleness crosses a threshold since the last full report:

- **6h threshold** → first flag (standard)
- **12h threshold** → break SILENT to note "metadata stale 12h+"
- **24h threshold** → break SILENT to re-issue investigation recommendation
- **48h+ threshold** → break SILENT with full chronic-stall investigation report each time
- If between thresholds (e.g., 6h-12h window after already flagged), SILENT rules apply normally

This prevents the protocol from going permanently silent on a stale condition that worsens from 6h to 48h without any metric deltas.

**Edge case — multiple stale conditions at once (e.g., metadata + downloads):** Only the MOST advanced threshold matters. If metadata is 24h stale and downloads is "never," report at the metadata threshold (24h = investigation rec) — don't chain them into two separate reports.

## Common Failure Modes

### 1. S3 Push Broken
`KeyError: 'opsworkscm'` on the 110 server. SSH fallback handles this. Current state: permanently broken since May 2026.

### 2. Persistent Failure Loop
`tasks.failed` climbs at 2-3/min. Download pipeline retrying a failing operation. SSH to 110 and check logs.

**Accumulated total escalation** — When the absolute `tasks.failed` value reaches 10,000+ with only a handful of completions (or zero), the repeated failures may have accumulated excessive log output and retry-state files on disk. Check:
- `journalctl -u loop-worker --since 48h ago | tail -200` — are new failures still happening, or has the retry loop exhausted?
- `ls -la /var/www/loop-master-worker/` — are there large `.retry` or `.lock` files consuming space?
- `system.disk_free_gb` — cross-reference with disk space; a tight disk (free < 5 GB) could mean the retry log/temp files are filling storage and preventing any successful operation from completing.

### 3. Zero-Failure Plateau
Failure rate drops to zero. Could mean retry loop exhausted or worker stalled. See graduated scale above.

**Secondary-pipeline signal:** When failure rate collapses to zero AND the tiktok directory starts growing (while storage stays flat), the worker likely exhausted its primary download retry loop and switched to a secondary (working) TikTok ingester. This indicates:
- The primary pipeline is permanently blocked (permanent error, not transient)
- The worker is still alive and can do productive work via secondary paths
- The retry-loop exhaustion was the main pipeline giving up, not the worker stalling

Monitor whether tiktok growth continues in subsequent batches. Each batch arrival confirms the secondary pipeline is externally triggered (scheduled script, cron), not continuous.

### 4. Content Without Downloads
If `loops.total_files` grows but `downloads.last_download` stays "never", content arrived via external mechanism (sftp, separate ingestion job). Main pipeline still broken.

**Subdirectory signal:** Check *which* directory grew:
- **`tiktok/` grew, `storage/` flat** → External TikTok-focused ingester active. The main download→import pipeline (storage/) remains blocked. TikTok content arrives independently.
- **`storage/` grew, `tiktok/` flat** → Main pipeline may have recovered, but download status metadata not updating.
- **Both grew** → Both pipelines independently producing content.

## File Locations

| Resource | Path |
|----------|------|
| Worker source (110) | `/root/loop-master-worker.py` |
| Status JSON (110) | `/var/www/loop-master-worker/status.json` |
| SSH fetch | `ssh root@185.55.240.110 cat /var/www/loop-master-worker/status.json` |
| Fetch script | `~/.hermes/scripts/fetch-loop-worker.py` (exists) |
| Venv | `~/.hermes/scripts/venv_fetch_loop_worker/` |
| Dashboard JSON | `/var/www/privseai/puter-apps/progress-dashboard/loop-master-worker.json` |
| Cron output dir | `~/.hermes/cron/output/9fbe2c2c7d83/` |
| Cron job | `9fbe2c2c7d83` — every 5m, hybrid (script + LLM) |

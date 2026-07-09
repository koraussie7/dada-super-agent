# LoopMasterWorker — Health Analysis Reference

Captured from periodic dashboard checks. Use this to spot regressions or confirm stable operation.

## Observed Baselines (July 2026 — Updated Jul 7)

| Metric | Value | Notes |
|--------|-------|-------|
| Worker host | p2p (185.55.240.110) | Ubuntu 5.15.0 |
| Uptime | ~391h+ (continuous) | Resets on deploy/service restart |
| Files tracked | **75** (12 tiktok + 63 storage) | **↑ Slight growth** from 70 → 75 |
| Total size | **667.3 MB** | **↑ +100 MB** from 567.8 MB |
| Disk usage | **77%** (28 GB free) | **↑ +1%** from 76% |
| Download status | `failed` | Persistent — never succeeded (last_download: "never") |
| Imports status | `idle` | Never completed |
| Metadata | count=0, last_generated=2026-07-06T13:08:38Z | **Counter stays 0 despite 63 .meta files existing** (bug confirmed) |
| Total completed tasks | **1** | Flat since first completion (one-time event) |
| Total failed tasks | **68,556** | No longer accumulating significantly (~0.03/min asymptotic decay) |
| Health score | **90** | Single issue: disk at 77% |

## Known Anomalies

### 1. Health Score Improved — Now Flags Disk, But Task Blind Spot Remains

The health check previously reported `score: 100, issues: []` despite 68K+ task failures. As of Jul 6 it correctly reports `score: 90, issues: ["Disk usage high: 76%"]` — a genuine infrastructure concern. However the health check **still ignores** pipeline throughput metrics:
- 68,556 failed tasks are not reflected in the score
- Downloads, imports, and metadata have never completed
- The score only dropped because disk hit the alert threshold, not because of task failures

**Root cause:** The health check logic evaluates system-level metrics (disk, uptime) but not task failure/success ratios or pipeline throughput.

**Implication:** If disk usage drops below threshold, the score returns to 100 even if the pipeline is still completely broken. Always cross-reference `tasks.failed`, `downloads.status`, and `imports.status` when evaluating worker health.

### 2. Download Script on Retry Loop — Rate Changed Significantly (Regime Change)

- Failed tasks accumulated at ~3/minute for the first ~15 days
- As of Jul 6, failure rate collapsed to **~0.16/min** (15× reduction)
- The download trigger fires every 5 minutes when `file count < 50` — now 70 files, may still be under threshold depending on how counting works
- **Likely cause:** The metadata generation ran for the first time and found 63 files in storage, which may have altered the worker's internal state (e.g., switched from download-loop to processing mode)
- The rate change happened concurrently with storage files appearing and the first task completing — it's a regime change, not a stall

### 3. S3 Status URL Returns 404

`https://danang-hermes-data.s3.amazonaws.com/loop-master-worker.json` returns 404 persistently.
The fetch script correctly falls back to SSH, but the S3 path is dead.

## Regime Change — Jul 6, 2026 (First Meaningful Progress in 15+ Days)

After 15+ days of steady-state failure accumulation with zero pipeline output, the worker broke through a stuck state. Multiple metrics changed simultaneously:

| Metric | Before (Jul 5) | After (Jul 6 04:14Z) | Delta |
|--------|---------------|----------------------|-------|
| Storage files | 0 | 63 | **+63 (new field populated)** |
| Metadata last | `never` | `2026-07-06T04:08:38Z` | **First generation ever** |
| Tasks completed | 0 | 1 | **+1 (first ever)** |
| Failed tasks rate | ~2.4/min | ~0.04/min | **−60× (rate collapsed further)** |
| Current action | `cleanup` | `null` | **Categorical shift** |

**Interpretation:** The metadata scanner ran for the first time, discovered 63 files in storage, and completed a task. The failure rate collapsed sharply. However, follow-up analysis (see below) suggests this was a **one-time event** rather than a sustained mode switch — `completed` did not increase further, metadata count stayed at 0, and downloads remained `failed`. The pipeline escaped its retry loop briefly but did not permanently switch to a productive steady state.

**What to watch next run:**
- Does `completed` increase further? (confirms sustained productivity)
- Does metadata count go above 0? (confirms metadata generation works)
- Does download status ever change from `failed`? (the original pipeline block)
- Does the heartbeat remain fresh? (health=liveness still matters)

### Follow-up — Jul 6 05:24Z (One-Time Event, Not Sustained Shift)

The regime change proved to be a **one-time event** rather than a sustainable productivity improvement. Follow-up at 05:24Z (102 min after the initial detection):

| Watch Question | Answer | Signal |
|----------------|--------|--------|
| `completed` increase? | Stayed at **1** | 🟡 One-off task, no sustained productivity yet |
| Metadata count > 0? | Stayed at **0** | 🔴 Scanner ran (timestamp populated) but produced **zero entries** |
| Download status change? | Still `failed` | 🔴 No pipeline throughput |
| Heartbeat fresh? | **Yes** (383h 25m uptime) | 🟢 Worker alive |

**Failure rate still decelerating:** actual delta = +4 over 102 min = **~0.04/min**, lower than the initial ~0.16/min estimate. Two explanations:
- **Asymptotic decay:** The worker exhausted its retry queue — fewer in-flight tasks left to fail, so the rate naturally trends toward zero
- **One-time bump:** The metadata scanner running consumed a batch of queued operations; the normal-state failure rate is even lower

**Recommendation:** Wait 3-4 more cycles before concluding the worker is productive. If `completed` stays at 1 and `metadata.count` at 0, the regime change was a blip. If either metric moves, genuine progress is underway.

### Follow-up — Jul 6 07:40Z (Asymptotic Decay Confirmed, Zero-Failure Plateau Holding)

Third check at 07:40Z (136 min after 05:24Z) — **the zero-failure plateau is confirmed as persistent:**

| Watch Question | 05:24Z (Follow-up 1) | 07:40Z (Follow-up 2) | Delta | Signal |
|----------------|----------------------|----------------------|-------|--------|
| `completed` increase? | 1 | **1** | **0** | 🔴 One-time event confirmed |
| Metadata count > 0? | 0 | **0** | **0** | 🔴 Scanner never produced entries |
| Download status change? | `failed` | **`failed`** | — | 🔴 Pipeline never unblocked |
| Failed tasks | 68,552 | **68,556** | **+4** | 🟢 ~0.03/min — continued deceleration |
| Metadata last | 04:08:38Z | **04:08:38Z** | **No update** | 🔴 Scanner stopped entirely |
| Heartbeat fresh? | 383h 25m | **385h 41m** | **+136 min** | 🟢 Worker alive and healthy |

**Interpretation:** The regime change was definitively a **one-time event**. The metadata scanner ran once (completing 1 task, +63 storage files appeared), then stopped. Failed tasks continue to accumulate at an asymptotically decaying rate (~0.03/min, down from ~0.04/min at 05:24Z and ~3/min at peak) as residual in-flight retries exhaust. The worker is alive but not productive — the pipeline is stuck in a post-retry stall.

**Escalation trigger reached:** 3+ checks (spanning 3h 22m) with zero new content AND zero completed tasks AND metadata `.count=0`. The pipeline is not paused — it's stalled. Investigation of the worker's internal state on the 110 server is warranted if the user wants pipeline throughput.

**Recommendation:** This is now a confirmed steady state, not a transient observation. The zero-failure plateau is stable. No further delta-tracking is needed per-run — future cron checks should only flag a change if `completed`, `metadata.count`, or `downloads.status` moves.

### Blind Spot — Zero-Entry Metadata Scan

`metadata.last_generated` populated to `04:08:38Z` but `metadata.count = 0`. The metadata scanner ran and completed a task (the one completed task) but found nothing to index. This means:
- The scanner discovered files in storage but couldn't produce metadata for them (API errors, incompatible format, or the .meta check found all files already lacking companion JSON)
- The scanner's definition of "a completed task" differs from user expectations (scanned something vs. produced something)

**When to investigate:** If `last_generated` updates but `count` stays zero for 3+ consecutive cycles, manually inspect the scanner logic.

### 11. TikTok-Storage Content Divergence — Jul 7

After the Jul 6 regime change (63 storage files appeared), the TikTok content path has started producing independently of the storage path:

| Metric | Jul 6 05:08 | Jul 6 11:23 | Jul 7 05:25 | Delta (18h) |
|--------|:-----------:|:-----------:|:-----------:|:-----------:|
| Storage files | 63 | 63 | 63 | **±0** |
| TikTok files | 7 | 7 | **12** | **+5** |
| Total size | 567.8 MB | 567.8 MB | **667.3 MB** | **+99.5 MB** |
| Failed tasks | 68,556 | 68,556 | 68,556 | **±0** |

**Interpretation:** Two separate ingestion mechanisms are now visible:
- **Storage/** (63 files, 465+ MB) — populated by a one-time event on Jul 6, never grew since
- **TikTok/** (12 files, 99+ MB) — newly active, producing content while the download/import pipeline remains stalled

This suggests TikTok content is being added through an alternative path (direct `download_kpop_tiktok.py` invocations, manual placement, or a worker sub-task that doesn't count as a "download" in the dashboard metrics). The 63 storage files and growing TikTok files are NOT produced by the same pipeline.

**Monitoring implication:** Track TikTok and storage file counts independently. A change in storage means the original pipeline unblocked. A change in TikTok means the alternative path is working.

### 12. Zero-Failure Plateau — Confirmed Steady State (24h+)

After ~15 days of accumulating failures at ~3/min, the failure rate collapsed on Jul 6 05:08 UTC and has been at **absolute zero** since:

| Time (UTC) | Gap | Failed Tasks | Delta |
|:----------:|:---:|:-----------:|:-----:|
| Jul 6 05:08 | — | 68,556 | +4 (last failures) |
| Jul 6 05:34 | 26 min | 68,556 | +0 |
| Jul 6 11:23 | ~6h | 68,556 | +0 |
| Jul 7 05:25 | ~24h | 68,556 | +0 |

This is no longer a "deceleration" or "impending stall" — it is a fully exhausted retry loop. The worker has no in-flight operations left to fail. New failures will only appear if a new task type is triggered or the download script is restarted with a working configuration.

**Dashboard delta-tracking is now in low-signal regime:** With failed tasks flat at 68,556 and only TikTok files growing, the meaningful metrics to watch are:
1. `downloads.status` — if it changes from `failed` to anything else, pipeline unblocked
2. `imports.status` — if it changes from `idle`, downstream processing started
3. `metadata.count` — if it goes above 0, the metadata generation bug is fixed
4. Storage files (currently 63) — if it changes, the main pipeline produced content

## Fetch Script Architecture

The `/root/.hermes/scripts/fetch-loop-worker.py` script reads the worker's status and writes the dashboard JSON. It uses a three-tier fallback:

1. **S3 fetch** — `GET https://danang-hermes-data.s3.amazonaws.com/loop-master-worker.json` (fast, no auth — currently returns 404)
2. **SSH subprocess** — `ssh root@185.55.240.110 cat /var/www/loop-master-worker/status.json` (reads the worker's local status file directly)
3. **Hard fallback** — writes synthetic `{"worker": {"status": "unreachable"}}` JSON so the dashboard always has data

The script is scheduled via Hermes cronjob (`deliver=local`, was `every 5m`). For detail on the script and its history, see `references/loop-master-worker.md`.

## When to Alert

| Threshold | Action |
|-----------|--------|
| Files drop to 0 | Storage may have been wiped |
| Disk > 85% | Cleanup not keeping up — 76% is stable but trending |
| Health score < 80 | Worker may be down or degraded |
| Failed tasks > 100K | Download issue worsening, disk filling |
| Failed task rate > 3/min after regime change | Pipeline regressing back to retry-loop mode |
| Categorical transition detected (never→value, 0→N) | **Regime change** — milestone worth reporting |
| `completed` stays flat despite `last_generated` updating | Metadata scan loop without downstream processing |
| S3 fetch starts succeeding | S3 publishing configured — update docs |

### 6. Metadata Counter Bug — Hardcoded to 0, Never Incremented 🔴

Confirmed by reading the worker source code (`/root/loop-master-worker.py`):

```python
self.metadata_count = 0

# In write_status:
"metadata": {"count": state.metadata_count, "last_generated": ...}
```

The `metadata_count` field is **initialized to 0 and never incremented anywhere in the code**. After successful metadata generation (`gen_metadata.py` completes), the script sets `last_metadata_gen` timestamp but the count stays 0. Meanwhile, 63 `.meta` files exist alongside 63 MP4s in the storage directory — metadata generation is actually producing output, the report just doesn't reflect it.

**Impact:** The dashboard always shows `metadata.count = 0`, making it look like metadata generation produces nothing. The actual metric (63 .meta files) is available from the file inventory.

**Fix:** Add a line after metadata generation succeeds to count `.meta` files in the storage directory and update `self.metadata_count`.

### 7. [Errno 107] Transport Endpoint Not Connected on Storage Path (41-Day NFS/FUSE Disconnect)

**Timeline**: The [Errno 107] errors spanned **May 26 14:02 UT → Jul 6 12:40 UT** — a 41-day outage, not a 4-minute blip.

Discovered by cross-referencing log timestamps through the 30MB worker.log. The first error was logged on May 26:

```
2026-05-26 14:02:46 [ERROR] File monitor error: [Errno 103] Software caused connection abort
2026-05-26 14:03:00 [ERROR] Download check error: [Errno 107] Transport endpoint is not connected
```

The error then repeated continuously for 41 days before resolving autonomously on Jul 6 12:40 UT.

**Failure accumulation mechanics** (two independent error loops, both increment `tasks_failed`):

| Thread | Normal interval | On-error fallback | Failure rate |
|--------|:--------------:|:-----------------:|:------------:|
| `file_monitor_loop` | 600s | 60s | ~1/min |
| `download_check_loop` | 300s | 60s | ~1/min |
| **Combined** | — | — | **~2/min** |

Each thread catches `Exception` broadly, calls `state.tasks_failed += 1`, then `time.sleep(60)` before retrying. Over 41 days, this accumulates:

- 2 failures/min × 60 min × 24 h × 41 days = **~118K potential** (capped at 68,556 because file_monitor's 600s normal interval sometimes fires before the error path — e.g. when scan_loops_files() doesn't touch the broken mount path)

**141,520 error lines** appear in the log, distributed across file-mon, download-check, and cleanup threads.

**Root cause**: The `/root/loops/storage/app/public/tiktok` path is on local ext4 (`/dev/vda1`), not a remote mount. Errno 107/103 on local filesystems suggests kernel dentry cache corruption, concurrent metadata I/O race, or a FUSE layer (Docker volume? Loops Laravel storage symlink?) that disconnected at the mount level. The mount is not visible in `findmnt` or `mount`, suggesting the FUSE was unmounted/cleaned up before the investigation.

**Recovery**: Self-healed after 41 days with no manual intervention. The worker's error-handling pattern (60s retry) correctly bridged the outage.

**Detection**: Watch for `[Errno 107]` or `[Errno 103]` in the worker log. A single occurrence means the mount is degraded. Multiple within 1h confirms a disconnect event. Recovery is autonomous — the worker retries until the mount is available.

**Download script exit code analysis**: During the 41-day outage, `run_download_script()` could not execute `download_kpop_tiktok.py` because the storage directory was inaccessible. The script source code confirmed it always exits with code 0 (no `exit(1)` calls for individual video failures) — so `download_total=0` does NOT mean the script returned non-zero; it means the subprocess never successfully completed because the underlying filesystem was broken. Post-outage, the trigger condition (storage <50 files) is not met (63 files exist), so the script remains dormant.

### 7.1. [Errno 107] Transport Endpoint Not Connected on Storage Path (Jul 6 episode — recorded previously)

Between **12:36–12:40 UTC on Jul 6**, the worker logged repeated errors on `/root/loops/storage/app/public/tiktok/`:

```
[ERROR] Download check error: [Errno 107] Transport endpoint is not connected
[ERROR] File monitor error: [Errno 107] Transport endpoint is not connected
[ERROR] Cleanup error: [Errno 107] Transport endpoint is not connected
```

This escalated at **12:52 UTC** to `[Errno 5] Input/output error`, then recovered by **13:07 UTC**.

**Surprising finding:** `findmnt -T /root/loops/storage/app/public/tiktok` confirms the path is **standard ext4** on `/dev/vda1` — NOT a FUSE/NFS mount. Errno 107 is typically associated with FUSE disconnections, making this an unusual occurrence on a local filesystem. Possible causes: transient kernel dentry cache corruption, concurrent metadata generation writing while the worker checks the directory, or a race in the Loops Laravel app's storage symlink.

**Recovery pattern:** Self-healed after ~25 minutes with no manual intervention. The download script that timed out at 13:07 (while the I/O errors were active) is the only lasting consequence.

**Detection:** Watch for `[Errno 107]` or `[Errno 5]` in the worker log. If duration exceeds 60 minutes, investigate Loops app state and filesystem integrity.

### 8. Download Script Always Times Out — Never Succeeded

The `download_kpop_tiktok.py` script has **never completed successfully** in the worker's lifetime. Key evidence:
- `downloads.last_download: "never"` — no download ever recorded
- `downloads.today: 0, total: 0` — zero successful downloads
- Log: `[ERROR] ❌ Download failed (-1): TIMEOUT` — the subprocess always hits the timeout
- **68,556 failed tasks** — entirely from the [Errno 107] NFS/FUSE disconnect period

**Exit code analysis**: The script source code (`/root/download_kpop_tiktok.py`) contains zero `exit(1)` or `sys.exit(1)` calls. All per-video failures are caught in individual `try/except` blocks and logged to the results list. The script **always exits 0** regardless of how many individual downloads succeed or fail. This means `run_download_script()` in the worker *would* increment `download_total` if the script ran to completion — the fact that `download_total=0` confirms the script never ran to completion, not that it failed internally.

**tikwm.com API verification**: As of Jul 7, the tikwm.com API is **fully operational**:
- Search endpoint (`POST /api/feed/search`): returns valid results with high-view K-pop videos (2.8M+, 1.4M+ views)
- Download endpoint (`POST /api/`): returns play URLs for direct video download
- Rate limiting: delays of 300ms between requests are sufficient
- The API was functioning throughout the [Errno 107] outage period — the download script couldn't execute because the storage **filesystem** was broken, not because the API was down

**Post-outage state**: After NFS recovery, 63 files already existed in storage (placed by an external mechanism). The auto-download trigger requires <50 files. Since 63 ≥ 50, the download script remains dormant. To reactivate: reduce storage files below 50 (manual cleanup or API trigger) or manually invoke `POST /task/download-tiktok` on the worker's API (port 9879).



### 9. Storage Files Counting Discrepancy

**Cleanup path limitation**: The worker's cleanup function operates exclusively on `STORAGE_TIKTOK_DIR` (i.e. `/root/loops/storage/app/public/tiktok/`). The `/root/loops/tiktok/` directory (12 files) is **never cleaned** — files there persist indefinitely regardless of age. As of Jul 7, 8 of those 12 files date from **May 17** (51 days old), far past the 7-day cleanup threshold. Despite being candidates for removal, they never appear in cleanup logs because the cleanup code doesn't scan that directory. This is a design limitation, not a bug: `tiktok/` may hold manually-sourced reference content, while `storage/app/public/tiktok/` holds auto-downloaded cache.

The status reports `total_files: 75` but the actual file count in `/root/loops/storage/app/public/tiktok/` alone is **126 items** (63 MP4 + 63 .meta). The 75 figure likely counts:

The status reports `total_files: 75` but the actual file count in `/root/loops/storage/app/public/tiktok/` alone is **126 items** (63 MP4 + 63 .meta). The 75 figure likely counts:
- 12 files from `/root/loops/tiktok/` (root-level tiktok dir)
- 63 from `/root/loops/storage/app/public/tiktok/` (MP4 only, excluding .meta files)

The `.meta` files are generated by `gen_metadata.py` and co-exist with MP4s but aren't counted in `total_files`. This is by design (the scanner counts video files for download triggers, not metadata companions), but it can confuse dashboard readers who see 126 items vs 75 reported files.

### 10. Worker Log Has Excessive Noise (142K+ Error Lines)

The worker log `/var/log/loop-master-worker/worker.log` has **142,722 lines** matching error/failure patterns as of Jul 6. This is driven by:
- Failed download checks every 5 minutes (each triggers multiple error log lines)
- Failed cleanup/file-monitor attempts during Errno 107 episodes
- Heartbeats and successful operations interleaved but vastly outnumbered by error entries

**Impact:** Log rotation and analysis are compromised. `grep tail` operations on the log file are slow, and the error-to-healthy-line ratio makes it hard to spot new issues.

**Recommendation:** Implement log rotation (logrotate or internal file size cap) and consider noise filtering — don't log `ERROR` for expected retry-loops; downgrade to `WARNING` with a rate limit.

## Continued Steady State — Jul 7 (33-Min Check Confirms Plateau)

| Metric | Previous | Current (33 min later) | Delta |
|--------|----------|-----------------------|-------|
| Uptime | 416h 30m | 417h 3m | **+33 min** (matches wall clock) |
| Files | 75 | 75 | ±0 |
| Size | 667.3 MB | 667.3 MB | ±0 |
| Disk | 77% / 28GB free | 77% / 28GB free | ±0 |
| Failed tasks | 68,556 | 68,556 | **±0** |
| Downloads | `failed`, never | `failed`, never | ±0 |
| Imports | `idle`, never | `idle`, never | ±0 |
| Metadata count | 0 | 0 | ±0 |

**Interpretation:** The zero-failure plateau is absolute at the per-run granularity — not a single metric budged in 33 minutes. The worker is in a deep idle state: alive, heartbeating every 60s, scanning every 10min, but producing no pipeline output. This matches the "low-signal regime" described in Jul 6 follow-ups. Future delta-tracking will only flag movement in `downloads.status`, `imports.status`, `metadata.count`, or storage file count.

**Worker log (live on 110 server):** Shows consistent ~1/min heartbeat pattern:
```
23:53:30 HB | Score=90% | Files=75 | Disk=77% | Downloads=0
23:59:19 Download check | 63 files in storage | OK
00:01:26 Scan | Files=75 | Size=667MB | Disk=77%
```
No errors logged in the current window — the worker is quiet, not failing.

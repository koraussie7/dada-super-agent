---
name: cronjob-management
description: "Manage Hermes cron jobs safely — deliver targets, lifecycle, chat-spam prevention, and per-job-type defaults. This skill is NOT about systemd daemons (see background-service-worker) or SSH-distributed jobs (see multi-server-worker-farm). It covers the Hermes-specific cronjob tool."
version: 1.16.0
metadata:
  hermes:
    tags: [cron, scheduling, automation, lifecycle, safety]
    related_skills: [background-service-worker, multi-server-worker-farm, autonomous-ai-agents, hermes-agent]
---

# Cron Job Management

## When to Use

Use `cronjob(action='create')` for:
- Recurring data collection, monitoring, or reporting
- Periodic build/deploy workflows
- Watchdog scripts (with `no_agent=True`)
- Any task that needs to run on a schedule without human intervention

Do NOT use cron jobs for:
- One-shot tasks (use `delegate_task` instead)
- Long-running daemons (use `background-service-worker` + systemd)
- Interactive debugging sessions

## The Deliver Target — Critical Safety Rule 🚨

The `deliver` parameter is the #1 cause of user frustration. It controls WHERE the cron job's output is sent.

| Value | Behavior | Safe for high-freq? |
|-------|----------|---------------------|
| `"origin"` (default) | Sends to the current chat/channel where the job was created | ❌ No |
| `"local"` | Saves only, no delivery to user | ✅ Yes |
| `"telegram:chat_id:thread_id"` | Explicit destination | ✅ If intentional |
| `"all"` | Fan-out to every connected channel | ⚠️ Rarely |

**Rule:** Jobs running more frequently than every 60 minutes MUST use `deliver="local"` (or an explicit target that the user explicitly asked for). The default `"origin"` sends every run's output as a message to the user's chat — a job every 30 minutes produces 48 messages a day.

**Exception:** User-facing reports the user explicitly requested (e.g., "tell me every hour if the server is down") can use `"origin"`. But even then, consider `deliver="local"` + a separate summary job.

### TeamChat / API destination trap

If the origin chat is a teamchat (HTTP API-based chat like `/teamchat/api/messages`), `deliver="origin"` posts EACH run's output as a separate message to the teamchat. Multiple worker jobs running hourly will quickly flood the chat with dozens of automated reports, burying user messages.

**Always** verify the deliver target when:
- The user hasn't explicitly asked for chat delivery
- Multiple cron jobs exist (they compound)
- The job produces verbose output (system reports, code analysis, etc.)

## Job Lifecycle

```
CREATE ──→ PAUSE ──→ RESUME ──→ REMOVE
  │                                   
  └──→ UPDATE (change schedule, deliver, etc.)
```

| Action | Command | Notes |
|--------|---------|-------|
| **List** | `cronjob(action='list')` | **Always list first** before removing/updating — never guess job IDs |
| **Create** | `cronjob(action='create', ...)` | Always set explicit `deliver` — don't rely on defaults |
| **Pause** | `cronjob(action='pause', job_id='...')` | Job stays in the table, can be resumed |
| **Resume** | `cronjob(action='resume', job_id='...')` | Reactivates a paused job |
| **Update** | `cronjob(action='update', job_id='...')` | Change any parameter (schedule, deliver, prompt, skills) |
| **Remove** | `cronjob(action='remove', job_id='...')` | Permanent deletion — only when the user confirms the job is no longer needed |

### Cleanup Protocol

When the user complains about too many messages or automated spam:
1. **Immediately** pause ALL non-essential cron jobs
2. Show the user the list and ask which to keep/resume
3. For kept jobs, ensure `deliver` is set appropriately
4. Remove jobs that were only useful during the current session

## Per-Job-Type Defaults

| Job type | Recommended schedule | Recommended deliver | no_agent |
|----------|---------------------|-------------------|----------|
| System health check / watchdog | `every 5m` | `"local"` | ✅ True (silent) |
| Data collection (disk, memory, GPU) | `every 30m` | `"local"` | ✅ True |
| Dashboard data update | every 5m-30m | `"local"` | ✅ True (script writes JSON) — see `references/ssh-data-collection-reliability.md` → Multi-Source Fallback Pattern for resilient S3+SSH fetch architecture; see `references/delta-tracking-pattern.md` for analyzing deltas across runs |
| Code analysis / lint check | `every 60m` | `"local"` | ❌ False |
| User-facing summary report | `every 60m`+ | `"origin"` | ❌ False (needs LLM) |
| CI/CD auto-build | `every 60m` | `"local"` | ❌ False (notify on failure only) |
| **Time-windowed pipeline** (broadcast-dependent) | **`every 1m`** | **`"local"`** | **✅ True** — script has internal time gate, see `references/time-windowed-cron-pattern.md` |
| **Dashboard analysis report** (hybrid: script collects, agent analyzes) | `every 30m` | `"local"` | **❌ False** — needs LLM for delta detection + anomaly flags; see "Scheduled Analysis Jobs" section |

For `no_agent=True` jobs (script-only, no LLM tokens): the script's stdout IS the delivered message. An empty stdout = silent delivery (nothing sent). Design watchdog scripts to stay quiet when things are normal.

## Script Management

Use `scripts/` directory for cron job scripts:
```bash
# Scripts live under ~/.hermes/scripts/
# .sh/.bash → bash interpreter
# everything else → Python
```

For remote data collection (SSH to another server), write a Python script using `paramiko`:

**Recommended: use SSH config alias** (portable, avoids hardcoded key paths):
```python
import paramiko
ssh = paramiko.SSHClient()
ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
# Use the SSH config alias (defined in ~/.ssh/config) instead of hardcoded IP/key
ssh.connect('myserver-alias', timeout=10)  # ~/.ssh/config handles HostName, User, IdentityFile
stdin, stdout, stderr = ssh.exec_command('uptime')
print(stdout.read().decode())
ssh.close()
```

**Fallback: explicit connection with key** (only if there's no SSH config alias):
```python
import paramiko
ssh = paramiko.SSHClient()
ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
ssh.connect('remote-ip', username='root', key_filename='/root/.ssh/id_ed25519', timeout=10)
stdin, stdout, stderr = ssh.exec_command('uptime')
print(stdout.read().decode())
ssh.close()
```
⚠️ Hardcoded key paths break when keys are rotated or when the script runs on a different machine. Prefer the SSH config alias approach.

See `references/memory-maintenance-cron-pattern.md` for the full pattern, `references/ssh-data-collection-reliability.md` for SSH fetch reliability patterns (stale data, fallback logic, connectivity diagnosis), and `templates/memory-maintenance-cron-prompt.md` for the self-contained prompt template to use when creating the cron job.

## Time-Windowed Cron Pattern (Script-Gated)

For jobs that should run at high frequency (`every 1m`) but only execute during specific hours
(e.g., broadcast-dependent media pipelines, office-hours processing):

1. Set the cron schedule to `every 1m` (simple, covers all schedules)
2. Add a Python time-gate in the script that checks current KST
3. Outside the window: log a single line and exit immediately (no API calls)
4. Inside the window: execute normally

**Cross-midnight window example** (19:50~02:59 KST):
```python
cur = now.hour * 60 + now.minute
start = 19 * 60 + 50
end = 3 * 60 + 0
if not (cur >= start or cur < end):  # cross-midnight OR
    return  # exit fast
```

See `references/time-windowed-cron-pattern.md` for the full pattern with
real-world examples, weekday filtering, and daemon alternatives.

## Data Analysis — Delta Tracking Across Cron Runs

Dashboard data collection cron jobs overwrite a JSON file each run — no history, no trend detection. To detect problems that compound over time (silently accumulating failures, disk creep, stalled pipelines), add **delta tracking** between consecutive runs:

1. **Preserve previous run** — copy the old JSON before overwriting
2. **Compare numeric fields** — compute deltas for tasks.failed, disk_usage, files.count
3. **Calculate rate** — delta / elapsed_seconds for per-minute failure rates
4. **Detect anomalies** — accelerating failure rates, zero progress despite uptime

See references/delta-tracking-pattern.md for full implementation with Python code, real-world example, anomaly detection, multi-run trend analysis, regime change detection, and the session-search-based alternative.

### Cron Output Directory — Fast Prior Report Lookup

For hybrid cron jobs that have been running for a while, you can skip session_search entirely and read the **previous run's report directly from the cron output directory:**

```bash
# Output lives at ~/.hermes/cron/output/<job_id>/
ls -lt ~/.hermes/cron/output/9fbe2c2c7d83/ | head -5
-rw------- 1 root root 3154 Jul  6 12:48 2026-07-06_12-48-57.md  ← most recent
-rw------- 1 root root 2988 Jul  6 12:41 2026-07-06_12-41-39.md
```

**Advantage over session_search:** The previous run's file contains the assistant's own structured report with all prior metrics already formatted. No LLM parsing of session traces needed — just read_file the second-to-latest file and extract the numbers from the markdown tables.

**How to use it:**
1. Discover the job ID from the pre-run context or cronjob(action=list)
2. ls -lt ~/.hermes/cron/output/<job_id>/ to find the most recent prior run
3. read_file(path=~/.hermes/cron/output/<job_id>/<prior-filename>.md) to get the prior report
4. Compare numeric fields from the prior report's tables against the current dashboard JSON values
5. No session_search cost, no LLM-extraction fragility — the numbers are right there in the prior report's markdown tables

**⚠️ Handling [SILENT] prior reports:** When the most recent prior output contains only `[SILENT]` (no delta table, no structured metrics), it confirms all metrics were flat at that point — but it doesn't give you baseline numbers to compare against. In this case:
- Scan backwards through the directory (2nd, 3rd, etc. most recent files) until you find a full report with a delta table.
- Use that report's metrics as your comparison baseline.
- Cross-check the *[SILENT]* files' uptime progression: if they span N minutes and none reported a change, the plateau is N minutes old.
- If ALL prior outputs are [SILENT] (fresh job, no full report ever produced), report "baseline established" and produce a full report with the current values — the next run will have something to compare against.

This pattern is common for high-frequency dashboard jobs where the same metrics persist across many consecutive runs.

**When to use this vs session_search:**
| Situation | Use |
|-----------|-----|
| Job has been running long enough to have prior output files | **Cron output directory** (faster, no LLM) |
| First run (no prior output files exist) | Report baseline established |
| Need to compare across 3+ prior runs | Scroll through multiple files in the directory |
| Job ID is unknown and hard to discover | Fall back to session_search |

### Agent Protocol — Discovering and Running the Script

When a hybrid cron job prompt says "Run the 'scriptname.py' script" (no full path given), the agent follows this discovery sequence:

1. **Check `~/.hermes/scripts/`** first — this is the canonical location for cron scripts. **Use `terminal` with `ls -la ~/.hermes/scripts/`** rather than relying on `search_files(target='files')`. `search_files` has two reliability issues: (a) it may return 0 results for files inside dot-prefixed directories like `.hermes/`, and (b) even when it DOES find a match, the returned relative path may be incorrect — the file `./fetch-loop-worker.py` may not exist relative to the session's actual working directory when the true path is `./.hermes/scripts/fetch-loop-worker.py`. Always verify the actual file location with `ls` or `read_file` regardless of whether `search_files` returned 0 or non-zero results. Listing directly with `ls` is reliable. If you already know the path from session history, `read_file` at the known path also works.
2. **If the script has a shebang line** pointing to a venv (e.g., `#!/root/.hermes/scripts/venv_fetch_loop_worker/bin/python`), activate that venv automatically — do NOT assume system Python works, as the script may depend on packages (requests, paramiko, boto3) not available system-wide.
3. **Look for a dedicated virtualenv** — many scripts have a `venv_<scriptname>/` directory next to the script. Check with `ls -d venv_* 2>/dev/null` or look for `venv_` prefix in `ls` output.
4. **If no dedicated venv exists**, run with system `python3` — the script's shebang line or first import will reveal missing dependencies quickly.
5. **Always run the script from `~/.hermes/scripts/`** as the working directory, since scripts often reference relative paths for their venv or data files.
6. **Validate against pre-run output** — the cron system injects the script's first stdout line as `## Script Output` in the prompt context. After running the script yourself, compare your output against the pre-run:
   - **Pre-run:** `OK [SSH]: loop-master-worker | running | uptime=390h 54m`
   - **Your run:** `OK [SSH]: loop-master-worker | running | uptime=390h 57m`
   - **Validation:** Same source, same status, uptime advanced ~3 minutes (expected delta between pre-run and your run). This confirms the data is fresh and the script executed correctly.
   - **Mismatch signals:** Different source (e.g., S3 vs SSH), different status, or uptime going backwards all warrant explicit flagging in the report.

7. **Script-not-found fallback**: If steps 1-5 all fail (search_files, terminal `ls`, skill_view, and glob patterns all come up empty), the script file was never created on disk. The cron job's `script` field may reference a file that doesn't exist. Do NOT keep searching invidividual directories — the file is simply absent. Instead:
   - Use the pre-run output's SSH host as your connection target
   - SSH directly to the remote host (try both `~/.ssh/config` aliases and known hosts from the pre-run line)
   - If the port fails: try alternate ports 22, 2222, 8022 (many Tailscale setups use non-default SSH ports)
   - Gather data directly via shell commands on the remote host
   - For multi-server setups: the data source and dashboard destination may be on different servers (e.g., worker status JSON on one host, public dashboard JSON on another). Collect from the worker host, then push to the dashboard host via a second SSH session.
   - Flag the missing script in your report so an external curator can fix it (create the script or remove the stale `script` field from the cron job config).

   **🛠️ Concrete reference for the LoopMasterWorker:** See `references/loop-master-worker-data-sources.md` for SSH connection quirks (Tailscale `p2p` alias fails, public IP `110-pub` works), the status file location on the remote host (`/var/www/loop-master-worker/status.json`), file-count interpretation (`.mp4` vs `.mp4.meta` companions), worker process details (PID, script path, systemd), and the silent-failure pattern behind the 68K failed-task counter. Load this reference on any run for this specific worker to skip re-discovery.

   **Validation:** The pre-run output IS the ground truth. If it says "OK [SSH]: hostname | running | uptime=391h", that's the current state. The agent's job is to reproduce or complement it, not to second-guess it. A pre-run success means the data path (SSH → script → dashboard JSON) works at the infrastructure level; if the script itself is missing, the pre-run script is a different executable (system-level, not the job's `script` field).

```python
# Python helpers for venv discovery (use inside execute_code or terminal)
import os, glob
scripts_dir = os.path.expanduser("~/.hermes/scripts")
# Look for venv_ directories next to the script
for f in sorted(os.listdir(scripts_dir)):
    if f.startswith("venv_") and os.path.isdir(os.path.join(scripts_dir, f)):
        python_bin = os.path.join(scripts_dir, f, "bin", "python3")
        if os.path.exists(python_bin):
            print(f"venv found: {f} → {python_bin}")
```

### Pitfalls

- 🚫 **Monitor token burn from cron jobs.** Heavy cron jobs (especially LLM-agent jobs like worker monitoring scripts) can consume millions of tokens/day. 813 cron sessions in 2 days generated ~100M tokens — enough to exhaust API key quotas or rate limits. Check regularly:
  ```bash
  hermes insights --days 7 --source cron
  ```
  If a cron job's token cost exceeds the value it provides, increase its interval or switch it to `no_agent=True` (script-only, zero LLM tokens). See the Per-Job-Type Defaults table for recommended schedules.

  **Provider-specific token monitoring:** For multi-provider setups (primary + fallback), use `templates/provider-token-report.py` to query state.db by `billing_provider` directly. This separates usage between API endpoints (e.g., `opencode-go` vs `opencode-zen-2`). See `references/token-monitoring-pattern.md` for the SQLite query pattern.

- 🚫 **High cron session count in insights = LLM-driven jobs to optimize.** When `hermes insights` shows 400+ cron sessions/day, cross-reference with `cronjob(action='list')` to find the culprits. The fix depends on job type:
  | Type | Fix | Token impact |
  |------|-----|-------------|
  | **Script-based** (has `script` field) | Convert to `no_agent: true` + `deliver: local` | **100% eliminated** — zero LLM tokens |
  | **Pure LLM** (no script, just prompt) | Remove or reduce frequency | Proportional to interval change |
  | **User-facing report** | Keep as-is, but reduce frequency if needed | Depends on user needs |

  **Real example (May 2026):** A `every 5m` dashboard data fetch (288 runs/day × ~15K tokens each = ~4.3M tokens/day) was doing nothing more than an SSH fetch + JSON file write. Converting it to `no_agent: true` saved 288 LLM sessions/day. Combined with removing a `every 10m` memory maintenance job (144 runs/day), daily cron sessions dropped from ~439 to ~7.

  **Step-by-step diagnosis flow:**
  1. User sees high session count in token report
  2. Run `cronjob(action='list')` — focus on jobs with NO `no_agent: true` (those are LLM-driven)
  3. For each high-frequency LLM-driven job, check if it has a `script` field
  4. If it has a script AND the script is self-contained (no LLM reasoning needed) → convert to `no_agent: true`
  5. If it has no script (pure prompt-based) → ask user if they still need it; if yes, reduce frequency
  6. For converted jobs, also set `deliver: local` to prevent chat spam from data-collection output

- 🚫 **The `script` field in cron config may reference a non-existent file.** A cron job can have `"script": "fetch-loop-worker.py"` in its config data but the file may never have been created on disk. The `script` field is optional — when set, the cron system looks for it at `~/.hermes/scripts/<filename>`. If the file doesn't exist, the pre-run script (a separate system-level mechanism) still runs and its output is injected as `## Script Output` context, but the job's named script is simply unavailable. **Caveat: `search_files(target='files')` alone is NOT sufficient** — it can return 0 results for files inside `.hermes/` (false negative), AND it can return a positive result with an incorrect relative path (e.g., `./fetch-loop-worker.py` when the file is actually at `./.hermes/scripts/fetch-loop-worker.py`). Always confirm with `terminal ls -la ~/.hermes/scripts/` or `read_file` at the known path regardless of what `search_files` returned. When both `ls` and `read_file` return nothing, then stop searching — the file is truly absent. Fall back to SSH using the host from the pre-run output. Flag the missing script in your report so an external curator can create the script or remove the stale `script` field from the job config via `cronjob(action='update', ...)`.

- 🚫 **Script paths must be relative (just filename), not absolute.** When setting or updating a script for `no_agent: true`:
  - ✅ `script: fetch-loop-worker.py` (correct — relative to `~/.hermes/scripts/`)
  - ❌ `script: /root/.hermes/scripts/fetch-loop-worker.py` (rejected)
  - ❌ `script: ~/.hermes/scripts/fetch-loop-worker.py` (rejected)
  
  The scheduler resolves the path relative to `~/.hermes/scripts/` automatically. This applies to both `create` and `update` actions.
- 🚫 **Never guess job IDs.** Always run `cronjob(action='list')` first. Job IDs are hex strings, not human-readable.
- 🚫 **Don't create cron jobs that schedule more cron jobs.** Cron jobs are leaf operations — no `cronjob()` calls inside a cron prompt.
- 🚫 **The `memory` tool is unavailable in cron environments.** Even with `memory_enabled: true` in config, cron jobs cannot call the `memory` tool (`skip_memory=True` in the cron scheduler). The tool returns an error for BOTH `target='memory'` AND `target='user'` — this is NOT a config issue, do NOT investigate config.yaml. For memory maintenance cron jobs, use the `hermes-agent` skill's diagnostic script as the FIRST action:
  ```bash
  python3 ~/.hermes/skills/autonomous-ai-agents/hermes-agent/scripts/memory-maintenance.py --json --exit-code
  ```
  - Exit **0** → all healthy, respond `[SILENT]`
  - Exit **1** → action needed, follow the pipeline in `hermes-agent` → `references/memory-maintenance-cron.md`.

  **⚠️ If the diagnostic script is NOT available** (skills weren't preloaded), you can calculate memory usage directly from the on-disk files using a Python one-liner via `execute_code`:
  ```python
  with open('/root/.hermes/memories/MEMORY.md') as f:
      mem = f.read()
  entries = [e.strip() for e in mem.split('§') if e.strip()]
  delim = "\n§\n"
  chars = len(delim.join(entries)) if entries else 0
  pct = min(100, int(chars/2200*100))
  print(f"Memory: {chars}/2200 = {pct}%")
  ```
  This avoids wasting turns re-discovering the direct file access pattern.

  **⚠️ If `execute_code` is also blocked** (cron default blocks it — no user present to approve; use `terminal` + inline `python3` instead), use **Strategy A** in `references/memory-maintenance-cron-pattern.md` — try `read_file` with the well-known paths `~/.hermes/memories/MEMORY.md` and `~/.hermes/memories/USER.md` first (works ~90% of the time). Do NOT fall through to `terminal` with `wc` — `wc -c` miscounts Korean/emoji text (see the `wc -m` warning below).

  **⚠️ Edge case: no memory provider configured.** When `memory.provider: ''` (empty) in config.yaml, the built-in provider is used (not "never initialized"). Memory files MAY exist at the BASE path (`~/.hermes/memories/`) if the default profile was used in interactive sessions — they are NOT exclusive to profile paths. Always check BOTH the base path AND all profile paths (`~/.hermes/profiles/agent-*/memories/`). The `search_files` fallback finds all locations in one call. The diagnostic script correctly iterates all locations. When the script is unavailable: `search_files(pattern='MEMORY.md', target='files', path='/root')` finds all memory files. If truly NONE exist anywhere (fresh install, no sessions ever), check the Obsidian vault for prior archives; if present and current, respond `[SILENT]`. Do NOT waste turns investigating config.yaml.

  **🔴 Confirmed May 2026 — base path files DO exist in real deployments.** Multiple cron sessions (May 21, 22, 23, 2026) found content at `~/.hermes/memories/MEMORY.md` (118–962 chars) and `~/.hermes/memories/USER.md` (717–966 chars) despite `provider: ''` in config. The earlier assertion that "files are NOT created at the base path" was incorrect — they ARE created when the default (root) profile is active during interactive CLI sessions. The memory backend initializes the base path when `memory_enabled: true` with no profile override; profile-specific paths only get files when `hermes profile use agent-N` was run. Always check base path first (it's the common case), then fall through to profile paths if base is empty.

  See `references/memory-maintenance-cron-pattern.md` for the overview, `references/token-monitoring-pattern.md` for the token usage monitoring cron pattern, and `templates/memory-maintenance-cron-prompt.md` for the self-contained prompt template (which now includes the no-provider edge case in its fallback path). For the comprehensive pipeline (credential scanning, cross-profile iteration, atomic writes, Obsidian vault formatting), see the `hermes-agent` skill references at `autonomous-ai-agents/hermes-agent/references/memory-maintenance-cron.md`.

  Also note: in severely restricted cron modes (e.g., background-review), `terminal`, `execute_code`, AND `search_files` may ALL be blocked. See `references/memory-maintenance-cron-pattern.md` → Strategy C for the last-resort fallback.

  **🔴 Real example — 2026-05-22 cron session confirmed the profile-path divergence pattern.** A memory maintenance job ran and found all 4 profiles (`agent-1` through `agent-4`) with independently diverging memory files. Agent-2 had an extra MEMORY.md entry about shared-projects plan docs (342 chars) while agents 1, 3, 4 had only the core rule (131 chars). USER.md contents also varied: agent-1 had 2 entries (945 chars), agent-3 had 1 (687 chars). The base path (`~/.hermes/memories/`) had NO files at all. This confirmed: **cron jobs must iterate ALL profiles independently** — the active profile's memory state is not representative of all profiles.
- 🚫 **Memory maintenance cron jobs MUST include `skills=['hermes-agent']` on creation.** Without the `hermes-agent` skill loaded, the agent has no access to the First Action Rule (run diagnostic script first) — it will follow the cron prompt literally, which typically says "Check your internal memory usage by attempting to add a temporary entry" (instructing a `memory()` call that always fails). The result is 3-5 wasted turns investigating config, searching for files, and discovering the trap by reading references. Prevent this entirely by setting `skills=['hermes-agent']` when creating the job — then the diagnostic script is available from turn 1. See `templates/memory-maintenance-cron-prompt.md` for the self-contained prompt template that includes this setup.
- 💡 **Proactive archiving prevents silent memory bloat.** Non-core entries (server config, tool settings, project details) can consume 30-50% of the memory budget without triggering the 60% purge threshold. **Proactive archiving runs EVERY maintenance tick, even when the diagnostic script exits 0 ("all healthy").** The exit code only gates the full purge; classification and vault archiving of non-core entries always runs. See `references/memory-maintenance-cron-pattern.md` → "Proactive Archiving" section for the full flowchart.

  **Fallback when `hermes-agent` is NOT loaded and you are RUNNING the cron job:** If you discover mid-run that `skills=['hermes-agent']` is missing, you CAN still complete the task using direct file access:
  1. **Discover paths** via `search_files(pattern='MEMORY.md', target='files', path='/root')` — finds all memory files across base + profiles in one call
  2. **Read files** at the discovered paths using `read_file(path='<discovered-path>')`
  3. **Count entries** via `search_files(pattern='§', path='<memories-dir>', output_mode='count')`
  4. For USER compression: write back via `write_file(path=..., content='<compressed>')` — no `\\n§\\n` delimiter needed for single-entry files
  5. Include a retrofit call-out in your report so an external curator can fix the job config using `cronjob(action='update', job_id='<id>', skills=['hermes-agent'], prompt='<new prompt>')`

- 🚫 **Existing memory maintenance cron jobs may lack the `skills` preload.** Jobs created before this pitfall was established were built with prompts that instruct `memory()` as the first action. Their prompt and skills config are frozen at creation time. When you discover such a job via `cronjob(action='list')` — and it's a memory maintenance cron that causes 3-5 wasted turns on the `memory()` trap — retrofit it:
  1. **Update the prompt** to remove the `memory()` instruction and replace it with the diagnostic script first-action rule (use the template at `templates/memory-maintenance-cron-prompt.md`)
  2. **Add skills** with `cronjob(action='update', job_id='<id>', skills=['hermes-agent'], prompt='<new prompt>')`
  3. **Verify** by watching the next run: it should go straight to `[SILENT]` instead of investigating the memory tool failure

  **Self-discovery pathway (running INSIDE the cron job):** If you are the cron agent executing the memory maintenance job and you realize the `skills` preload is missing (e.g., you fell into the `memory()` trap, wasted turns discovering direct file access, and found this pitfall retroactively), include a clear call-out in your final report that the job needs retrofitting. Write something like:
  > **🛠️ Cron job needs retrofit:** This job runs without `skills=['hermes-agent']` and its prompt still instructs `memory()` as the first action. To fix externally: `cronjob(action='update', job_id='<id>', skills=['hermes-agent'], prompt='<new self-contained prompt>')` — use the template at `templates/memory-maintenance-cron-prompt.md`.
  
  This lets the external curator (who has `cronjob` tool access) fix the job from outside without needing to rediscover the issue. Do NOT use the `cronjob` tool from inside the cron run — cron jobs are leaf operations that should not recursively schedule or modify cron jobs.
  
  This is important maintenance because a misconfigured cron job wastes tokens on every run — a job running every 10 minutes that spends 3-5 turns investigating memory failure burns hundreds of turns per day. The fix is permanent once applied.

  **🕵️ Verification — how to spot a misconfigured job from the cron list:** Run `cronjob(action='list')` and look at the output. An `hermes cron list` display for a job WITHOUT skills preload shows NO `Skills:` line:
  ```
  8017cd17fdeb [active]
    Name:      memory-auto-purge
    Schedule:  every 10m
    Deliver:   local
    Last run:  ... ok
  ```
  A correctly configured job shows `Skills: hermes-agent` (or multiple skills). This is the only way to visually confirm the preload from outside the job — the list output is the curator's diagnostic tool. If you see a `memory-auto-purge` or similarly named job running with no skills line, it needs retrofitting.

  **Concrete real-world example — May 25, 2026:** The `memory-auto-purge` cron job (schedule: `every 10m`, deliver: `local`, no skills preload) continues to run without `skills=['hermes-agent']` despite the pattern being documented for days. Each run wastes 3-5 turns investigating the `memory()` trap, then rediscovering direct file access. At 144 runs/day and ~4 wasted turns each, this is ~576 wasted tool calls per day. This job was created before the pitfall was discovered and its config is frozen until an external curator retrofits it. If you are the cron agent running this job, include the retrofit call-out in your report.
- 🚫 **Don't leave test/experimental jobs running.** If you created a job to test something and it worked, remove it or pause it immediately.
- ⚠️ **Jobs persist across sessions.** A job you create today will keep running until explicitly paused or removed — even if you don't mention it to the user.
- ⚠️ **`prompt` must be self-contained.** Cron jobs run in fresh sessions with zero conversation context. Include all necessary context in the prompt.
- ⚠️ **`workdir` changes tool behavior.** When set, AGENTS.md/CLAUDE.md from that directory are injected, and terminal/file tools use it as cwd. Jobs with `workdir` run sequentially (not parallel) to keep directories isolated.
- ⚠️ **`deliver="origin"` + high frequency = user annoyance.** Every run generates a notification. A job every 5 minutes = 288 messages/day.

## Pipeline Cleanup Post-Mortem

When a pipeline cron job's project directory or scripts have been **removed from the filesystem**:

1. **Identity affected jobs** via `cronjob(action='list')` — check `script` field for paths that may not exist
2. **Pause the failing cron** immediately to stop error spam:
   ```
   cronjob(action='pause', job_id='<id>')
   ```
3. **Ask the user what to do** — options:
   - **Pause all affected jobs** (conservative — preserves history and config)
   - **Fix the wrapper script** so it exits gracefully when resources are missing (instead of crashing)
   - **Remove all affected jobs** (clean — user explicitly confirms with something like "3" or "clean up")

4. **For batch removal** (when user confirms cleanup): identify ALL jobs sharing the same root cause by checking `script` paths and `prompt_preview` fields, then remove them all in parallel with a single batch call. Do NOT remove one by one — the user sees each removal as a separate message.
5. **Document the broken state** in the relevant skill's SKILL.md so future agents don't waste time investigating.

**Real example (June 2026):** The `usadisk-tv-pipeline` cron had `/root/ott-project/` removed from the server. The active `every 1m` job (`585a7625a90c`) was failing silently for days. Fix when the user chose "3" from a numbered list of cleanup options: remove all 5 dead jobs at once. The correct sequence is:
1. List all jobs → identify dead ones (paused + failing)
2. Show user the list with options (pause / fix / remove)
3. When user picks a numbered option → execute directly without asking follow-up questions
4. Remove all identified jobs in a single batch of parallel calls
5. Clean up stale memory entries referencing removed paths

## Pipeline Patterns (File-Processing Cron Jobs)

When a cron job processes files from a directory (media pipelines, download -> upload flows), add **date filtering** and **rate-limit awareness** to prevent reprocessing old content and wasting API quota.

### Date-Filtering (Only Process Today's Files)

For pipelines that scan a directory and process files (e.g., upload to an API), always add a date filter to skip files from previous days:

```python
# At module level (evaluated once per run)
from datetime import datetime, timezone
TODAY = datetime.now(timezone.utc).date()

# In the file scanning loop
for fname in sorted(os.listdir(VIDEO_DIR)):
    fpath = os.path.join(VIDEO_DIR, fname)
    if not os.path.isfile(fpath):
        continue
    
    # Date filter: only process files from today
    file_mtime = datetime.fromtimestamp(os.path.getmtime(fpath), tz=timezone.utc).date()
    if file_mtime < TODAY:
        state[fname] = {"status": "skipped_old", "message": "Before today"}
        continue
    
    # ... rest of processing
```

**Why mtime, not filename:** File modification time (mtime) is set by the filesystem when the file is written. It is reliable regardless of filename format. Filename-based date parsing (regex on YYMMDD or Unix timestamps) is fragile.

**Integration with existing state trackers:** The date filter should run BEFORE the state check:
1. Check mtime < TODAY -> skip (never process)
2. Check state for existing entry -> skip if already processed
3. Process and record in state

### Rate-Limit Debugging for External APIs

When an external API returns 403/rate-limited, the limit could be:

| Type | Diagnosis | Bypass |
|------|-----------|--------|
| **Account-level** | Same 403 from different IPs | Wait 24h or use another account |
| **IP-level** | 403 from current server, NOT from another server | Route through a different IP/proxy |
| **Application-level** | All accounts sharing the same client_id hit the limit | Register separate API app |

**Testing from a different IP via SSH:**
- Both 403 from different servers -> **account-level** limit
- One works, other 403 -> **IP-level** limit. Route through the working server.

**Coping strategies:**
- Wait 24h: most daily limits reset. Use no_agent=true script to silently retry.
- Queue and retry: store pending items in state file, next cron run picks up.
- Multiple accounts: rotate between accounts/keys, track per-account quota.
- Reduce batch size: lower MAX_VIDEOS_PER_RUN to avoid per-minute throttles.

### Pipeline State File Pattern

For long-running pipelines, use a JSON state file:

```python
STATE_FILE = "/path/to/.processed_state.json"
def load_state():
    if not os.path.exists(STATE_FILE): return {}
    with open(STATE_FILE) as f: return json.load(f)
def save_state(state):
    with open(STATE_FILE, 'w') as f: json.dump(state, f, indent=2, ensure_ascii=False)
```

Status lifecycle: `pending -> processing -> published | failed`
Retryable statuses: `{"failed", "encoding_error", "pending"}`
Terminal statuses: `{"published", "skipped_old"}`

### Pitfalls
- Rate limit diagnostics from a different server MUST use the same auth credentials.
- Resetting the state file deletes history. Back it up first.
- API quotas may be shared across all tokens of the same OAuth application.
- File mtime can be affected by rsync/cp -p. If timestamps are preserved, also check ctime.
- ⚠️ **`read_file` fails on Korean-named files in the Obsidian vault.** The Hermes Memory archive under `/root/obsidian-vault/Hermes Memory/` uses Korean filenames (e.g., `메모리 (Memory).md`, `사용자 프로필 (User Profile).md`, `서버 인프라 (Server Infra).md`, `프로젝트 (Projects).md`, `도구 설정 (Tool Config).md`). The `read_file` tool returns "File not found" for these despite the files existing. **Workaround:** Use MCP obsidian filesystem tools — `mcp_obsidian_fs_read_text_file` for reading, `mcp_obsidian_fs_list_directory_with_sizes` for enumeration, `mcp_obsidian_fs_edit_file` for appending. When MCP tools are unavailable, use Python via `terminal` or `execute_code` with explicit UTF-8 encoding:
  ```python
  with open('/root/obsidian-vault/Hermes Memory/메모리 (Memory).md', 'r', encoding='utf-8') as f:
      content = f.read()
  ```
  For appending to these files, use terminal with Python:
  ```python
  python3 -c "
  with open('서버 인프라 (Server Infra).md', 'a', encoding='utf-8') as f:
      f.write(open('/dev/stdin').read())
  " << 'EOF'
  ...archive content...
  EOF
  ```
  This issue applies ONLY to Korean-named vault files — standard memory files at `~/.hermes/memories/MEMORY.md` / `USER.md` work fine with `read_file`. **Confirmed May 2026:** This was reproduced across multiple read attempts during a single cron session, not a transient glitch.
- ⚠️ **'Do nothing below 60%' is never fully 'do nothing' — hygiene actions always run.** When a memory maintenance cron prompt says "if below 60%, do nothing," the agent should still perform three always-run hygiene checks regardless of threshold:
  1. **Scan every MEMORY.md entry for credentials** before concluding "no action needed." An SSH password, API key, token, or seedphrase can exist in an entry below the purge threshold (e.g., entry 5 of 5 at 51% total usage contained a plain-text SSH password). Flag any found credentials in the report — do NOT silently ignore them.
  2. **Clean stale `.lock` files** from `~/.hermes/memories/*.lock` and `~/.hermes/profiles/*/memories/*.lock`. These are always safe to remove and accumulate from crashed/interrupted sessions. A lock file from days ago means a prior maintenance cycle skipped cleanup.
  3. **Classify non-core entries** (server infra, tool config, project details) and archive vaultworthy ones even if the total is below the 60% threshold. This prevents the gradual 30-50% bloat pattern documented in the proactive archiving section.
  **Rationale:** Credential leaks, stale locks, and silent memory bloat do not respect percentage thresholds. Skipping these checks because "usage is below 60%" is a false economy — it trades immediate savings (one less vault write) for accumulated risk.
- ⚠️ **`script` with `no_agent=True` must be a FILE PATH, not an inline shell command.** The scheduler resolves `script` relative to `~/.hermes/scripts/` as an executable file. A value like `cd /project && source venv/bin/activate && python3 worker.py` produces: **"Script not found: /root/.hermes/scripts/cd /project && source venv/bin/activate && python3 worker.py"** — the full string becomes the filename. **Fix:** create a wrapper script first:
  ```bash
  cat > ~/.hermes/scripts/my-job.sh << 'SCRIPT'
  #!/usr/bin/env bash
  cd /project && source venv/bin/activate && python3 worker.py
  SCRIPT
  chmod +x ~/.hermes/scripts/my-job.sh
  ```
  Then set `script: my-job.sh`. This applies to ALL no_agent jobs — the script field is never a command string, always a filename under `~/.hermes/scripts/`.

- ⚠️ **`terminal` in cron environments may lack basic POSIX commands.** Some cron-run environments (Docker-based or restricted shells) lack `head`, `wc`, `basename`, `sed`, and other common utilities. `python3` is almost always available as a fallback (confirmed in this environment). For character counting, use `python3 -c "print(len(open(path).read()))"` instead of `wc -c` or `wc -m`. For file enumeration, use `python3` with `os.listdir()` or `glob.glob()` instead of `ls`. If even `python3` is missing from `$PATH`, try `/usr/bin/python3` or `/usr/local/bin/python3`.

- 🚫 **`execute_code` is BLOCKED in cron mode.** The `execute_code` tool runs arbitrary Python that can invoke subprocesses — cron mode blocks it by design (no user present to approve). This is NOT a config issue or environment bug — it is a deliberate security constraint. **Impact on data-analysis cron jobs:** You cannot use `execute_code` to programmatically compute deltas, run data transformations, or call Hermes tools in a loop. Workarounds:

  | Need | Alternative |
  |------|------------|
  | **Parse JSON / compare numeric fields** | `read_file` to get data, compute deltas manually in your reasoning — no tool call needed for arithmetic on known values. |
  | **Write a side-effect script** | Use a dedicated `~/.hermes/scripts/` file and run via `terminal`. |
  | **Multi-step conditional logic** | Break into sequential `terminal` + `read_file` calls, processing between invocations in your reasoning context. |
  | **Inline Python one-liner** | Use `terminal` with `python3 -c "..."` (shell quoting works for simple expressions). |

  **Concrete example (dashboard delta analysis):** Instead of `execute_code(code='import json; ... compute deltas ...')`:
  1. `read_file(path='dashboard.json')` → extract current values in your reasoning
  2. `read_file(path='prior_report.md')` → extract previous values from markdown tables
  3. Compute deltas mentally (subtract, compare) — zero tool calls needed
  4. Produce report directly from the computed values

  This constraint applies to ALL cron jobs across all job types — not just memory maintenance. Do NOT investigate config.yaml or attempt to unblock `execute_code` from inside a cron run.

## Scheduled Analysis Jobs — Hybrid Script + Agent Pattern

Most cron jobs fall into two camps: `no_agent=True` (script writes data, zero LLM tokens) or pure LLM (agent does everything). There's a third pattern: **agent-driven script execution** where the agent runs a data-collection script and then analyzes the result with LLM reasoning.

### When to Use

| Consideration | Script-only (`no_agent=True`) | Pure LLM | **Hybrid (this pattern)** |
|---------------|------------------------------|----------|--------------------------|
| Data collection | Script handles it | Agent uses tools | ✅ **Script handles SSH/S3/API** |
| Analysis needed | None — just writes data | Agent does analysis | ✅ **Agent analyzes + reports** |
| Token cost | **Zero** | High (every call) | **Low** (one analysis call per run) |
| Data complexity | Simple (single stdout line) | Agent can parse anything | ✅ **Rich JSON dashboard data** |
| Debug output | Stderr visible in cron log | tool outputs visible | **Both script stderr + analysis visible** |

Good candidates for the hybrid pattern:
- **Dashboard data updates** that need both a scripted fetch (SSH + S3 fallback) AND human-readable analysis (deltas, anomalies, recommendations)
- **Multi-source health checks** where the collection logic (try S3, fall back to SSH, handle timeouts) is too complex for agent tool chaining
- **Any job where the fetch logic is stable but the analysis format may change** — decouple collection (script) from presentation (agent prompt)

### How It Works

```
┌─────────────────────────────────────────────────────┐
│  PRE-RUN SCRIPT (Hermes cron feature)               │
│  ~/.hermes/scripts/fetch-loop-worker.py             │
│  Output: "OK [SSH]: worker \| running \| uptime=390h" │
│  (stdout only — captured as "## Script Output")     │
├─────────────────────────────────────────────────────┤
│  AGENT RUNS SAME SCRIPT                             │
│  Same script → updates dashboard JSON               │
│  Agent sees BOTH stdout AND stderr                  │
│  (stderr: "WARN: S3 404", "INFO: falling back")    │
├─────────────────────────────────────────────────────┤
│  AGENT ANALYZES                                     │
│  Reads dashboard JSON → computes deltas             │
│  → flags issues → produces report                   │
└─────────────────────────────────────────────────────┘
```

### Key Design Rule: The Same Script Serves Double Duty

The data-collection script is used **twice per run**:

1. **Pre-run** (Hermes cron system executes it before the agent starts) — its stdout is injected as `## Script Output` context. This gives the agent a quick "is the worker alive?" signal on turn 1 without waiting for the agent to discover and run the script.

2. **Agent-runs-it** — the agent executes the same script via `terminal` or by reading the JSON it wrote. The agent sees both stdout AND stderr, so it can report warnings (e.g., "S3 returned 404, fell back to SSH") that the pre-run didn't capture.

**Why the same script works for both roles:**
- The pre-run captures only stdout (a compact `OK [source]: name | status | uptime=...` line)
- The agent-run captures everything — stderr for diagnostics, plus the side effect (dashboard JSON write) for analysis
- The script is idempotent: the second run just overwrites the JSON with up-to-date data

**⚡ Optimization: Skip the agent-run when the pre-run already succeeded.** If the pre-run exited 0 and the dashboard JSON was written (confirmed by the `## Script Output` line showing a valid status and uptime), the agent can go directly to reading the JSON and computing deltas. Re-running is redundant — the pre-run already performed the exact same fetch and write. Only re-run the script if:

| Condition | Why re-run |
|-----------|-----------|
| Pre-run output shows a warning/fallback | You need the detailed stderr to diagnose (e.g., "S3 404, falling back to SSH") |
| Dashboard JSON is missing or stale | The pre-run may have written to a different path or failed silently |
| You're debugging the script's behavior | Need the full stderr/stdout output for investigation |
| Pre-run status != dashboard JSON status | Consistency check — rare mismatch worth verifying |

**⚠️ The pre-run captures stdout only, not stderr.** This means fallback warnings (e.g., "S3 fetch failed, falling back to SSH") go to stderr and are invisible in the `## Script Output` context. The pre-run line `OK [SSH]: worker | running | uptime=397h` tells you *which source succeeded* (SSH), but not whether the primary source (S3) is still broken. If knowing the fallback chain matters — e.g., to confirm whether S3 has recovered or the script always falls back — re-run the script to capture stderr. The first row in the table above (Pre-run output shows a warning/fallback) cannot be evaluated from pre-run output alone; you need the agent-run's stderr for that.

**Token savings:** At `every 5m` frequency, skipping one redundant `terminal` call per run saves ~200 tool-call-level turns per day (288 runs × 1 saved call = 288 calls). More importantly, it eliminates the latency of an SSH round-trip (~3-5s per run, ~15-24 minutes/day saved). The agent goes straight to reading the already-updated JSON and analyzing.

### Prompt Pattern

The cron prompt is minimal — the script encapsulates all collection logic:

```
Run the 'fetch-loop-worker.py' script.
Analyze its output to update the LoopMasterWorker dashboard data
and report any changes or errors.
```

The agent then:
1. **Locates the script** — searches `~/.hermes/scripts/` or uses the known name
2. **Runs it (or skips if pre-run already wrote fresh data)** — if the pre-run exited 0 and the dashboard JSON is fresh (see optimization note in Key Design Rule), go directly to step 3. Otherwise run the script to produce fresh output.
3. **Reads the output** — the dashboard JSON at `/var/www/.../loop-master-worker.json`
4. **Analyzes** — compares with pre-run context, computes deltas, flags issues
5. **Reports** — structured analysis with status table, delta comparison, issues, recommendations

### Analysis Report Template

When producing output for this pattern, structure the report consistently:

```markdown
## [Worker Name] — Dashboard Update Report

### Current Status Summary
| Metric | Value | Δ Since Pre-Run |
|--------|-------|-----------------|
| **Worker** | name | — |
| **Status** | 🟢 running / 🔴 down | — |
| **Uptime** | 390h 41m | +1m ✓ |
| **Health Score** | 90/100 | stable |

### [Component] Data
| Metric | Value | Note |
|--------|-------|------|
| files | 70 | No change |

### ⚠ Issues Detected
| Severity | Issue | Detail |
|----------|-------|--------|
| 🔴 Critical | Pipeline never succeeded | downloads=never, imports=never after 16d |
| 🟡 Warning | Disk 76% full | 28GB free |

### Pre-Run vs After-Run Comparison
| Metric | Pre-Run | After | Delta | Notes |
|--------|:-------:|:-----:|:-----:|-------|
| failed tasks | 68,556 | 68,556 | ±0 | flat |

### Recommendation
[Action items based on analysis]
```

This format works both when things change (delta table shows the change) and when they don't (delta table confirms "nothing changed — we checked").

### Token Cost Profile

This pattern costs **1 LLM session per run** (the analysis turn). Compare:

| Pattern | Tokens/run | 288 runs/day | Value |
|---------|-----------|-------------|-------|
| Pure LLM agent (no script) | ~15K | ~4.3M | Agent re-derives SSH/S3 logic each time |
| **Hybrid (script + agent)** | **~5K** | **~1.4M** | Script handles collection, agent just analyzes |
| `no_agent=True` | **0** | **0** | No analysis — raw data only |

The hybrid pattern costs tokens but is still ~3x cheaper than having the agent re-implement the fetch logic in every run. If the analysis is valuable enough (anomaly detection, trend tracking, regime change alerts), these tokens are well spent. If all the analysis produces is "nothing changed," consider moving to `no_agent=True` and having a separate hourly/daily summary job.

### Creating a Hybrid Cron Job

```python
# The cron job is NOT no_agent (needs LLM analysis)
# The 'script' field provides the pre-run hook (stdout injected as context)
# The agent then analyzes the output
cronjob(
    action='create',
    name='loop-worker-dashboard',
    schedule='every 30m',
    deliver='local',
    prompt='Run the fetch-loop-worker.py script. Analyze its output...',
    script='fetch-loop-worker.py',  # pre-run hook — injects stdout as context
    # NO no_agent=True — this needs LLM
)
```

### Pitfalls

- 🚫 **The `script:` field on hybrid jobs (`no_agent: false`) enables the pre-run hook, NOT script-only mode.** Setting `script:` on a `no_agent: false` job means the cron system runs the script BEFORE the agent starts and injects its stdout as `## Script Output` context. The agent still executes independently for analysis. This is the intended pattern for hybrid jobs (see "Scheduled Analysis Jobs" section). The pre-run stdout gives the agent a quick-read signal on turn 1; the agent can re-run the script for detailed stderr/diagnostics or skip it if the pre-run data is sufficient. **Do NOT confuse this with `no_agent=True`** where the `script:` field makes the job fully script-only (zero LLM tokens). The same `script:` field means different things depending on `no_agent`:
  | `script:` | `no_agent:` | Behavior |
  |-----------|-------------|----------|
  | Set | `true` | **Script-only** — zero LLM, script stdout is the entire output |
  | Set | `false` | **Pre-run hook** — script runs first, stdout injected as context, then agent executes with prompt |
  | Unset | `false` | **Pure LLM** — no pre-run, agent does everything from the prompt |
- 🚫 **Don't hardcode the script's venv path** in the cron prompt. Run with `python3` (system Python) or let the agent discover the correct interpreter. The system Python usually has `requests` and standard lib. If the script needs a venv, mention it in the prompt: `./venv_fetch_loop_worker/bin/python3 fetch-loop-worker.py`.
- 🚫 **Don't convert to `no_agent=True` without checking.** A job that produces structured analysis (deltas, severity-coded issues, recommendations) needs LLM reasoning. Converting it purely to save tokens removes the analysis. Instead, reduce the schedule frequency and keep the analysis.
- ⚠️ **The pre-run stdout and the agent-run stdout may differ** if the script is not idempotent or if state changed between runs. The pre-run is a "point-in-time" snapshot. Treat a mismatch between pre-run and agent-run as normal variance, not an error.
- ⚠️ **Agent must locate the script.** The prompt says "Run the 'fetch-loop-worker.py' script" but doesn't give the full path. The agent should search `~/.hermes/scripts/` and `~/.hermes/skills/` for it. If the script name is unique, `search_files(pattern='fetch-loop-worker.py', target='files')` works.

## Web Search → Database Collection (Data-Collection Cron Jobs)

For cron jobs that periodically search the web and collect structured data into a SQLite database (e.g., travel info aggregation, product monitoring):

See `references/web-search-data-collection.md` for:
- Multi-language search strategy (Korean + English for Korean travel content)
- Content extraction fallbacks when `web_extract` is backend-limited
- **Fuzzy deduplication algorithm** — three-layer match (exact, substring, token overlap) to prevent inserting duplicates despite name variations
- Korean-specific name matching considerations
- Batch insertion patterns and `execute_code` workaround in restricted cron modes
- Pitfalls: Korean encoding, rating reliability, short-name false positives

## Related Skills

- `background-service-worker` — Long-running systemd daemons (complementary; use when the task is continuous, not periodic)
- `multi-server-worker-farm` — SSH-based distributed job orchestration across servers
- `autonomous-ai-agents` — Spawning AI agent processes (different from cron: agent processes are interactive, cron jobs are autonomous)
- `hermes-agent` — Memory maintenance cron jobs depend on this skill's diagnostic script (`scripts/memory-maintenance.py`) and comprehensive pipeline reference (`references/memory-maintenance-cron.md`). Must be listed in `skills` when creating memory maintenance cron jobs.
- `webhook-subscriptions` — Event-driven agent runs (alternative trigger mechanism)

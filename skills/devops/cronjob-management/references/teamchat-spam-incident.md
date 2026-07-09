# TeamChat Spam Incident — Concrete Cautionary Example

## What happened

7 autonomous worker cron jobs (dada-worker-1 through -7 + dada-cicd-auto-build) were created in an earlier session to test and monitor the DADA-AI Flutter app codebase. All were created with `deliver="origin"` (the default). Since the origin at creation time was a Telegram chat whose notifications fed into the TeamChat HTTP API, every job run posted its entire output to the teamchat.

Result: ~13 system/worker messages in the teamchat within hours, drowning out the user's actual messages. The user complained: "내가보낸 마지막메세지를 너가 수정한이후에 이렇게 됐어" (after you modified my last message, it became like this).

## Root Cause

1. **Default `deliver="origin"` was never explicitly set** — it was implicitly relied upon
2. **Multiple jobs compounded the problem** — 7 jobs × various schedules (30m, 60m, 120m) = constant stream of messages
3. **No cleanup after the task was done** — jobs were created for testing but never paused or removed
4. **Each job produced verbose output** — code analysis reports spanning hundreds of lines were posted as individual messages

## Resolution

```python
# Pause all worker jobs immediately
for job_id in ["881a190c41b5", "aa6aedd50bc3", "6045c4745c38",  # workers 1-3
                "0eea0ca287b0", "24bc84f1419a", "e30361a4ae69",  # workers 5-7
                "23a61965b8ad"]:                                   # CI/CD
    cronjob(action='pause', job_id=job_id)
```

## Prevention Checklist

Before creating ANY cron job, ask:
- [ ] Does this need to run more than once? If not, use `delegate_task` instead.
- [ ] What's the explicit `deliver` target? Don't rely on defaults.
- [ ] How verbose is each run's output? Will the user want to read it?
- [ ] Is the user aware this job exists and will produce messages?
- [ ] When should this job be cleaned up? Set a reminder or note it.

## Patterns That Would Have Prevented This

1. **Use `"local"` for monitoring jobs** — dashboard data updates, health checks, and code analysis should never post to the user's chat
2. **Aggregate reports** — instead of 7 individual jobs posting to chat, have them write to files and have 1 summary job post a digest
3. **Test with `"local"` first** — create with `deliver="local"`, verify the output is correct, then change to `"origin"` only if the user wants chat delivery
4. **Set a repeat limit** — use the `repeat` parameter for experimental jobs so they auto-stop after N runs
5. **Audit existing jobs** — call `cronjob(action='list')` before creating new ones to catch forgotten jobs

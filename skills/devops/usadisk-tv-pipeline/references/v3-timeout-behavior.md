# v3 Pipeline Timeout & Interruption Behavior

Observed 2026-06-12 cron run.

## Symptoms

The pipeline (`usadisk_pipeline_225_v3.py`) was interrupted after **600 seconds** (default cron timeout) during a curl download of 워싱턴 뉴스투데이 (~594 MB).

At interruption point:
- **드라마:** 1/1 complete (S3 → local copy)
- **예능:** 3/3 complete (2 DM+S3+local, 1 S3-skip)
- **뉴스:** 2/5 complete (both DM+S3+local); 3 remaining not attempted (워싱턴 뉴스투데이 in-progress, 이브닝뉴스, NNP뉴스 not started)
- **웹드라마:** 0 new candidates

## State File Behavior

The state file (`~/ott-project/data/pipeline225_state.json`) is written only after a successful download+upload cycle. On timeout:
- The interrupted item's download is **not recorded** in the state file.
- Temp files are cleaned up by the script or don't persist.
- Next cron run will re-scan and re-attempt the missed items.
- This is correct behavior — state represents "fully processed" only.

## Root Cause

The pipeline processes items sequentially within each category. Large downloads take 3-5 minutes each. With 5 뉴스 items queued (some 594 MB+), the cumulative time easily exceeds 600s.

## Recommended Mitigations

1. **Increase cron timeout** from default 600s to 900s+ when many news items expected.
2. **Split 뉴스 into its own cron job** with a shorter run interval so it doesn't compete with drama/entertainment for the same timeout budget.
3. **Use `background=true + notify_on_complete=true`** in terminal() to decouple pipeline runtime from the agent's turn timeout entirely.

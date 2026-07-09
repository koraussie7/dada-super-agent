# Cronjob-Based Async Worker Pattern

## When to Use This Instead of tmux Agents

Danang explicitly requested: *"Make a worker work while you always immediately respond to what I say"* — i.e., async background work that doesn't block the main conversation.

| Approach | Use Case |
|----------|----------|
| **cronjob tool** (this doc) | Independent background work while staying responsive. Best for: research, code fixes, deployments, batch tasks. |
| **delegate_task** | Quick parallel subtasks (minutes). Blocks the parent turn — user cannot chat until done. |
| **tmux agents** (`multi-agent-task-manager`) | Long-running interactive coding agents. Requires tmux management overhead. |

## How It Works

The `cronjob` tool schedules a one-shot job that runs in a **completely independent session**:
- Has its own conversation, terminal, tool access
- Does NOT block the parent conversation
- Delivers results to the origin chat when done
- Can use `enabled_toolsets` to limit scope (saves tokens)

## Recipe

```python
# Step 1: Create the cronjob worker
cronjob(
    action="create",
    name="descriptive-worker-name",
    schedule="1m",                    # Runs 1 minute from now
    prompt="""# Self-contained task description
    All context the worker needs. Be thorough — the worker has NO memory of the current conversation.
    Include: file paths, API endpoints, commands, expected outcomes.
    """,
    enabled_toolsets=["terminal", "file", "search"],  # Only load what's needed
    deliver="origin",                 # Results come back to this chat
    # Optional: use a specific model
    model={"provider": "...", "model": "..."},
)
```

## Key Rules

1. **Self-contained prompt** — the worker has zero context from the current conversation. Include everything it needs.
2. **No clarifying questions** — cron workers cannot call `clarify`. If stuck, they must make the best decision and report.
3. **No recursion** — cron workers should NOT create their own cron jobs.
4. **Short schedule** — use `1m` or `2m` for immediate async execution (the scheduler picks it up on the next tick).
5. **`enabled_toolsets`** — limit to only what's needed (e.g., `["terminal","file"]` for code work) to save token budget.
6. **Results are self-reported** — the worker says "I fixed X" but may be wrong. For critical operations, verify after delivery.

## Example: Full-Stack Code Backlog

```python
cronjob(
    action="create",
    name="dada-worker-backlog",
    schedule="1m",
    enabled_toolsets=["terminal", "file", "search"],
    deliver="origin",
    prompt="""# DADA-AI 백로그 워커

## 프로젝트 상태
- Flutter 앱: /root/DADA-AI/flutter_app/
- 백엔드: /root/DADA-AI/server/
- 빌드: export PATH="/opt/flutter/bin:$PATH" && flutter build web
- 배포: cp build/web/* /var/www/privseai/build/web/

## 작업 목록 (순서대로)
1. Fix /couple endpoint (legacy_routes.py:639 — missing static/home.html)
2. Add supplier_service.dart connecting to /supplier/* API
3. Update business_dashboard_screen.dart to use real API
4. Add missing routes to main.dart
5. Flutter build + deploy
6. curl test each endpoint

## 중요
- Run flutter analyze, fix errors, build, deploy
- Report all changes and test results
- Do NOT ask questions — make best-effort decisions
"""
)
```

## Pitfalls

- **Long-running workers may timeout** — the terminal tool has a 5-minute default timeout; set `timeout` explicitly for build steps
- **Worker output is a summary** — if the worker makes 10 changes, the summary might only mention 3. For verifiable work, have it return file paths or HTTP status codes
- **Overlapping with tmux agents** — don't cron a task that's already assigned to a tmux agent unless the tmux agent is stuck
- **Memory is NOT shared** — cron workers don't have access to the main session's memory or USER.md. Include everything in the prompt

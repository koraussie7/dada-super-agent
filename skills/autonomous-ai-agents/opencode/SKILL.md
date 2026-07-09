---
name: opencode
description: "Delegate coding to OpenCode CLI (features, PR review)."
version: 1.2.0
author: Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [Coding-Agent, OpenCode, Autonomous, Refactoring, Code-Review]
    related_skills: [claude-code, codex, hermes-agent]
---

# OpenCode CLI

Use [OpenCode](https://opencode.ai) as an autonomous coding worker orchestrated by Hermes terminal/process tools. OpenCode is a provider-agnostic, open-source AI coding agent with a TUI and CLI.

## When to Use

- User explicitly asks to use OpenCode
- You want an external coding agent to implement/refactor/review code
- You need long-running coding sessions with progress checks
- You want parallel task execution in isolated workdirs/worktrees

## Prerequisites

- OpenCode installed: `npm i -g opencode-ai@latest` or `brew install anomalyco/tap/opencode`
- Auth configured: `opencode auth login` or set provider env vars (OPENROUTER_API_KEY, etc.)
- Verify: `opencode auth list` should show at least one provider
- Git repository for code tasks (recommended)
- `pty=true` for interactive TUI sessions

## Binary Resolution (Important)

Shell environments may resolve different OpenCode binaries. If behavior differs between your terminal and Hermes, check:

```
terminal(command="which -a opencode")
terminal(command="opencode --version")
```

If needed, pin an explicit binary path:

```
terminal(command="$HOME/.opencode/bin/opencode run '...'", workdir="~/project", pty=true)
```

## One-Shot Tasks

Use `opencode run` for bounded, non-interactive tasks:

```
terminal(command="opencode run 'Add retry logic to API calls and update tests'", workdir="~/project")
```

Attach context files with `-f`:

```
terminal(command="opencode run 'Review this config for security issues' -f config.yaml -f .env.example", workdir="~/project")
```

Show model thinking with `--thinking`:

```
terminal(command="opencode run 'Debug why tests fail in CI' --thinking", workdir="~/project")
```

Force a specific model:

```
terminal(command="opencode run 'Refactor auth module' --model openrouter/anthropic/claude-sonnet-4", workdir="~/project")
```

## Interactive Sessions (Background)

For iterative work requiring multiple exchanges, start the TUI in background:

```
terminal(command="opencode", workdir="~/project", background=true, pty=true)
# Returns session_id

# Send a prompt
process(action="submit", session_id="<id>", data="Implement OAuth refresh flow and add tests")

# Monitor progress
process(action="poll", session_id="<id>")
process(action="log", session_id="<id>")

# Send follow-up input
process(action="submit", session_id="<id>", data="Now add error handling for token expiry")

# Exit cleanly — Ctrl+C
process(action="write", session_id="<id>", data="\x03")
# Or just kill the process
process(action="kill", session_id="<id>")
```

**Important:** Do NOT use `/exit` — it is not a valid OpenCode command and will open an agent selector dialog instead. Use Ctrl+C (`\x03`) or `process(action="kill")` to exit.

### TUI Keybindings

| Key | Action |
|-----|--------|
| `Enter` | Submit message (press twice if needed) |
| `Tab` | Switch between agents (build/plan) |
| `Ctrl+P` | Open command palette |
| `Ctrl+X L` | Switch session |
| `Ctrl+X M` | Switch model |
| `Ctrl+X N` | New session |
| `Ctrl+X E` | Open editor |
| `Ctrl+C` | Exit OpenCode |

### Resuming Sessions

After exiting, OpenCode prints a session ID. Resume with:

```
terminal(command="opencode -c", workdir="~/project", background=true, pty=true)  # Continue last session
terminal(command="opencode -s ses_abc123", workdir="~/project", background=true, pty=true)  # Specific session
```

## Common Flags

| Flag | Use |
|------|-----|
| `run 'prompt'` | One-shot execution and exit |
| `--continue` / `-c` | Continue the last OpenCode session |
| `--session <id>` / `-s` | Continue a specific session |
| `--agent <name>` | Choose OpenCode agent (build or plan) |
| `--model provider/model` | Force specific model |
| `--format json` | Machine-readable output/events |
| `--file <path>` / `-f` | Attach file(s) to the message |
| `--thinking` | Show model thinking blocks |
| `--variant <level>` | Reasoning effort (high, max, minimal) |
| `--title <name>` | Name the session |
| `--attach <url>` | Connect to a running opencode server |

## Procedure

1. Verify tool readiness:
   - `terminal(command="opencode --version")`
   - `terminal(command="opencode auth list")`
2. For bounded tasks, use `opencode run '...'` (no pty needed).
3. For iterative tasks, start `opencode` with `background=true, pty=true`.
4. Monitor long tasks with `process(action="poll"|"log")`.
5. If OpenCode asks for input, respond via `process(action="submit", ...)`.
6. Exit with `process(action="write", data="\x03")` or `process(action="kill")`.
7. Summarize file changes, test results, and next steps back to user.

## PR Review Workflow

OpenCode has a built-in PR command:

```
terminal(command="opencode pr 42", workdir="~/project", pty=true)
```

Or review in a temporary clone for isolation:

```
terminal(command="REVIEW=$(mktemp -d) && git clone https://github.com/user/repo.git $REVIEW && cd $REVIEW && opencode run 'Review this PR vs main. Report bugs, security risks, test gaps, and style issues.' -f $(git diff origin/main --name-only | head -20 | tr '\n' ' ')", pty=true)
```

## Parallel Work Pattern

Use separate workdirs/worktrees to avoid collisions:

```
terminal(command="opencode run 'Fix issue #101 and commit'", workdir="/tmp/issue-101", background=true, pty=true)
terminal(command="opencode run 'Add parser regression tests and commit'", workdir="/tmp/issue-102", background=true, pty=true)
process(action="list")
```

## Session & Cost Management

List past sessions:

```
terminal(command="opencode session list")
```

Check token usage and costs:

```
terminal(command="opencode stats")
terminal(command="opencode stats --days 7 --models anthropic/claude-sonnet-4")
```

## Tracing Past Work (Session History & Audit)

OpenCode stores ALL session history in a local SQLite database. You can trace what was done, when, by which model, and at what cost.

### CLI-Based Session Browser

```bash
# List all sessions (ID, title, last-updated time)
opencode session list

# Export session as JSON (messages, parts, model info, timestamps)
opencode export <sessionID>
opencode export <sessionID> --sanitize   # redact sensitive data

# Token and cost statistics
opencode stats
```

### DB Schema (SQLite at `~/.local/share/opencode/opencode.db`)

| Table | Description |
|-------|-------------|
| `session` | Each row = one session. Columns: `id`, `title`, `directory`, `version`, `summary_additions`, `summary_deletions`, `summary_diffs`, `time_created`, `time_updated` |
| `message` | Each row = one message in a session. `data` JSON includes `role` (user/assistant), `modelID`, `providerID`, `cost`, `tokens`, `summary.diffs[].filePath/additions/deletions` |
| `part` | Each row = one content part of a message. `data` JSON includes `type: text` with the actual text content, or `type: tool_call`, `type: tool_result` |
| `project` | Project metadata. Links sessions to work directories. |

### SQLite Direct Queries (Deeper Analysis)

```bash
# All sessions with message count
sqlite3 ~/.local/share/opencode/opencode.db "
SELECT s.title, s.directory, datetime(s.time_created/1000,'unixepoch') as created,
       COUNT(m.id) as msgs, s.summary_additions, s.summary_deletions,
       s.summary_files
FROM session s
LEFT JOIN message m ON m.session_id = s.id
GROUP BY s.id ORDER BY s.time_created DESC;
"

# Find sessions that changed files in a specific directory
sqlite3 ~/.local/share/opencode/opencode.db "
SELECT s.title, s.directory, s.summary_files, s.summary_additions, s.summary_deletions,
       substr(s.summary_diffs,1,200) as diffs
FROM session s
WHERE s.directory LIKE '%project-name%'
ORDER BY s.time_created DESC;
"

# Total cost and token usage
sqlite3 ~/.local/share/opencode/opencode.db "
SELECT m.session_id,
       SUM(json_extract(m.data, '$.cost')) as total_cost,
       SUM(json_extract(m.data, '$.tokens.input')) as total_input,
       SUM(json_extract(m.data, '$.tokens.output')) as total_output
FROM message m
WHERE json_extract(m.data, '$.role') = 'assistant'
  AND json_extract(m.data, '$.cost') > 0
GROUP BY m.session_id
ORDER BY total_cost DESC
LIMIT 10;
"
```

### Per-Message Data Shape (from `message.data`)

Each message's `data` JSON contains:
- `role`: `"user"` or `"assistant"`
- `modelID`, `providerID`: which model handled this message
- `cost`: dollar cost (0 if free tier)
- `tokens.input`, `tokens.output`, `tokens.reasoning`: token counts
- `tokens.cache.read`, `tokens.cache.write`: prompt cache usage
- `summary.diffs[]`: array of `{filePath, additions, deletions}` for assistant messages that changed files
- `path.cwd`: working directory at message time
- `time.created`: Unix timestamp in milliseconds

### Obsidian Auto-Export

A script at `/root/obsidian-vault/.scripts/export_opencode_sessions.py` converts OpenCode sessions to Obsidian markdown notes with frontmatter metadata (model, tokens, cost, timestamps).

### Use Cases

| Goal | Command |
|------|---------|
| "What did OpenCode do yesterday?" | `opencode session list` + `opencode export <id>` |
| "How much did last week's work cost?" | `opencode stats` |
| "Which files were changed in session X?" | `opencode export <id> \| python3 -c "import sys,json; d=json.load(sys.stdin); [print(m.get('summary',{}).get('diffs',[])) for m in d.get('messages',[]) if m.get('summary')]"` |
| "Find sessions in project Y" | SQLite query on `session.directory` |
| "Total tokens used by Claude this month" | SQLite aggregate on `data->'$.providerID'` |

### Pitfalls

- `summary_diffs` in the `session` table may be NULL if the session didn't track file diffs (depends on model/provider support)
- The `opencode export` JSON structure nests `info.role`, `info.modelID`, etc. under an `info` key — NOT at the top level. Access as `m['info']['role']`.
- Assistant messages with `parts: []` (empty content) are "thinking" turns — the assistant acknowledged but didn't produce visible output
- Session titles may be unhelpful ("New session - 2026-06-16T02:41:58.196Z") — use the SQLite query to see titles + directories together

## Pitfalls

- Interactive `opencode` (TUI) sessions require `pty=true`. The `opencode run` command does NOT need pty.
- `/exit` is NOT a valid command — it opens an agent selector. Use Ctrl+C to exit the TUI.
- PATH mismatch can select the wrong OpenCode binary/model config.
- If OpenCode appears stuck, inspect logs before killing:
  - `process(action="log", session_id="<id>")`
- Avoid sharing one working directory across parallel OpenCode sessions.
- Enter may need to be pressed twice to submit in the TUI (once to finalize text, once to send).

## Verification

Smoke test:

```
terminal(command="opencode run 'Respond with exactly: OPENCODE_SMOKE_OK'")
```

Success criteria:
- Output includes `OPENCODE_SMOKE_OK`
- Command exits without provider/model errors
- For code tasks: expected files changed and tests pass

## Rules

1. Prefer `opencode run` for one-shot automation — it's simpler and doesn't need pty.
2. Use interactive background mode only when iteration is needed.
3. Always scope OpenCode sessions to a single repo/workdir.
4. For long tasks, provide progress updates from `process` logs.
5. Report concrete outcomes (files changed, tests, remaining risks).
6. Exit interactive sessions with Ctrl+C or kill, never `/exit`.

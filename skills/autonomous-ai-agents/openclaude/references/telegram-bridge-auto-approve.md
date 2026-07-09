# Telegram Bridge — Permission Approval Architecture (v3)

## Context

OpenClaude requires tool-use approval per-invocation (default: interactive "y/n" prompt). In a Telegram bot bridge (non-interactive stdin/stdout mode), this requires programmatic handling. The bridge uses a **two-tier strategy**: `acceptEdits` for auto-approval of file operations, plus interactive Telegram inline keyboard for shell commands.

## Architecture Evolution

| Version | Approach | Permission Delivery | Status |
|---------|----------|-------------------|--------|
| **v1** | `stdin=DEVNULL` + `proc.communicate()` | All bash commands silently blocked | ❌ Superseded |
| **v2** | `cat file \| openclaude` bash pipe + polling loop | `proc.stdin` went to `cat`, not openclaude — responses never delivered | ❌ **Bug: broken** |
| **v3 (current)** | Direct `proc.stdin.write()` + `asyncio.Event` waiting | `proc.stdin` connects directly to openclaude | ✅ Working |

## v3 Architecture

### How It Works

1. Prompt is written **directly to `proc.stdin`** (not via bash pipe)
2. Two concurrent readers monitor **both stdout and stderr** via `asyncio.TaskGroup`
3. When a line matches `PERMISSION_RE` or `PROMPT_SUFFIX`, the bridge sends a Telegram inline keyboard with 4 buttons
4. The reader **waits** via `asyncio.Event.wait()` (non-blocking, no busy loop)
5. User taps a button → callback handler sets the event + result
6. Bridge writes `"y\n"` or `"n\n"` to `proc.stdin` → openclaude reads it and continues
7. Result is displayed (approved/denied/timeout)

### ⚠️ CRITICAL: Direct stdin, NOT bash pipe

The **single most important design constraint**: `proc.stdin` must connect **directly** to the openclaude process, NOT through a bash `cat file | openclaude` pipe.

**WRONG (v2 bug):**
```python
proc = await asyncio.create_subprocess_exec(
    "/bin/bash", "-c",
    f"cat {tmp} | openclaude ...",  # stdin pipe goes to cat, not openclaude
    stdin=asyncio.subprocess.PIPE,
)
# Writing to proc.stdin sends bytes to cat (already finished), not to openclaude
proc.stdin.write(b"y\n")  # ☠️ This byte goes NOWHERE
```

**CORRECT (v3):**
```python
proc = await asyncio.create_subprocess_exec(
    OPENCLAUDE_BIN, "--provider", "openai",
    "--model", "deepseek-v4-flash",
    "--bare", "--permission-mode", "acceptEdits",
    "-p", "Answer",
    stdin=asyncio.subprocess.PIPE,  # ← connects directly to openclaude
    stdout=asyncio.subprocess.PIPE,
    stderr=asyncio.subprocess.PIPE, # ← must monitor stderr too!
)

# Write prompt directly
proc.stdin.write(prompt.encode())
await proc.stdin.drain()

# Later, when permission is needed:
proc.stdin.write(b"y\n")  # ✅ Goes directly to openclaude
await proc.stdin.drain()
```

### Permission Prompt Detection

Both **stdout and stderr** are monitored concurrently:

```python
async def reader(stream, label: str):
    """Read both stdout and stderr for permission prompts."""
    while True:
        line_bytes = await stream.readline()
        if not line_bytes:
            break
        line = line_bytes.decode("utf-8", errors="replace").rstrip("\n\r")
        if not line:
            continue
        if label == "stderr" and "Warning" in line:
            continue

        log.info(f"OC {label}: {line[:300]}")  # ← log everything for debugging

        if is_permission_prompt(line):
            # Handle the prompt...
        elif label == "stdout":
            output_lines.append(line)

# In TaskGroup:
async with asyncio.TaskGroup() as tg:
    tg.create_task(reader_stdout())  # reads proc.stdout
    tg.create_task(reader_stderr())  # reads proc.stderr
```

### Event-Based Waiting (v3)

Replaces the old polling loop with clean `asyncio.Event`:

```python
async def request_permission(chat_id, message_id, prompt_line, details, timeout=120):
    request_id = uuid.uuid4().hex[:12]
    event = asyncio.Event()
    result_holder = {"result": False, "always": False}

    _permission_events[request_id] = {
        "event": event, "result": result_holder, "chat_id": chat_id,
    }

    # Send Telegram inline keyboard with 4 buttons
    # ...

    try:
        await asyncio.wait_for(event.wait(), timeout=timeout)
        result = result_holder["result"]
    except asyncio.TimeoutError:
        result = False

    _permission_events.pop(request_id, None)

    if result_holder.get("always"):
        _session_mode[chat_id] = "auto"  # 🎯 persist across messages
    elif result_holder.get("skip_all"):
        _session_mode[chat_id] = "skip"

    return result
```

### Session Modes

| Mode | Trigger | Effect | Persistence |
|------|---------|--------|-------------|
| `auto` | ♾️ Always Allow button | Auto-approves all remaining prompts in session | Across messages, until `/new` or `/reset` |
| `skip` | ⏭ Skip All button | Auto-denies all remaining prompts | Same |
| `None` | Default | Each prompt shown via inline keyboard | N/A |

### Callback Data Format

`perm_{action}_{12-hex-uuid}`
- `perm_a_abc123` — Approve
- `perm_d_abc123` — Deny
- `perm_s_abc123` — Skip All
- `perm_al_abc123` — Always Allow

### Inline Keyboard Layout

```
Row 1: [✅ Approve]  [❌ Deny]
Row 2: [⏭ Skip All] [♾️ Always Allow]
```

### Timeout Behavior

- 120s timeout per prompt (`asyncio.wait_for`)
- On timeout: auto-deny, edit message to show "⏱️ Timeout — denied"
- Cleanup: `_permission_events.pop(request_id, None)`

## Permission Mode Reference (Root Compatibility)

| Mode | Root? | What it Auto-Approves | Pitfall |
|------|:-----:|:----------------------|:--------|
| **(none — default)** | ✅ | Asks for everything; "y\\n" on stdin answers each prompt | Requires stdin input; unreliable in `-p` mode |
| `acceptEdits` | ✅ | Edit tool + fs Bash (mkdir, touch, rm, mv, cp, sed) | ❌ Does NOT cover Write or general Bash |
| `auto` | ✅ | AI classifier decides; safe ops approved, dangerous blocked | ⏱️ May timeout on complex prompts |
| `dontAsk` | ✅ | — | ❌ Auto-REJECTS everything — NOT useful |
| `bypassPermissions` | ❌ | Same as `--dangerously-skip-permissions` | Blocked by root |
| `--dangerously-skip-permissions` | ❌ | Truly skips all prompts | Blocked by root |

## What `acceptEdits` Auto-Approves

| Auto-Approved | Still Prompts |
|--------------|--------------|
| Edit tool (file modifications) | Write tool (file creation/overwrite) |
| Bash: mkdir, touch, rm, rmdir, mv, cp, sed | Bash: git, npm, pip, curl, apt, etc. |

## Provider Authentication

OpenClaude with OpenCode Zen API needs these **environment variables** set:

```
OPENAI_API_KEY=sk-...
OPENAI_BASE_URL=https://opencode.ai/zen/go/v1
```

**And** the `--provider openai` CLI flag — the config file's `"provider": "openai"` is ignored in `-p` mode when spawned non-interactively.

## Restart After Change

```bash
pm2 restart openclaude-bridge
```

## Verification

Check bridge log for successful start:
```bash
tail -5 /root/openclaude-bridge/bridge.log
# Expected: "Starting poll from offset N"
```

Test with a message that triggers a shell command:
```
@dadaopenclaude_bot show me the current directory
```
Expected: inline keyboard appears with [✅ Approve] [❌ Deny] etc.

## Server-Specific

- **Bridge location**: `/root/openclaude-bridge/bridge.py`
- **PM2 name**: `openclaude-bridge`
- **Bot**: @dadaopenclaude_bot
- **Allowed user**: 655998421
- **Timeout**: 120s per prompt
- **Regex matches**: Both stdout and stderr streams

# Memory Char Limits: Config vs Defaults

The MemoryStore in `agent/memory_manager.py` enforces separate character limits for the `memory` and `user` targets:

```python
def _char_limit(self, target: str) -> int:
    if target == "user":
        return self.user_char_limit
    return self.memory_char_limit
```

## Where the Limits Come From

| Attribute | Config key | Default |
|-----------|-----------|---------|
| `memory_char_limit` | `memory.memory_char_limit` | 2,200 |
| `user_char_limit` | (no dedicated key — see below) | 1,375 (hardcoded default) |

The `user_char_limit` is **not separately configurable** via `config.yaml` in the current codebase. When the `memory` section in config.yaml has a `memory_char_limit` value, it only applies to `memory` target entries (the agent's notes), not the `user` target (the user profile).

### Default Values at Init

From `agent/memory_manager.py`, the `MemoryStore.__init__` reads from config:

```python
# In MemoryStore.__init__:
memory_config = config.get("memory", {})
self.memory_char_limit = memory_config.get("memory_char_limit", 2200)
self.user_char_limit = memory_config.get("user_char_limit", 1375)  # hardcoded default, no config key
```

So `memory_char_limit` is overridable in config.yaml, while `user_char_limit` has a hardcoded default of **1,375 chars** that is NOT adjustable via config keys.

## Why This Matters for Cron Maintenance

When performing memory maintenance from a cron job (where `memory()` tool is unavailable):

| Config state | MEMORY.md limit | USER.md limit |
|-------------|-----------------|---------------|
| `memory_char_limit: 2200` (no `user_char_limit`) | 2,200 | 1,375 |
| No `memory` config section at all | 2,200 (default) | 1,375 (default) |
| `user_char_limit` key added in future | Varies | Varies |

**⚠️ Pitfall:** An agent that hardcodes 2,200 for both targets will fail to detect when USER.md is near its 1,375-char limit. In the current codebase, USER.md has a stricter budget — an agent reading user memory at 1,260 chars thinks it's at 57% capacity (against 2,200), when it's actually at 91.6% (against 1,375) and should trigger compression.

## How to Verify at Runtime

When the `memory()` tool is available (interactive CLI/gateway sessions), call `memory(action='add', ..., target='user')` with a tiny probe entry — the error/response includes the current usage percentage. **Delete the probe entry immediately** if it succeeds.

When the `memory()` tool is NOT available (cron), use these methods:

1. **Read the source code** — Check `agent/memory_manager.py` for the `_char_limit` method and `__init__` defaults:
   ```bash
   grep -A 5 "self.user_char_limit" ~/.hermes/hermes-agent/agent/memory_manager.py
   grep -A 5 "self.memory_char_limit" ~/.hermes/hermes-agent/agent/memory_manager.py
   ```

2. **Conservative approach for cron** — Always use 1,375 for USER.md unless you have verified otherwise. This ensures you don't miss a compression threshold. For MEMORY.md, use 2,200 (or whatever `memory_char_limit` says in config.yaml).

3. **Read the actual file content length** — Focus on content length vs the known limit rather than trying to detect the limit dynamically.

## Related

- See `references/memory-internals.md` for the full cron maintenance workflow
- The `MemoryStore.__init__` is in `agent/memory_manager.py` (~line 60-90)

# OpenCode Global Rules & Shared Workspace

## Global AGENTS.md

OpenCode supports **global rules** at `~/.config/opencode/AGENTS.md` that apply to ALL OpenCode sessions, regardless of project directory.

### Location & Precedence

```
1. Local AGENTS.md (project dir) — highest priority
2. ~/.config/opencode/AGENTS.md — global fallback
3. ~/.claude/CLAUDE.md — Claude Code compatibility fallback
```

The first matching file in each category wins.

### Contents for Shared Workspace Integration

This global rules file tells OpenCode agents about the shared project workspace:

```markdown
# OpenCode Global Rules

## 🤝 Shared Project Workspace

This server has a shared project workspace at `~/shared-projects/` used by ALL AI agents (Hermes, OpenClaw, OpenCode).

### Instructions

1. Read `~/shared-projects/current-task.md` before starting any work
2. Update `current-task.md` when starting/finishing tasks
3. Log decisions in `projects/<name>.md` under "📝 결정사항"
4. Run `ls ~/shared-projects/projects/` to see all registered projects
```

### Reference from opencode.json

You can also reference instruction files via `opencode.json`:

```json
{
  "$schema": "https://opencode.ai/config.json",
  "instructions": ["AGENTS.md", "docs/standards.md"]
}
```

Global config lives at `~/.config/opencode/opencode.json`.

## How OpenCode Sees the Shared Workspace

OpenCode agents discover the workspace through:

1. **Global AGENTS.md** (`~/.config/opencode/AGENTS.md`) — loaded every session
2. **Direct read_file/search_files** — agents can access any file on the server filesystem
3. **No API calls needed** — same filesystem, same server

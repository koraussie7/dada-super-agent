---
name: shared-project-workspace
description: Cross-agent shared project workspace at ~/shared-projects/ for Hermes + OpenClaw context sharing.
tags: [workspace, collaboration, context-sharing]
---

# Shared Project Workspace

**Location:** `~/shared-projects/`

This workspace lets **Hermes** and **OpenClaw agents** share project status, decisions, and context through simple markdown files on the filesystem.

## Structure

```
~/shared-projects/
├── project-registry.md   ← 전체 프로젝트 목록
├── current-task.md        ← 지금 하고 있는 작업
└── projects/
    ├── <project-name>.md  ← 프로젝트별 상태/결정/노트
    └── ...
```

## Rules

1. **Always update `current-task.md`** when starting or finishing work
2. **Always update `project-registry.md`** when adding/removing projects
3. **Use `projects/<name>.md`** for per-project details: 완료된 작업, 결정사항, 이슈
4. **OpenClaw agents** can read these files via `read_file()` or `search_files()` - they share the same filesystem
5. **OpenCode agents** can read via `cat` or `echo` in bash (NOT `read_file` — it's blocked for external directories; use `--dangerously-skip-permissions` or just use bash commands)
6. **Keep it concise** - one page per project, bullet points preferred

## Agent-specific config files

| Agent | File to update |
|-------|---------------|
| **OpenClaw** | `~/.openclaw/workspace/AGENTS.md` |
| **OpenCode** | `~/.config/opencode/AGENTS.md` |

Each should have a section pointing agents to `~/shared-projects/`.

## When to update

- ✅ 작업 시작/완료 시 → `current-task.md`
- ✅ 새로운 결정사항 → `projects/<name>.md` 의 "결정사항" 섹션
- ✅ 프로젝트 추가/제거 → `project-registry.md`
- ✅ 에이전트 전환 시 (Hermes → OpenClaw, or vice versa)

## Template for project files

For a concrete example of the current workspace state (projects tracked, file tree, status), see `references/workspace-snapshot.md`.

```markdown
# Project Name

## 📋 개요
Brief description.

## ✅ 완료된 작업
- What was done

## ⚠️ 이슈
- Known issues

## 📝 결정사항
- date: decision made
```

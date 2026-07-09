# Superpowers (obra/superpowers) — Skill Catalog

Complete reference for all 14 Superpowers skills installed in Hermes.

Source: https://github.com/obra/superpowers
Installed: `/root/.hermes/skills/superpowers/<name>/`
Tap: `hermes skills tap add obra/superpowers`

---

## Process Skills

### brainstorming
**Trigger:** Before any creative or implementation work.
**Description:** Explores user intent, requirements, and design before writing code. Asks one question at a time to refine the idea, then presents a design spec for approval.
**Rigid/Flexible:** Flexible
**Usage:** First skill in any feature/bugfix workflow.

### dispatching-parallel-agents
**Trigger:** When splitting work across multiple independent agents.
**Description:** Breaks a spec into independent work items, delegates each via subagent, verifies results, then integrates.
**Rigid/Flexible:** Rigid
**Usage:** For large features that decompose into parallel tracks.

### executing-plans
**Trigger:** When executing a previously-written implementation plan.
**Description:** Loads a plan from `docs/superpowers/plans/`, creates TodoWrite items for each task, executes sequentially, marks items done, and commits after each.
**Rigid/Flexible:** Rigid

### subagent-driven-development
**Trigger:** When delegating tasks to subagents.
**Description:** Has subagents build independent tasks in parallel, reviews their output, and assembles the final result. Includes quality gates and cross-check validation.
**Rigid/Flexible:** Rigid

### systematic-debugging
**Trigger:** On any bug report, test failure, or unexpected behavior.
**Description:** ATR (Assume → Test → Revise) cycle: capture symptoms, form hypotheses, test cheapest-first, verify fix didn't break related functionality.
**Rigid/Flexible:** Rigid

### test-driven-development
**Trigger:** When building new features, fixing bugs, or refactoring.
**Description:** Red-Green-Refactor cycle. Write failing test first, make it pass, then refactor. Commits at each phase. Tests must pass before and after.
**Rigid/Flexible:** Rigid

### verification-before-completion
**Trigger:** Before marking any task done.
**Description:** Runs a checklist: tests pass, linter clean, no debug prints, no TODOs left, edge cases handled, documentation updated.
**Rigid/Flexible:** Rigid

---

## Code Review Skills

### requesting-code-review
**Trigger:** When code is ready for a PR or review request.
**Description:** Checks for common issues (hardcoded values, logging secrets, missing error handling), then formats the diff for reviewer with clear context.
**Rigid/Flexible:** Rigid

### receiving-code-review
**Trigger:** When a code review comes back with changes requested.
**Description:** Read comments carefully, address each with fix or rationale, explain changes clearly in reply. Separate substantive from stylistic feedback.
**Rigid/Flexible:** Flexible

---

## Git Skills

### finishing-a-development-branch
**Trigger:** Before creating a PR or merging a branch.
**Description:** Rebases onto target branch, handles conflicts, ensures clean commit history with conventional commits, creates PR with template.
**Rigid/Flexible:** Rigid

### using-git-worktrees
**Trigger:** When working on multiple branches simultaneously or isolating changes.
**Description:** Creates isolated git worktrees so each feature/bugfix has its own working directory without switching branches in the main repo.
**Rigid/Flexible:** Flexible

---

## Planning Skills

### writing-plans
**Trigger:** When a spec or requirements document exists for a multi-step task.
**Description:** Writes comprehensive implementation plans assuming zero context. Covers which files to touch, what to build, how to test, commit strategy. Saves to `docs/superpowers/plans/`.
**Rigid/Flexible:** Flexible

---

## Meta Skills

### using-superpowers
**Trigger:** Session start (Claude Code only).
**Description:** Enforces skill loading before any response. Includes platform adaptation references (Copilot CLI, Codex, Gemini CLI tool equivalents).
**⚠️ Hermes note:** This skill is designed for Claude Code's `Skill` tool. Hermes uses system prompt `available_skills` scanning instead. Do NOT load on Hermes.

### writing-skills
**Trigger:** When creating or updating a skill.
**Description:** Guides skill authoring: frontmatter, trigger conditions, platform adaptation, checklist items, pitfall documentation.
**Rigid/Flexible:** Flexible

---

## Workflow Chain (recommended)

```
User asks to build X
  → brainstorming (design exploration)
  → writing-plans (implementation plan)
  → subagent-driven-development (parallel execution)
  → verification-before-completion (quality gate)
  → requesting-code-review (PR prep)
  → finishing-a-development-branch (branch cleanup)
```

## Tool Mapping (to Claude Code equivalents)

| Hermes Tool | Claude Code Tool | Used In |
|------------|-----------------|---------|
| `delegate_task` | `ClaudeCode` subagent | subagent-driven-development |
| `todo` | `TodoWrite` / `TodoRead` | executing-plans, verification |
| `skill_view` | `Skill` | All (skill loading) |
| `terminal` | `Bash` | All (execution) |
| `patch` | `Edit` | All (code changes) |

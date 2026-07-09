# Authoring Hermes-Agent Skills (in-repo)

Two places a SKILL.md can live:
1. **User-local:** `~/.hermes/skills/<category>/<name>/SKILL.md` — created via `skill_manage(action='create')`
2. **In-repo:** `skills/<category>/<name>/SKILL.md` — committed with the package; use `write_file` + `git add`

## Required Frontmatter
```yaml
---
name: my-skill-name          # lowercase, hyphens, ≤64 chars
description: Use when <trigger>. <one-line behavior>.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [short, descriptive, tags]
    related_skills: [other-skill]
---
```

## Size Limits
- Description: ≤1024 chars
- Full SKILL.md: ≤100,000 chars (aim for 8-15k)
- Split into `references/*.md` if pushing past 20k

## Peer-Matched Structure
```
# <Title>
## Overview
## When to Use
## <Topic sections>
## Common Pitfalls
## Verification Checklist
```

## Directory Placement
`skills/<category>/<skill-name>/SKILL.md`. Pick closest existing category.

## Workflow
1. Survey peers in the target category
2. Draft with `write_file` to `skills/<category>/<name>/SKILL.md`
3. Validate locally
4. `git add + commit`

## Editing Existing In-Repo Skills
- Small fix: `skill_manage(action='patch', name=..., old_string=..., new_string=...)`
- Major rewrite: `write_file` the whole SKILL.md (or `skill_manage(action='edit')`)
- Supporting files: `skill_manage(action='write_file', file_path='references/...')`

## Pitfalls
1. **Using `skill_manage(action='create')` for in-repo skills** — writes to `~/.hermes/skills/`, not the repo tree
2. **Leading whitespace before `---`** — validator checks `content.startswith("---")`
3. **Description too generic** — start with "Use when ..."
4. **Current session won't see new skills** — loader is cached at session start

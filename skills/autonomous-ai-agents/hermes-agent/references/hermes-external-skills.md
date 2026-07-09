# Hermes External Skill Integration

Import skills from external repositories (ECC, community skills, MCP plugin skills) into Hermes' skill directory.

## Superpowers (obra/superpowers) — Direct Install

[obra/superpowers](https://github.com/obra/superpowers) provides 14 battle-tested skills (TDD, planning, debugging, code review, etc.) compatible with the agentskills.io format.

### Method A: Tap (recommended for browsing)
```bash
hermes skills tap add obra/superpowers
hermes skills search superpowers
```
The skills become browsable via `hermes skills search`. Install individually:
```bash
hermes skills install skills-sh/obra/superpowers/<skill-name>
```

### Method B: Direct clone + copy (bulk install)
```bash
git clone --depth 1 https://github.com/obra/superpowers.git /tmp/superpowers
mkdir -p ~/.hermes/skills/superpowers
for skill_dir in /tmp/superpowers/skills/*/; do
    skill_name=$(basename "$skill_dir")
    mkdir -p ~/.hermes/skills/superpowers/"$skill_name"
    cp "$skill_dir/SKILL.md" ~/.hermes/skills/superpowers/"$skill_name/SKILL.md"
    [ -d "$skill_dir/references" ] && cp -r "$skill_dir/references" ~/.hermes/skills/superpowers/"$skill_name/"
done
```

All 14 skills appear under `superpowers/` category in `hermes skills list`.

### Skill List (obra/superpowers)
brainstorming, dispatching-parallel-agents, executing-plans, finishing-a-development-branch, receiving-code-review, requesting-code-review, subagent-driven-development, systematic-debugging, test-driven-development, using-git-worktrees, using-superpowers, verification-before-completion, writing-plans, writing-skills

### Namespace Conflicts
Superpowers skills share names with Hermes built-in or hub-installed skills (writing-plans, requesting-code-review, subagent-driven-development). The superpowers versions install to `~/.hermes/skills/superpowers/<name>/` — load explicitly via `/skill name` in session. The default name lookup prefers the non-superpowers version when both exist with the same name.

## ECC (Enhanced Coding Capabilities)
```bash
npm install -g ecc-universal
ecc install --profile core
```

## Agent Skills (agentskills.io) → Hermes Import
External skills published under the [Agent Skills specification](https://agentskills.io/specification) follow a `SKILL.md` format compatible with Hermes.

### Conversion Workflow
1. Clone the external repo: `git clone --depth 1 https://github.com/owner/repo.git`
2. Survey skills in `skills/` directory
3. Create Hermes skills via `skill_manage(action='create', category='...', name='...', content='...')`
4. Translate Claude Code-specific triggers to Hermes equivalents

### Format Differences
| Aspect | Agent Skills | Hermes |
|--------|-------------|--------|
| Frontmatter | name, description only | name, description, version, author, license, metadata.hermes |
| Body | Harness-agnostic | Hermes tool references |
| Install target | `~/.claude/skills/` | `~/.hermes/skills/<cat>/<name>/` |

## External Agent Tools
- **claude-mem**: `npx claude-mem install --ide hermes`
- **agentic-stack**: Portable `.agent/` folder across 11+ harnesses
- **ECC profiles**: `ecc install --profile developer`

## ECC Skills Worth Importing
search-first, tdd-workflow, continuous-learning, cost-aware-llm-pipeline, security-scan, mcp-server-patterns, eval-harness, autonomous-loops

## Pitfalls
- Not all 149 ECC skills should be imported — many are Claude Code-specific
- ECC updates weekly: `npm update -g ecc-universal`
- MCP configs from ECC can be merged into Hermes config.yaml

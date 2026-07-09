# Importing Third-Party Agent Skill Packs into Hermes

When the user shares a GitHub URL for an agent framework (ECC, Mem0, etc.), the workflow is: install the package, then import its skills/rules into the local agent environment (Claude/Codex) and optionally into Hermes.

## Example: ECC (Enhanced Coding Capabilities)

ECC: https://github.com/affaan-m/ECC — 182K★, universal agent harness system with 232 skills, 60 agents, 15-language rules.

### Step 1: Install via npm

```bash
npm install -g ecc-universal
```

This installs the `ecc` CLI and all its skills/agents/rules to `/usr/lib/node_modules/ecc-universal/`.

### Step 2: Install ECC into the local agent environment

```bash
# Install to the Claude Code / local-agent environment
ecc install --profile core      # Minimal: 6 modules (rules, agents, commands, hooks, configs, workflows)
ecc install --profile developer # Engineering profile: 9 modules
ecc install --profile full      # Complete: 20 modules
```

This writes ECC rules/skills/commands/hooks to `~/.claude/` including:
- `~/.claude/rules/` — 15 language-specific rule sets (typescript, python, go, rust, etc.)
- `~/.claude/skills/` — 183 workflow skills  
- `~/.claude/commands/` — 79 slash commands
- `~/.claude/.mcp.json` — MCP server configs (GitHub, Context7, Exa, Memory, Playwright, Sequential Thinking)

### Step 3: Import select skills into Hermes

```bash
mkdir -p ~/.hermes/skills/ecc-imports

# Copy curated skills from ECC to Hermes
ECC_SKILLS=/usr/lib/node_modules/ecc-universal/skills
HERMES_SKILLS=~/.hermes/skills/ecc-imports

# Core development skills
for skill in agent-harness-construction coding-standards search-first \
  continuous-learning cost-aware-llm-pipeline backend-patterns \
  autonomous-loops eval-harness iterative-retrieval verification-loop; do
  [ -d "$ECC_SKILLS/$skill" ] && cp -r "$ECC_SKILLS/$skill" "$HERMES_SKILLS/"
done

# Agent-specific skills  
for skill in configure-ecc claude-api code-tour content-engine \
  blueprint tdd-workflow security-review security-scan \
  skill-stocktake mcp-server-patterns; do
  [ -d "$ECC_SKILLS/$skill" ] && cp -r "$ECC_SKILLS/$skill" "$HERMES_SKILLS/"
done
```

Hermes auto-discovers skills in `~/.hermes/skills/` — no config change needed. The imported skills appear with `skill_view()` and are loadable by name.

### Step 4: Check ECC status

```bash
ecc status --json     # State store health
ecc list-installed    # What's deployed
ecc catalog profiles  # Available profiles
ecc catalog components --family language  # Available language rules
```

## Example: Mem0 (Memory Layer)

Mem0: https://github.com/mem0ai/mem0 — intelligent memory layer for AI with 91.6 LoCoMo benchmark.

### Install

```bash
# Python library
pip install mem0ai

# CLI
npm install -g @mem0/cli

# Agent skills (for Claude Code, Codex, Cursor, etc.)
npx skills add https://github.com/mem0ai/mem0 --skill mem0          # SDK reference
npx skills add https://github.com/mem0ai/mem0 --skill mem0-cli      # CLI reference
npx skills add https://github.com/mem0ai/mem0 --skill mem0-integrate # Integration pipeline
```

### Sign up as an agent

```bash
mem0 init --agent --agent-caller <your-harness-name>
mem0 add "memory content"
mem0 search "query"
```

### Import Mem0 skills into Hermes

```bash
# Find where skills were installed (usually in the current project or ~/.claude/skills/)
find ~/.claude/skills ~/projects -name '*mem0*' -type d 2>/dev/null
cp -r <path-to-mem0-skill> ~/.hermes/skills/ecc-imports/
```

## Pitfalls

- **npm install -g is server-wide** — ECC and similar tools install to `/usr/lib/node_modules/`. Only one version exists globally.
- **`ecc install --target claude` writes to `~/.claude/`** — This is the Claude Code local config, not Hermes. You must manually copy skills to `~/.hermes/skills/` for Hermes to use them.
- **Not all skills import cleanly** — Some ECC skills reference internal commands or hooks that only work in Claude Code. Test with `skill_view(name)` after import to check for broken references.
- **Skills directory is flat** — Hermes discovers skills by name in `~/.hermes/skills/*/SKILL.md`. The `ecc-imports/` subdirectory is just organizational; Hermes reads nested skill dirs recursively.
- **Mem0 Agent Signup is ephemeral** — `mem0 init --agent` creates a temporary API key tied to the agent harness name. The human owner must claim it later with `mem0 init --email <email>`. Without claiming, the key and memories may be lost.

## Converting agentskills.io Format to Hermes Skills

The [Agent Skills specification](https://agentskills.io/specification) is used by Claude Code, Codex CLI, and other harnesses. Hermes uses a different (but compatible) SKILL.md format. When importing skills from agentskills.io repos (e.g., [kepano/obsidian-skills](https://github.com/kepano/obsidian-skills)), convert the format:

### agentskills.io Format (source)

```markdown
---
name: skill-name
description: Description text. Use when...
---

# Skill Name
...
```

### Hermes Format (target)

Same frontmatter structure but with `skill_manage(action='create')`:

```bash
# 1. Clone the repo
git clone https://github.com/kepano/obsidian-skills.git /tmp/obsidian-skills

# 2. Read each SKILL.md and create Hermes skill
# Use skill_manage(action='create', name='<name>', category='<category>', content='<content>')

# 3. Copy reference files as supporting files
# Use skill_manage(action='write_file', name='<name>', file_path='references/<file>', file_content='<content>')
```

### Conversion Notes

- **Frontmatter maps directly** — Hermes reads `name` and `description` from the same YAML frontmatter format.
- **Category** — Use a logical category (e.g., `obsidian`, `workflow`, `research`) so skills group properly.
- **Reference files** — agentskills.io skills often have a `references/` directory. Create them with `skill_manage(action='write_file')` at `references/<name>.md`.
- **Templates** — If the skill includes starter files, create them at `templates/<name>`.
- **Scripts** — If the skill includes runnable scripts, create them at `scripts/<name>`.
- **Update SKILL.md pointers** — After adding reference files, update the SKILL.md to mention them (e.g., "See [references/CALLOUTS.md](references/CALLOUTS.md)").

### Example: obsidian-skills (5 skills)

```python
# Pattern for each skill:
skill_manage(action='create', name='obsidian-markdown',
  category='obsidian',
  content='''---
name: obsidian-markdown
description: Create and edit Obsidian Flavored Markdown...
---
...''')

# Then add supporting files:
skill_manage(action='write_file', name='obsidian-markdown',
  file_path='references/CALLOUTS.md',
  file_content='# Callouts Reference\n...')
```

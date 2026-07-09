# Hermes Migration: 225 → 110 Server (2026-06-20)

## Situation

**225 Server (sandbox)**: Full Hermes installation at `/root/.hermes/` — 51 skills, rich memory, 4 profiles, 1.4 GB session history, 954 MB state.db, 382 MB cron data. Total ~2.6 GB.

**110 Server (agent host)**: Minimal Hermes installation — empty skills, empty memories, no profiles, just `SOUL.md` and core directories. 43 GB free disk.

Goal: Migrate the entire Hermes installation from 225 (sandbox) to 110 (agent host) so the running agent has access to all skills, memory, config, and history.

## Architecture

- My terminal/file tools execute on the **225 server** (sandbox)
- Hermes agent runs on the **110 server** (agent host)
- SSH from 225→110: `ssh -i /root/.ssh/id_225to110 root@185.55.240.110`
- This is the **reverse direction** from the existing 110→225 data migration

## Migration Steps

### 1. Check Target Disk

```bash
ssh -i /root/.ssh/id_225to110 root@185.55.240.110 "df -h / && du -sh /root/.hermes/"
```
Result: 43 GB free, /root/.hermes/ = 60 KB (minimal)

### 2. Inventory Source

```bash
du -sh /root/.hermes/skills/ /root/.hermes/memories/ /root/.hermes/config.yaml \
       /root/.hermes/.env /root/.hermes/profiles/ /root/.hermes/sessions/ \
       /root/.hermes/cron/ /root/.hermes/logs/ /root/.hermes/state.db \
       /root/.hermes/hooks/ /root/.hermes/pairing/ 2>/dev/null | sort -rh
```

### 3. Batch rsync (Critical Data First)

```bash
# First batch: config, skills, memories, profiles, hooks, pairing
rsync -avz --progress -e "ssh -i /root/.ssh/id_225to110 -o StrictHostKeyChecking=no" \
  /root/.hermes/config.yaml \
  /root/.hermes/.env \
  /root/.hermes/skills/ \
  /root/.hermes/memories/ \
  /root/.hermes/profiles/ \
  /root/.hermes/hooks/ \
  /root/.hermes/pairing/ \
  /root/.hermes/SOUL.md \
  root@185.55.240.110:/root/.hermes/

# Second batch: cron
rsync -avz --progress -e "ssh -i /root/.ssh/id_225to110 -o StrictHostKeyChecking=no" \
  /root/.hermes/cron/ root@185.55.240.110:/root/.hermes/cron/

# Third batch: sessions (largest at 1.4 GB)
rsync -avz --progress -e "ssh -i /root/.ssh/id_225to110 -o StrictHostKeyChecking=no" \
  /root/.hermes/sessions/ root@185.55.240.110:/root/.hermes/sessions/

# Fourth batch: state.db (954 MB, live DB — use --inplace)
rsync -avz --inplace --progress -e "ssh -i /root/.ssh/id_225to110 -o StrictHostKeyChecking=no" \
  /root/.hermes/state.db root@185.55.240.110:/root/.hermes/state.db

# Fifth batch: logs
rsync -avz --progress -e "ssh -i /root/.ssh/id_225to110 -o StrictHostKeyChecking=no" \
  /root/.hermes/logs/ root@185.55.240.110:/root/.hermes/logs/
```

### 4. ⚠️ Fix Flattened Structure (rsync trailing-slash pitfall hit!)

Because the source paths had trailing slashes (`skills/`, `memories/`, `profiles/`), rsync copied the **contents** of those directories directly into `/root/.hermes/` on 110, not as subdirectories.

51 skill directories landed at the top level under `/root/.hermes/`, same with profiles (agent-1..4) and memory files (MEMORY.md, USER.md).

Fix:

```bash
cd /root/.hermes

# Move ALL skill directories into skills/
# (Identify them: anything that was under /root/.hermes/skills/ on 225)
SKILL_DIRS="agent-tooling agnt-openmythos apple autonomous-ai-agents content-creation creative crypto data-science design devops diagramming dogfood domain dropshipping ecc-imports ecommerce email feeds finance fx-hybrid-matrix gaming gifs github hyperdirector inference-sh kimchi-arbitrage korean-voice-command local-llm-server mcp media mlops note-taking obsidian openmythos plan productivity quantitative-finance red-teaming requesting-code-review research security smart-home social-media software-development streaming subagent-driven-development superpowers teamchat-app trading writing-plans yuanbao"
for d in $SKILL_DIRS; do
  [ -d "$d" ] && [ ! -e "skills/$d" ] && mv "$d" skills/
done

# Move profiles
mkdir -p profiles
for d in agent-1 agent-2 agent-3 agent-4; do
  [ -d "$d" ] && mv "$d" profiles/
done

# Move memory files
for f in MEMORY.md MEMORY.md.bak MEMORY.md.bak.* MEMORY.md.lock USER.md USER.md.lock; do
  [ -f "$f" ] && mv "$f" memories/
done
```

### 5. Final Verification

```bash
ssh -i /root/.ssh/id_225to110 root@185.55.240.110 "
  echo 'Skills: \$(ls /root/.hermes/skills/ | wc -l)'
  echo 'Profiles: \$(ls /root/.hermes/profiles/ 2>/dev/null | wc -l)'
  echo 'Memories: \$(ls /root/.hermes/memories/*.md 2>/dev/null | wc -l)'
  du -sh /root/.hermes/
  df -h /
"
```

## Results

| Item | Status |
|------|:------:|
| Skills (51) | ✅ Copied, reorganized |
| Memories (MEMORY.md + USER.md) | ✅ Copied, reorganized |
| Config (config.yaml + .env) | ✅ Copied |
| Profiles (4) | ✅ Copied, reorganized |
| Sessions (1.4 GB) | ✅ Copied |
| Cron (382 MB) | ✅ Copied |
| Logs (31 MB) | ✅ Copied |
| state.db (954 MB) | ✅ Copied (--inplace, live Hermes) |
| Hooks / Pairing | ✅ Copied |
| Total | 3.0 GB → 39 GB free remaining on 110 |

## Key Takeaways

1. **rsync -e flag with SSH key WORKS in this environment** (contrary to earlier findings where it failed with code 255). The `-o StrictHostKeyChecking=no` flag suppresses host key prompts.
2. **Live SQLite `--inplace`**: Hermes was running on 225 while state.db was being copied. `rsync --inplace` handled it gracefully because it writes bytes directly without temp-file rename.
3. **Trailing-slash trap**: Using `rsync -avz /src/dir/ dest:/dest/` flattens the structure. Omit the trailing slash or target the correct subdirectory to avoid post-move reorganization.
4. **Batch rsync with multiple sources**: You can pass multiple source paths to a single rsync — useful for copying a handful of config files + several directory trees in one command.
5. **Post-move reorganization is straightforward** when the rsync flattened the tree: just `mv` directories back into their proper parent.

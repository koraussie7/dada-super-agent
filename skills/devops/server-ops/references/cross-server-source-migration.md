# Cross-Server Source Code Migration

Migrating project source code from server A to server B (e.g., 110→225) after removing the dependency on the secondary server.

## Discovery: What's on Server A but Not Server B

```bash
# List source projects on the source server
ssh -p 2222 root@185.55.240.110 "ls /root/"

# Check disk space on destination BEFORE copying
df -h /

# Check if a project already exists locally
ls /root/<project-name>/ 2>/dev/null || echo "NOT on this server"
```

## Rsync with Build-Artifact Exclusions

### Per-Project Exclusion Patterns

| Project Type | Exclusions | Reason |
|-------------|-----------|--------|
| Rust | `target/` | Build artifacts (cargo build rebuilds) |
| Node.js | `node_modules/` | npm/pnpm/yarn install rebuilds |
| Python | `venv/`, `__pycache__/`, `.tox/` | pip install rebuilds |
| Meteor | `.meteor/local/`, `node_modules/` | meteor build rebuilds |
| Git | `.git/` | Clone separately if needed |
| Data | `storage/`, `data/`, `uploads/` | Usually server-specific content |

### Common Rsync Command Template

```bash
rsync -avz --progress -e 'ssh -p 2222' \
  --exclude='target/' \
  --exclude='node_modules/' \
  --exclude='venv/' \
  --exclude='__pycache__/' \
  --exclude='.git/' \
  root@<SOURCE_IP>:/root/<PROJECT>/ /root/<PROJECT>/
```

### Parallel Background Transfers

For multiple large projects, run them in parallel with `background=true` and `notify_on_complete`:

```bash
# Start all transfers simultaneously
# (each gets its own rsync process via background=true)
terminal(command="rsync ... DADA-AI/ ...", background=true, notify_on_complete=true)
terminal(command="rsync ... dada-video/ ...", background=true, notify_on_complete=true)
terminal(command="rsync ... dtube-fork/ ...", background=true, notify_on_complete=true)
```

This lets you keep working or simply wait for all completion notifications.

## Verification After Copy

```bash
# Quick check: key files exist
ls /root/<PROJECT>/<key-file> /root/<PROJECT>/<config-file> 2>/dev/null

# Directory size
du -sh /root/<PROJECT>/

# If the project was already partially on destination (leftover artifacts),
# final size may be larger than expected — check rsync's "total size" line
# for the actual transferred source, not the directory du.
```

## Pitfalls

- **Don't copy `.git/`** unless you specifically need the repo history (usually not needed for local operation)
- **Rust `target/` is huge** — typically 500MB-2GB of build artifacts per project. Always exclude it; `cargo build` regenerates.
- **Side-by-side projects** — destination may already have a newer version (e.g., `dada-super-agent/` on 225 vs `DADA-AI/` from 110). Keep both unless the old one explicitly replaces the new one.
- **ott-project/** may exist on both servers already — check before copying to avoid overwriting.
- **Same project, different name** — source on server A may be named `DADA-AI/` while the running equivalent on server B is named `dada-super-agent/`. Check `PM2` process paths (`pm2 show <name>`) and project file structure before copying. If they're the same project under different names, you don't need to copy — just note the mapping.

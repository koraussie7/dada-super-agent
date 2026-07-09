---
name: git-security-audit
description: "Audit a git repo for leaked secrets, sensitive data, and orphan files — then clean up with gitignore + git rm --cached and verify"
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux, macos]
metadata:
  hermes:
    tags: [git, security, audit, cleanup, secrets, gitignore, posthoc]
    related_skills: [requesting-code-review, github-repo-management]
---

# Git Security Audit

Audit a git repository for **already-committed** sensitive files (secrets, credentials, DB files, build artifacts, venv) and clean them up properly. This is a **post-hoc** cleanup workflow — distinct from pre-commit scanning (see `requesting-code-review`).

## When to Use

- User says "check server status" or "보안 점검" or "레포 상태 확인"
- You find `.env`, `.db`, `venv/`, `node_modules/`, `__pycache__`, or backup files in a `git status` or GitHub web view
- User reports that their repo has security issues or leaked secrets
- After cloning a repo you haven't inspected before
- Periodically on production repos (as part of maintenance)

**This skill vs requesting-code-review:** `requesting-code-review` scans your *staged diff* before committing. This skill scans the *entire tracked repo tree* to find and fix things that should never have been committed in the first place.

## Step 1 — Initial Reconnaissance

```bash
# 1. Check what's tracked that shouldn't be
cd /path/to/repo
git ls-files | grep -iE '\.env|\.db$|venv/|__pycache__|node_modules/|\.log$|\.bak$|\.old$|_backup\.'

# 2. Check git status for untracked/unstaged mess
git status

# 3. Look for backup/orphan files in the root
ls -la *.old *.new *_backup.* *.bak 2>/dev/null

# 4. Check gitignore state
cat .gitignore 2>/dev/null || echo "⚠️  No .gitignore exists!"
```

### Common Red Flags

| Red Flag | Risk | Action |
|----------|------|--------|
| `.env` / `.env.local` / `.env.*` | 🔴 API keys, DB creds, secrets | git rm --cached + gitignore |
| `*.db` / `*.sqlite` / `*.sqlite3` | 🔴 User data, transactions, PII | git rm --cached + gitignore |
| `venv/` / `.venv/` / `env/` | 🟡 10k+ files, bloats repo | git rm --cached -r + gitignore |
| `__pycache__/` / `*.pyc` | 🟡 Build artifacts, noise | git rm --cached -r + gitignore |
| `node_modules/` | 🟡 100k+ files, massive bloat | git rm --cached -r + gitignore |
| `Dockerfile.old` / `web_server_backup.py` | 🟡 Orphan/backup files, confusion | hard delete + git rm |
| `.DS_Store` / `Thumbs.db` | 🟢 OS junk, noise | gitignore + git rm --cached |
| `*.log` | 🟢 Runtime debug data | gitignore + check for secrets |

## Step 2 — Determine Cleanup Strategy

For each leak category, decide:

**A. Delete from tracking but keep on disk** (preferred — user still needs the file locally):
```bash
git rm --cached <file>
```

**B. Delete from tracking AND disk** (for backup files and orphans):
```bash
rm <file>
git rm <file>   # or git rm --cached <file> + rm
```

**C. Delete entire directory from tracking** (venv, pycache):
```bash
git rm --cached -r <directory/>
```

## Step 3 — Update .gitignore

Make sure ALL the categories you found are covered in `.gitignore`:

```gitignore
# Environment files
.env
.env.local
.env.*

# Databases
*.db
*.sqlite
*.sqlite3

# Virtual environments
venv/
.venv/
env/

# Python cache
__pycache__/
*.pyc
*.pyo

# Node
node_modules/

# OS files
.DS_Store
Thumbs.db

# Build artifacts
build/
dist/
*.egg-info/

# Logs
*.log

# IDE files
.idea/
.vscode/
*.swp
*.swo
```

**Check if .gitignore already exists** before overwriting. If it does, append the new patterns:

```bash
cat >> .gitignore << 'EOF'

# === Git Security Audit additions ===
.env.local
*.db
venv/
__pycache__/
EOF
```

## Step 4 — Bulk Cleanup Commands

After .gitignore is updated, run the removals:

```bash
# Clean up individual files
git rm --cached .env.local 2>/dev/null
git rm --cached leaderboard.db transactions.db point_charges.db 2>/dev/null

# Clean up directories
git rm --cached -r server/venv/ 2>/dev/null
git rm --cached -r __pycache__/ 2>/dev/null
git rm --cached -r */__pycache__/ 2>/dev/null

# Remove orphan backup files
rm -f Dockerfile.old Dockerfile.new web_server_backup.py 2>/dev/null
```

**Always check `git status` between steps** to verify the right files are untracked/changed.

## Step 5 — Commit and Push

```bash
git add .gitignore
git add -A  # captures all the rm --cached deletions
git commit -m "security: remove leaked files, update gitignore"
git push
```

### What if push fails (large removal)?

If you removed `venv/` or `node_modules/` (10k-100k files), the commit may be very large:

```bash
# Check commit size first
git diff --cached --stat | tail -5

# If too large, push with generous timeout
GIT_HTTP_POST_BUFFER=524288000 git push origin main
```

## Step 6 — Verify

```bash
# 1. Confirm .gitignore is working
echo "test_sentinel" > .env.local
git status  # should show "nothing to commit" or "untracked" — NOT staged
rm .env.local

# 2. Confirm no more bad files are tracked
git ls-files | grep -iE '\.env|\.db$|venv/|__pycache__'
# Should return empty!

# 3. Check the remote (via browser or API) to confirm it's clean
# The GitHub web UI should no longer show the old files

# 4. Report summary to user
echo "=== Cleanup Summary ==="
echo "Files removed from tracking: <count>"
echo "Gitignore patterns added: <count>"
echo "Backup files deleted: <count>"
echo "Remote: <url> (commit: <hash>)"
```

## Security Note — Rotate Exposed Credentials

If a `.env` or `.env.*` file was committed and pushed (especially to a public repo):

> ⚠️ **WARNING:** Any secrets in the committed file have been exposed in git history. Removing the file from HEAD does NOT remove it from history — the secret is still accessible via `git log` or GitHub file history.
>
> **You MUST:**
> 1. Rotate all API keys, passwords, and tokens in the exposed file
> 2. Regenerate SSH keys, webhook secrets, or any other credentials
> 3. For GitHub, check if any automated scanning has already detected the leak
> 4. Consider using `git filter-branch` or `git filter-repo` for a full history rewrite (only if VERY sensitive — this breaks all forks and clones)
> 5. If the repo is public, the secret should be considered compromised immediately

## Pitfalls

- **Don't accidentally delete files the user needs.** Use `git rm --cached` (not `git rm`) for config files like `.env.local`. The user needs the local copy to run the app.
- **venv/ is huge.** `git rm --cached -r server/venv/` may take a moment. The resulting commit diff can be 200k+ lines. Warn the user if the push is large.
- **Wildcards in git rm.** `git rm --cached __pycache__/` only matches root-level. Use `find . -name __pycache__ -type d` or `git rm --cached -r */__pycache__/` for nested dirs.
- **Already-deleted files.** If the user already deleted a file from disk but it's still tracked, `git rm --cached` will fail. Use `git rm --cached <file>` (same command — if the file doesn't exist on disk, git still untracks it).
- **No gitignore exists.** If the repo has no `.gitignore`, create one with the standard patterns before running cleanup. Without it, `git rm --cached` only removes the files temporarily — any future `git add .` will re-add them.
- **Public repo + env file = instant compromise.** Don't just remove the file — tell the user to rotate keys immediately. GitHub will also scan public repos for known credential patterns.
- **Multiple `.gitignore` files.** Check for `.gitignore` in subdirectories too. Some patterns may need to go in a specific subdirectory's `.gitignore`.
- **Commit size warning.** After removing venv/ or node_modules/, the next push sends a massive deletion diff. If the user is on a slow connection, warn them before pushing.

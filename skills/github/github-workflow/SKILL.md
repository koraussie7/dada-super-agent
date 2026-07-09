---
name: github-workflow
description: "Complete GitHub operations guide — authentication, repo management, PR workflow, code review, issues, CI/CD, secrets, releases, and codebase evaluation."
version: 1.0.0
author: Hermes Agent (auto-curated)
license: MIT
metadata:
  hermes:
    tags: [github, git, code-review, pull-requests, ci-cd, issues, authentication]
    related_skills: [security-audit, requesting-code-review]
---

# GitHub Workflow

Complete guide for GitHub operations with two auth paths: `gh` CLI and `git` + `curl` fallback.

## Reference Files

The detail from absorbed sibling skills is preserved in these references:

| Reference File | Content |
|---|---|
| `references/github-auth.md` | HTTPS tokens, SSH keys, gh CLI login, device code flow |
| `references/github-code-review.md` | PR review, local diff review, inline comments, formal reviews |
| `references/github-pr-workflow.md` | Branch, commit, PR creation, CI monitoring, auto-fix loop, merge |
| `references/github-issues.md` | View, create, manage, triage, label, assign, bulk operations |
| `references/github-repo-management.md` | Clone, create, fork, releases, secrets, branch protection, GitHub Actions |
| `references/git-security-audit.md` | Post-hoc cleanup of committed secrets, large files, and orphaned artifacts |
| `references/codebase-inspection.md` | LOC counting and language breakdown with pygount |
| `references/remote-codebase-analysis.md` | No-clone codebase analysis via public API |

## Quick Reference Table

| Action | `gh` | `git + curl` |
|--------|------|-------------|
| View PR diff | `gh pr diff N` | `git diff main...HEAD` |
| Create PR | `gh pr create --title "..."` | `curl POST /repos/o/r/pulls` |
| Merge PR | `gh pr merge --squash --delete-branch` | `curl PUT /repos/o/r/pulls/N/merge` |
| List issues | `gh issue list` | `curl GET /repos/o/r/issues` |
| Create issue | `gh issue create --title "..."` | `curl POST /repos/o/r/issues` |
| Clone repo | `gh repo clone o/r` | `git clone https://github.com/o/r.git` |
| Create repo | `gh repo create name --public` | `curl POST /user/repos` |
| Fork repo | `gh repo fork o/r --clone` | `curl POST /repos/o/r/forks` + `git clone` |
| Create release | `gh release create v1.0` | `curl POST /repos/o/r/releases` |
| CI check | `gh pr checks` | `curl GET /repos/o/r/commits/SHA/status` |
| Set secret | `gh secret set KEY` | `curl PUT /repos/o/r/actions/secrets/KEY` (+ encryption) |
| Search repos | `gh search repos "term"` | `curl GET /search/repositories?q=term` |

## Fork Remote Push (When `origin` Is Upstream)

When you've cloned from an upstream repo but need to push to your own fork:

### Scenario
```
origin  https://github.com/upstream-owner/repo.git (fetch)
origin  https://github.com/upstream-owner/repo.git (push)  ← 403: no write access!
```

### Detection
- `git push origin main` fails with `403` or `denied`
- `git remote -v` shows only one remote pointing to the upstream URL
- Common when working on a fork but cloning from the original repo

### Fix: Add Fork as Second Remote

```bash
# 1. Find your fork URL
#    - Search Obsidian vault for repo references (프로젝트 (Projects).md, 서버 인프라 (Server Infra).md)
#    - Check GitHub profile: koraussie7/loops-server
#    - Or ask the user

# 2. Add fork as a separate remote (DON'T overwrite origin — keep upstream as fetch source)
git remote add fork https://github.com/YOUR_USER/repo.git

# 3. Push your local commits to the fork
git push fork main

# 4. (Optional) Set fork as default push target
git push --set-upstream fork main
```

### Keep Origin for Upstream Sync
```bash
# Fetch latest from upstream
git fetch origin

# Rebase your work on upstream main
git rebase origin/main

# Push to your fork
git push fork main --force-with-lease
```

### Tips
- **Don't overwrite `origin`** — keeping it pointing to upstream makes syncing easier (`git fetch origin` stays clean)
- **Name the fork remote clearly**: `fork`, `mine`, or your username (`koraussie7`)
- **Obsidian vault** often stores fork URLs in `Hermes Memory/프로젝트 (Projects).md` or `Hermes Memory/서버 인프라 (Server Infra).md` — search there first when a push fails
- After pushing, consider `gh pr create` to submit changes back to upstream

## Pitfalls
- Fine-grained PATs (`github_pat_...`) work for API calls but NOT for `git push` over HTTPS
- GitHub API returns PRs in the `/issues` endpoint — filter with `'pull_request' not in i`
- Unauthenticated rate limit: 60 req/hr — add `Authorization: Bearer <token>` for 5,000 req/hr
- Branch protection requires explicit API configuration
- Device code flow for `gh auth login` blocks until user authorizes (~5 min timeout)

---
name: remote-codebase-analysis
description: >-
  Analyze a Git repository's architecture, tech stack, and code quality entirely
  through public APIs and raw file URLs — no clone, no git, no browser needed.
  Works for GitHub, GitLab, Bitbucket, and any host with raw file access.
triggers:
  - User says "check out this repo" / "code check" / "review [org/repo]" / "analyze this project"
  - User pastes a GitHub/GitLab/Bitbucket URL and asks what it does
  - Pre-clone evaluation: "should I clone this?"
  - Quick architecture assessment of an unfamiliar codebase
---

# Remote Codebase Analysis

Analyze a repo's structure, tech stack, and code quality through public APIs — no clone needed.

## Core Insight

Two endpoints suffice to reconstruct any public repo's structure:

| Endpoint | Purpose |
|:---------|:--------|
| `api.github.com/repos/{owner}/{repo}/contents/{path}` | List files in a directory |
| `raw.githubusercontent.com/{owner}/{repo}/{branch}/{path}` | Read raw file content |

## Procedure

### 1. Repo Metadata
```bash
curl -sL "https://api.github.com/repos/{owner}/{repo}" | jq '{description, language, topics, stargazers_count, forks_count, updated_at, size, license}'
```
Gives language, stars, last push date — enough to decide if it's worth deeper investigation.

### 2. Browse Root Directory
```bash
curl -sL "https://api.github.com/repos/{owner}/{repo}/contents" | jq '.[] | {name, type}'
```
Identify major module boundaries (backend/, web/, packages/, docs/).

### 3. Drill Into Modules
```bash
curl -sL "https://api.github.com/repos/{owner}/{repo}/contents/src" | jq '.[] | {name, type}'
```
Focus on src/, lib/, app/, packages/ — wherever the source lives.

### 4. Read Definition Files
Identify the language + framework via config files:
```bash
curl -sL "https://raw.githubusercontent.com/{owner}/{repo}/main/package.json"
curl -sL "https://raw.githubusercontent.com/{owner}/{repo}/main/Cargo.toml"
curl -sL "https://raw.githubusercontent.com/{owner}/{repo}/main/go.mod"
curl -sL "https://raw.githubusercontent.com/{owner}/{repo}/main/pubspec.yaml"
curl -sL "https://raw.githubusercontent.com/{owner}/{repo}/main/composer.json"
```
Also check: README.md, Dockerfile, Makefile, docker-compose.yaml.

### 5. Read Core Source
```bash
curl -sL "https://raw.githubusercontent.com/{owner}/{repo}/main/{path}" | head -200
```
Hit entry points (main.ts, app.js, index.tsx, lib.rs), ORM schemas
(schema.prisma), route definitions, sample controllers/handlers.

### 6. Test Coverage
```bash
curl -sL "https://api.github.com/repos/{owner}/{repo}/contents" | jq '[.[] | select(.name | test("test|spec|__tests__"; "i")) | .name]'
```
Look for test dirs and spec files to gauge quality culture.

### 7. Activity Level
```bash
curl -sL "https://api.github.com/repos/{owner}/{repo}/commits?per_page=5" | jq '.[] | {sha: .sha[0:7], author: .commit.author.name, date: .commit.author.date, message: .commit.message}'
```
Stale repos (last commit >1 year) may have unpatched vulnerabilities.

## Pitfalls

- **Rate limits**: Unauthenticated = 60 req/hr. Add `Authorization: Bearer $TOKEN` header for 5000 req/hr.
- **Binary files**: Images, PDFs, compiled assets show as files but raw content is unreadable — skip them.
- **Different hosts**: GitLab → `gitlab.com/api/v4/projects/{id}/repository/tree`, raw → `gitlab.com/{owner}/{repo}/-/raw/{branch}/{path}`. Bitbucket → `api.bitbucket.org/2.0`.
- **Pagination**: Large directories (200+ files) paginate. Append `?per_page=100` or follow `Link` header.
- **Monorepos**: Don't stop at root. Drill into `packages/`, `apps/`, `modules/`.
- **Private repos**: 404 without an authenticated token.

## Reference Examples

See `references/onlyfans-clone-analysis.md` for a real-world walkthrough analyzing
the `kritjenwit/onlyfans-clone` NestJS + Next.js codebase end-to-end.

## Verification Checklist

- [ ] Repo metadata readable (description, language, stars)
- [ ] Root structure identified (monolith vs monorepo vs library)
- [ ] Config files found (package manager → framework identified)
- [ ] At least one source file read to validate the stack
- [ ] Test presence/absence assessed
- [ ] Activity level assessed (recent commits timeline)

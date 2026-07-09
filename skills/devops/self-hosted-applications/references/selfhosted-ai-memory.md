---
name: selfhosted-ai-memory
description: "Deploy and manage self-hosted AI memory backends (Mem0, Qdrant, pgvector) as Docker services and connect them to agent harnesses"
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [docker, memory, mem0, vector-db, infrastructure, deployment]
---

# Self-Hosted AI Memory Infrastructure

## Overview

Deploy persistent memory backends for AI agents using Docker. Covers Mem0 (intelligent memory layer with LLM-based extraction + pgvector + hybrid search), and similar memory/vector stores.

## When to Use

- User asks to set up Mem0, Qdrant, Chroma, pgvector, or any memory backend
- Agent needs persistent cross-session memory beyond Hermes' built-in memory
- User wants a self-hosted alternative to cloud memory services

## Mem0 Self-Hosted Setup

### Prerequisites
- Docker + Docker Compose installed
- Python 3.9+ (if using pip SDK)
- Node.js 18+ (if using CLI)

### Quick Install (CLI)
```bash
npm install -g @mem0/cli        # OR: pip install mem0-cli
mem0 init --agent --agent-caller hermes-agent
```

### Self-Hosted Server (Docker)

1. Clone the repo:
```bash
git clone --depth=1 https://github.com/mem0ai/mem0.git
cd mem0/server
```

2. Create `.env`:
```bash
printf 'JWT_SECRET=<random-secret>\nAUTH_DISABLED=true\n' > .env
```

3. Start core services (skip dashboard if Node pnpm build fails):
```bash
docker compose up -d mem0 postgres
```

4. Verify:
```bash
docker compose ps                         # Both services healthy
curl http://localhost:8888/health         # API health
mem0 add "test memory" && mem0 search "test"  # CLI works
```

5. Claim account (tell user):
```bash
mem0 init --email <user-email>
```

### Pitfalls

- **Dashboard build fails** on older Node.js (v20.20.2 breaks pnpm). Fix: skip dashboard service, run only `mem0` + `postgres`.
- **`.env` file required** — Docker Compose errors with "variable not set" warnings if missing. Use `write_file` or `printf`, not heredocs via SSH (heredocs can silently fail to write .env on remote hosts).
- **Agent Mode** — `mem0 init --agent` creates an unclaimed account. The user must run `mem0 init --email` to claim it. Always tell the user at the next user-facing turn.
- **Memory search results** improve over time as more data is added. Initial searches on 1-2 entries may return low scores (0.2-0.3).
- **Agent mode claiming reminder** — After `mem0 init --agent`, every CLI command prints a claim reminder. This is normal. Always surface it to the user: "I set up a Mem0 memory account for you. Please claim it by running `mem0 init --email <your-email>` in your terminal." The user can also run `mem0 identify <agent-name>` to name the agent.

## Alternative: claude-mem (Lightweight Worker-Based Memory)

claude-mem (github.com/thedotmack/claude-mem) is a **session-observation memory system** — captures every agent tool call, generates semantic summaries, and injects relevant context into future sessions. Unlike Mem0/Qdrant (vector DBs), claude-mem is agent-embedded: lifecycle hooks + Bun worker + SQLite FTS5 + Chroma vector search.

### When to Use

- Automatic cross-session memory (no manual `mem0 add` calls)
- Agent needs to remember past sessions automatically
- Setting up memory for Claude Code / Hermes / Gemini CLI / any Agent SDK harness

### Quick Install

```bash
npx --yes claude-mem install
```

For non-interactive install (e.g. OpenCode): `npx claude-mem install --ide opencode`

### Post-Install (Hermes)

```bash
# 1. Install Bun
curl -fsSL https://bun.sh/install | bash

# 2. Install plugin deps
_P=$(ls -dt ~/.claude/plugins/cache/thedotmack/claude-mem/*/ 2>/dev/null | head -1)
cd "$_P" && bun install

# 3. Create systemd service
# See references/claude-mem-setup.md for full systemd unit
systemctl daemon-reload && systemctl enable --now claude-mem.service
```

### Verify

```bash
curl -s http://localhost:37700/api/health
# {"status":"ok","version":"13.4.0","mcpReady":true,...}
```

Web UI: http://localhost:37700 | MCP: 4 tools (search, timeline, get_observations, add_observation)

### Pitfalls

- **Bun must be installed manually** after plugin install (installer stalls on Bun in non-interactive mode)
- **Worker listens on port 37700** by default (not 37777 as in older docs)
- **Data directory** at `~/.claude/memory/` (SQLite DB with FTS5)
- **Claude Code not required** — the worker + MCP server work standalone with Hermes

## Alternative: agentic-stack (Portable .agent/ Brain)

agentic-stack (github.com/codejunkie99/agentic-stack) is a **portable agent brain** — `.agent/` folder with 4-layer memory (episodic/semantic/working/personal), seed skills, and protocols shared across 11+ harnesses (Claude Code, Hermes, Cursor, OpenClaw, Codex, etc.).

### When to Use

- Single memory/skills layer shared across multiple coding agents
- User switches between Hermes, Claude Code, Cursor — needs consistent context
- Durable lessons that persist across projects and harnesses

### Install

```bash
git clone https://github.com/codejunkie99/agentic-stack.git /tmp/agentic-stack
cd /tmp/agentic-stack && ./install.sh hermes /path/to/project
```

### Daily Workflow

```bash
# Before deploy/migration/debug — recall relevant lessons
python3 .agent/tools/recall.py "what I'm about to do"

# Teach a new rule in one shot
python3 .agent/tools/learn.py "rule text" --rationale "why"

# Quick status dashboard
python3 .agent/tools/show.py

# Log a significant action
python3 .agent/tools/memory_reflect.py <skill> <action> <outcome>
```

### Structure

```
.agent/
├── AGENTS.md              ← harness-agnostic entry point
├── memory/
│   ├── episodic/          ← raw experience log (AGENT_LEARNINGS.jsonl)
│   ├── semantic/          ← LESSONS.md + DECISIONS.md (distilled knowledge)
│   ├── working/           ← current task state (WORKSPACE.md)
│   └── personal/          ← user conventions (PREFERENCES.md)
├── skills/                ← seed skills (git-proxy, memory-manager, deploy-checklist...)
├── tools/                 ← recall, learn, show, graduate, reject...
└── protocols/             ← permissions, delegation, tool schemas
```

### Pitfalls

- **Requires Python 3.9+** — harness_manager backend is pure Python
- **`AGENTS.md` must be in project root** for Hermes pickup
- **Project-scoped** — install per-project, not globally
- **Review queue** — check `.agent/memory/working/REVIEW_QUEUE.md` at session start
- **Don't hand-edit LESSONS.md** — use `graduate.py` / `reject.py` / `retract_lesson.py`

## Verification

```bash
# Check containers
docker compose ps

# API health
curl -s http://localhost:8888/ | head -5

# CRUD test
mem0 add "User prefers dark mode"
mem0 search "dark mode"
mem0 list

# claude-mem health
curl -s http://localhost:37700/api/health

# agentic-stack status
python3 .agent/tools/show.py
```

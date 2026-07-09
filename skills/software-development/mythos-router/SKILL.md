---
name: mythos-router
description: Integrate and route multi-provider agentic coding CLIs — SWD protocol, Strict Write Discipline, adaptive thinking, and Jagged Frontier task-aware model routing. Support any OpenAI-compatible API (no Anthropic required).
tags: [mythos-router, swd, claude-code, opencode, multi-provider, model-routing, jagged-frontier]
---

# Mythos Router — Multi-Provider Agentic CLI Integration

Class-level skill for integrating, patching, and operating **mythos-router** as a multi-provider agentic coding CLI with **Strict Write Discipline (SWD)** verification. Supports task-aware model routing based on the "Jagged Frontier" principle: different models excel at different task types.

## Signals to Load This Skill

- User mentions mythos-router, Mythos, SWD, or Strict Write Discipline
- User asks to delegate coding tasks with filesystem verification
- User references the "Jagged Frontier" research (small models matching large ones on specific tasks)
- User wants to configure multiple LLM providers for a CLI tool
- User wants to run Claude Code / OpenCode / mythos-router with a non-default API endpoint
- User asks about patching a TypeScript CLI tool to support custom providers

## Current Setup

- **Location:** `/usr/bin/mythos` (global npm install via `npm install -g mythos-router`)
- **Version:** 1.18.0 (no patch needed — native OpenAI support since v1.18+)
- **Current API:** OpenCode API (`https://opencode.ai/zen/go/v1`)
- **Current Model:** `deepseek-v4-flash`

### Environment Variables (in `~/.bashrc`) — v1.18.0+

| Var | Value | Purpose |
|-----|-------|---------|
| `OPENAI_API_KEY` | `sk-LYWTRexX6XOAXa8GZTdiXWgYfzcVO2GpguDl7WXUhgy4c6p4zcqs6YcPxiVTOXaV` | API key for OpenCode (OpenAI-compatible) |
| `MYTHOS_OPENAI_BASE_URL` | `https://opencode.ai/zen/go/v1` | OpenAI-compatible endpoint URL |
| `MYTHOS_OPENAI_MODEL` | `deepseek-v4-flash` | Primary model (fast/cheap) |
| `MYTHOS_DEEPSEEK_BASE_URL` | (optional) | DeepSeek API endpoint |
| `MYTHOS_SURPLUS_BASE_URL` | (optional) | Surplus marketplace endpoint |

**v1.18.0 env var rename:** `OPENAI_BASE_URL` → `MYTHOS_OPENAI_BASE_URL`, `MYTHOS_MODEL` → `MYTHOS_OPENAI_MODEL`. Old names silently ignored.

**v1.18.0 provider detection:** `mythos init --check` needs the env var explicitly set in the same shell — `.bashrc` vars are NOT picked up in non-interactive shells. Always pass inline when testing:
```bash
OPENAI_API_KEY="..." MYTHOS_OPENAI_BASE_URL="..." mythos init --check
```

### Second API Key (fallback)

A second OpenCode API key exists in `~/.bashrc` as `OPENCODE_API_KEY_2` — it likely shares the same workspace/plan limits as the primary key.

## Multi-Provider Architecture

Mythos-router's `ProviderOrchestrator` supports registering multiple providers with priority, EMA-based scoring, and circuit-breaker fallback. Each provider is a separate instance with its own model, base URL, and API key.

### Single-API Multi-Model Pattern (Jagged Frontier)

Since the OpenCode API exposes 15 models through the same endpoint, register multiple `OpenAIProvider` instances — one per model — with different priorities and let the orchestrator score + fallback between them:

```typescript
// Register multiple models from the same API
orchestrator.registerProvider(
  new OpenAIProvider({ id: 'heavy-reasoning', apiKey, baseUrl, defaultModel: 'deepseek-v4-pro', supportsThinking: true }),
  { priority: 0 }  // Primary: deep reasoning
);
orchestrator.registerProvider(
  new OpenAIProvider({ id: 'fast-code', apiKey, baseUrl, defaultModel: 'deepseek-v4-flash', supportsThinking: true }),
  { priority: 1 }  // Fallback 1: fast coding
);
orchestrator.registerProvider(
  new OpenAIProvider({ id: 'analysis', apiKey, baseUrl, defaultModel: 'kimi-k2.6' }),
  { priority: 2 }  // Fallback 2: analysis
);
```

### Cross-API Fallback

For high-availability across APIs:

```typescript
// Primary: OpenCode
orchestrator.registerProvider(openCodeProvider, { priority: 0 });
// Fallback: Direct OpenAI
orchestrator.registerProvider(openAIProvider, { priority: 1 });
// Fallback: LocalAI (if running)
orchestrator.registerProvider(localAIProvider, { priority: 2 });
```

## Task-Aware Routing (Jagged Frontier)

Based on research findings from [mythos-jagged-frontier](https://github.com/stanislavfort/mythos-jagged-frontier):

| Task Type | Best Model | Why |
|-----------|-----------|-----|
| Vulnerability detection | `deepseek-v4-flash` (cheap) | Small models match Opus on CVE detection |
| Code generation | `deepseek-v4-flash` | Fast, good at structured output |
| Deep reasoning / architecture | `deepseek-v4-pro` | More thinking tokens, deeper CoT |
| Code review / analysis | `kimi-k2.6` | Strong long-context analysis |
| Creative / UI copy | `minimax-m2.7` | Creative generation strength |
| OWASP false-positive filtering | `qwen3.6-plus` | Research shows better discrimination |
| Multilingual | `glm-5.1` | Balanced bilingual capability |

The orchestrator has `taskType` support (`chat`, `code`, `analysis`, `unknown`) in its scoring algorithm — it weights latency vs. success differently per task type. A future enhancement could set `forceProvider` based on task classification.

## SWD (Strict Write Discipline)

The core differentiator of mythos-router vs other CLI coding tools:

1. AI wraps file operations in `[FILE_ACTION: path]...[/FILE_ACTION]` blocks
2. Router takes **filesystem snapshots** (SHA-256) before and after each claimed operation
3. If hash doesn't match the claim → **Correction Turn** (max 2 retries)
4. If all retries fail → **yields to human**

This is the key advantage over raw Claude Code / OpenCode — no hallucinated file states.

## Usage

### Interactive Chat (via terminal PTY)

```bash
cd <project-dir>
mythos chat --no-budget
# or with options:
mythos chat --effort high --max-turns 10
```

**Important:** PTY mode required for interactive. Use `terminal(pty=true)`.

### One-Off Message (via SDK)

```bash
cd /tmp/mythos-router
npx tsx -e '
import { sendMessage } from "./src/client.ts";
const res = await sendMessage([{role:"user",content:"..."}], "low");
console.log(res.text);
'
```

### Provider Health Check

```bash
mythos providers
```

Shows EMA scoring, circuit breaker status, and latency for all registered providers.

### Init Project

```bash
cd <project>
mythos init --force
```

Creates `.mythosignore`, `MEMORY.md`, skills directory.

### Key Flags

| Flag | Description |
|------|-------------|
| `--no-budget` | Disable token/turn limits |
| `--max-turns N` | Max conversation turns |
| `--dry-run` | Preview file changes without applying |
| `--verbose` | Detailed tracing (thinking, SSE, SWD) |
| `--effort high/medium/low` | Adaptive thinking level |
| `--branch` | Git sandbox branch isolation |
| `MYTHOS_ASK_FALLBACK=true` | Prompt user before using expensive fallback model |

## Memory Amplification via Mythos Router

Use `mythos run` (one-shot prompt mode) to amplify Hermes Agent's persistent memory — compress, deduplicate, and cross-link facts.

### Pattern: Memory Dream (Compression)

When memory is nearing capacity or getting messy, pipe content through mythos-router's one-shot prompt mode:

```bash
# Pipe memory content for analysis
cat ~/.hermes/memories/MEMORY.md | mythos run --stdin \
  "Analyze these memory entries and:
  1. Remove duplicates (keep the most specific version)
  2. Group related facts under category headers
  3. Sort by importance (user preferences first)
  4. Compress to 3-4 lines max
  5. Flag anything outdated or contradictory"
```

### Pattern: Structured Memory Review

Periodic (via cronjob) review of Hermes memory + session_search results:

```bash
cat << 'PROMPT' | mythos run --stdin
Read the current MEMORY.md and recent session search results.
Identify: stale facts, contradictions, new patterns.
Return prioritised update suggestions.
PROMPT
```

### Pattern: Cross-Session Concept Linking

`mythos verify` rebuilds the SQLite FTS5 index from `MEMORY.md`. Point mythos at Hermes's memory directory for integrated search:

```bash
ln -s ~/.hermes/memories/MEMORY.md <project>/MEMORY.md
cd <project> && mythos verify
# Now mythos FTS5 index includes both project and Hermes memory
```

### Pattern: Memory SWD Verification

Before saving a fact to memory, verify it through mythos-router:

```bash
echo "Fact-check this against known evidence: '${proposedFact}'
Is this: (a) well-supported  (b) plausible  (c) unsubstantiated  (d) false?
Explain your reasoning in 1-2 sentences." | mythos run --stdin --effort low
```

> **Note:** The SDK (`client.ts`) patterns from v1.8.x are **not available in the global npm install** (only compiled dist/ is distributed). Use `mythos run --stdin` for one-shot prompting instead. For programmatic usage, either source-checkout the repo (`npm install mythos-router` in a project dir) or shell out to `mythos run` with piped stdin.

## Behavior: flash → pro fallback
- **Normal**: flash (fast/cheap) handles all requests
- **Failure**: flash fails → if `MYTHOS_ASK_FALLBACK=true`, prompts `[y/N]` before using pro
- **No env**: auto-fallback without prompt (legacy behavior)
- `onFallback` callback can be passed programmatically for custom approval logic

## Pitfalls

- **PTY required** for interactive `mythos chat` — the readline interface doesn't work with piped stdin
- **Piped stdin workaround:** `script -q -c "echo 'task' | timeout 30 mythos chat --no-budget --max-turns 1" /dev/null`
- **SDK scripts must use temp files**, not `npx tsx -e` with top-level await — `-e` uses CJS output which doesn't support `await` at the top level. Write to a `.ts` file and run with `npx tsx file.ts` instead.
- **Model is set via `MYTHOS_OPENAI_MODEL` env var** (not `MYTHOS_MODEL` which is v1.8.x legacy)
- **The display always shows "Model: claude-opus-4-8"** even when using a different model — this is cosmetic, from the MODELS mapping. The actual model used is the one from `MYTHOS_OPENAI_MODEL` env var.
- **Memory/MEMORY.md** features still work (SQLite FTS5 index, self-healing)
- The `MODELS` constant maps `high/medium/low` to Claude model names — this is only used for Anthropic provider and display. Does not affect OpenAI provider model selection.
- Token cost estimates are Anthropic pricing. When using other providers, costs displayed will be wrong — but the budget limiter still works on raw token counts.
- **Env vars changed in v1.18.0:** `OPENAI_BASE_URL` → `MYTHOS_OPENAI_BASE_URL`, `MYTHOS_MODEL` → `MYTHOS_OPENAI_MODEL`. Old names silently ignored.
- **`mythos providers` shows `openai`, `flash`, `pro` providers** — the `openai` provider is the one using `OPENAI_API_KEY` + `MYTHOS_OPENAI_BASE_URL`. The `flash`/`pro` entries are auto-created with hardcoded "this-model-does-not-exist" model names and will always show errors unless `MYTHOS_FLASH_BASE_URL` / `MYTHOS_PRO_BASE_URL` are explicitly set. Ignore them — they don't affect routing when only OpenAI is configured.
- **`mythos init --check` does NOT pick up `.bashrc` env vars** in non-interactive shells. Always pass inline when testing: `OPENAI_API_KEY="..." MYTHOS_OPENAI_BASE_URL="..." mythos init --check`
- **OpenCode API weekly limits:** The primary API key (`sk-LYWTR...`) has a **Google Go Usage Limit** (weekly). When hit, mythos returns `[orchestrator] All providers exhausted` with 429 "GoUsageLimitError". Check with curl before debugging mythos config:
  ```bash
  curl -s https://opencode.ai/zen/go/v1/chat/completions \
    -H "Authorization: Bearer $OPENAI_API_KEY" \
    -H "Content-Type: application/json" \
    -d '{"model":"deepseek-v4-flash","messages":[{"role":"user","content":"hi"}],"max_tokens":10}'
  ```
  On rate-limit, responds with `GoUsageLimitError: Weekly usage limit reached. Resets in 1 day.` — wait for reset or check https://opencode.ai/workspace to enable paid balance.

## Reference Files

- `references/opencode-api-models.md` — Full model catalog for OpenCode API (15 models)
- `references/opencode-usage-limits.md` — OpenCode API key usage limits, rate-limit handling, and workspace management
- ~~`references/patcher-strategy.md`~~ — **OBSOLETE** (v1.18.0+ natively supports OpenAI; no patch needed)

## Related Skills

- `claude-code` — Alternative agentic CLI for Claude Code (requires Anthropic API key)
- `opencode` — Alternative agentic CLI for OpenCode (uses OpenAI API)
- `subagent-driven-development` — Subagent delegation pattern (works with any CLI via ACP)

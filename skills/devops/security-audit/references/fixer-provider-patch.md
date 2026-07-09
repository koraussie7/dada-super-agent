# mythos-agent AIFixer Provider Patch

**Problem:** `mythos-agent fix` silently fails with "No patches could be generated" when using any non-Anthropic API (Cerebras, OpenRouter, vLLM, Ollama, etc.).

**Root Cause:** The `AIFixer` class in `dist/agent/fixer.js`:
1. Uses only the Anthropic SDK (`@anthropic-ai/sdk`) which sends Anthropic-format Messages API requests
2. Does **not** pass `config.baseURL` to the client constructor — hardcoded to `api.anthropic.com`
3. The `catch` block silently discards errors (no `e` parameter, no logging)

## Fix Steps

### 1. Install OpenAI SDK

```bash
cd /usr/lib/node_modules/mythos-agent
npm install openai
```

### 2. Rewrite `dist/agent/fixer.js`

Replace the file with the dual-provider version below. Key changes:
- Import both `OpenAI` and `Anthropic` SDKs
- Pass `config.baseURL` to client if present
- Dispatch by provider: Anthropic SDK for `provider: anthropic`, OpenAI SDK for everything else
- Expose actual error messages instead of silent catch

### 3. Required Config

Place `.mythos.yml` in the project directory (not `~/.mythos.yml` — the config walker searches upward from project path):

```yaml
provider: openai
baseURL: https://api.cerebras.ai/v1
model: llama3.1-8b
apiKey: csk-...
```

Env vars also work: `MYTHOS_API_KEY`, `MYTHOS_BASE_URL`.

## Cerebras API Details

| Detail | Value |
|--------|-------|
| Base URL | `https://api.cerebras.ai/v1` |
| API Format | OpenAI-compatible (`/v1/chat/completions`) |
| Models | `llama3.1-8b`, `gpt-oss-120b` (reasoning model — returns `reasoning` field instead of `content`), `zai-glm-4.7`, `qwen-3-235b-a22b-instruct-2507` |

The fixed fixer handles reasoning models by falling back to `reasoning` field if `content` is null.

## Testing

```bash
# 1. Scan first
mythos-agent scan /project --severity critical --no-cloud

# 2. Dry-run fix on a specific ID
mythos-agent fix --dry-run --severity critical -i LLM-0001 /project

# 3. Expected success output:
# 🔧 mythos-agent fix — AI-Powered Patch Generation
# ✔ Generated 1 patch
#   LLM-0001 — file.py
#   Description...
```

## Verification That Patch Is Applied

```bash
head -5 /usr/lib/node_modules/mythos-agent/dist/agent/fixer.js
# Should show `import OpenAI from "openai"` and `import Anthropic from "@anthropic-ai/sdk"`
```

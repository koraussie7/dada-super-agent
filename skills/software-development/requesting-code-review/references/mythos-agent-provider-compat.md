# mythos-agent AIFixer Provider Compatibility

## Problem

`mythos-agent fix` (v4.2.0) hardcodes the Anthropic SDK in `AIFixer`. Two issues:

1. `config.baseURL` is NOT passed to the Anthropic client constructor — requests always go to `https://api.anthropic.com`
2. The Anthropic SDK uses `/v1/messages` format, which OpenAI-compatible providers (Cerebras, vLLM, Ollama, OpenRouter, OpenCode) do NOT support

**Error signature:** "No patches could be generated" with catch-block swallowing the actual error. To see the error, patch the `catch {}` in `fixer.js` to `catch (e) { console.error(e.message) }`.

## Fix (distributed npm package)

Patch `/usr/lib/node_modules/mythos-agent/dist/agent/fixer.js`:

### 1. Import both SDKs

```js
import OpenAI from "openai";
import Anthropic from "@anthropic-ai/sdk";
```

### 2. Conditional client creation (constructor)

```js
constructor(config) {
    this.config = config;
    this.model = config.model;
    this.provider = config.provider || "openai";
    const clientOpts = { apiKey: config.apiKey };
    if (config.baseURL) clientOpts.baseURL = config.baseURL;
    if (config.provider === "anthropic") {
        this.client = new Anthropic(clientOpts);
    } else {
        this.client = new OpenAI(clientOpts);
    }
}
```

### 3. Abstract the LLM call method

```js
async callLLM(prompt) {
    if (this.provider === "anthropic") {
        const response = await this.client.messages.create({
            model: this.model, max_tokens: 4096, temperature: 0,
            system: FIX_SYSTEM_PROMPT,
            messages: [{ role: "user", content: prompt }],
        });
        const textBlock = response.content.find((b) => b.type === "text");
        return textBlock?.type === "text" ? textBlock.text : null;
    } else {
        const response = await this.client.chat.completions.create({
            model: this.model, max_tokens: 4096, temperature: 0,
            messages: [
                { role: "system", content: FIX_SYSTEM_PROMPT },
                { role: "user", content: prompt },
            ],
        });
        // Some reasoning models (e.g. Cerebras gpt-oss-120b) return
        // `reasoning` field instead of `content`
        return response.choices?.[0]?.message?.content
            || response.choices?.[0]?.message?.reasoning
            || null;
    }
}
```

Then in `generatePatches`, replace the Anthropic SDK call with `const text = await this.callLLM(prompt)`.

## Cerebras API Specifics

| Property | Value |
|----------|-------|
| Endpoint | `https://api.cerebras.ai/v1` |
| Format | OpenAI-compatible |
| Auth header | `Authorization: Bearer <csk-...>` |

### Available Models

| Model ID | Type | Notes |
|----------|------|-------|
| `llama3.1-8b` | Instruction | Fast, works well for fix generation |
| `gpt-oss-120b` | Reasoning | Returns `reasoning` field, not `content` |
| `zai-glm-4.7` | Instruction | Also available |
| `qwen-3-235b-a22b-instruct-2507` | Instruction | Large instruct model |

**Reasoning model quirk:** When using `gpt-oss-120b`, the OpenAI response has `message.reasoning` populated but `message.content` is null/absent. Always check both fields when parsing responses.

### Config File (.mythos.yml)

```yaml
provider: openai
baseURL: https://api.cerebras.ai/v1
model: llama3.1-8b
apiKey: csk-xxxxxxxxxxxx
```

Or with env vars:
```bash
MYTHOS_API_KEY="csk-..." MYTHOS_BASE_URL="https://api.cerebras.ai/v1" mythos-agent fix --dry-run .
```

## Config Loading Details (v4.2.0)

From `/usr/lib/node_modules/mythos-agent/dist/config/config.js`:

- Config file must be named `.mythos.yml` (`.sphinx.yml` legacy fallback)
- `findConfigFile(startDir)` walks UP from project directory
- Env vars: `MYTHOS_API_KEY` > `SPHINX_API_KEY` > `ANTHROPIC_API_KEY`
- Env vars: `MYTHOS_BASE_URL` > `ANTHROPIC_BASE_URL`
- Env vars: `MYTHOS_MODEL` > `SPHINX_MODEL`
- Env vars override file config for apiKey; file wins for baseURL

## Provider Routing (scan AI analysis vs fix)

mythos-agent uses TWO different AI client paths:

1. **Scan AI analysis** (`analyzer.js`): Uses `AIAnalyzer` which creates `new Anthropic({ apiKey, baseURL })` — DOES pass `config.baseURL`. Still uses Anthropic format, so won't work with OpenAI-compatible providers.

2. **Fix generation** (`fixer.js`): Uses `AIFixer` which originally created `new Anthropic({ apiKey })` — DID NOT pass `config.baseURL`. Needs the patch above.

3. **Pattern scanning** (Phase 1): No AI needed, works with no API key.

## Install OpenAI SDK

```bash
cd /usr/lib/node_modules/mythos-agent && npm install openai
```

**Warning:** These patches are to the distributed JS files in `dist/` — they survive `npm update mythos-agent` IF the same patch applies cleanly. After `npm install -g mythos-agent` (fresh install), re-patch.

---
name: ai-provider-redirect
description: >-
  Make AI CLI tools (security scanners, code reviewers, chat interfaces) work
  with non-default API providers by patching SDK hardcodes. Covers dist-file
  surgery, provider detection, error-handling restoration, and OpenAI-compatible
  provider configs.
---

# AI Provider Redirect

When a CLI tool hardcodes a specific SDK (`@anthropic-ai/sdk`, `openai`, etc.)
and ignores `baseURL` or `provider` from config, you can redirect it to any
other provider by patching its dist files.

## When to Use

- Tool works with Provider A but you have an API key for Provider B
- Tool doesn't pass `baseURL` from config to the SDK client
- Tool silently swallows API errors (empty `catch {}` blocks)
- You need to route through a proxy (LiteLLM, OpenRouter)

## General Technique

### Step 1: Locate SDK instantiation

```bash
grep -rn "new Anthropic\|new OpenAI" /usr/lib/node_modules/*/dist/
```

Check if `baseURL` / `apiKey` / `provider` are read from config and passed.

### Step 2: Install alternative SDK if needed

```bash
cd /usr/lib/node_modules/<tool>/
npm install openai   # for OpenAI-compatible providers
```

### Step 3: Patch the constructor

The patched constructor should:
1. Accept `baseURL` from config
2. Choose the right SDK based on `config.provider`
3. Handle reasoning-model responses (content vs. reasoning field)

```js
constructor(config) {
  this.config = config;
  this.model = config.model;
  this.provider = config.provider || "openai";
  const opts = { apiKey: config.apiKey };
  if (config.baseURL) opts.baseURL = config.baseURL;
  if (config.provider === "anthropic") {
    this.client = new Anthropic(opts);
  } else {
    this.client = new OpenAI(opts);
  }
}
```

### Step 4: Fix silent error handling

Replace bare `catch {}` with:

```js
catch (e) {
  console.error("Error:", e.message);
}
```

### Step 5: Handle AI response format differences

| SDK | Response access |
|-----|----------------|
| Anthropic | `response.content.find(b => b.type === "text").text` |
| OpenAI | `response.choices[0].message.content` |
| Reasoning models | `response.choices[0].message.reasoning` (fallback) |

## Verifying the Patch

```bash
# Test with verbose error logging
MYTHOS_API_KEY=sk-... tool-name fix --dry-run --severity critical

# Check it reaches your provider
curl -s $BASE_URL/v1/models -H "Authorization: Bearer $API_KEY"
```

## Pitfalls

- **Unused SDK deps are common**: Many projects list `@anthropic-ai/sdk`, `@google/generative-ai`, or `groq-sdk` in `package.json` but never import them — the actual AI call may use raw `https.request` to an OpenAI-compatible endpoint. Before patching any SDK, scan for `require()` / `import` statements to confirm the SDK is actually in use. `grep -rn "require('anthropic')\|require('openai')\|require('groq')\|require('@google/generative" src/` — if nothing matches, the real integration is likely raw `https` or a different SDK. In that case, install `openai` and rewrite the raw call instead of patching an unused SDK.
- **Protocol mismatch**: Anthropic SDK sends `/v1/messages` (Messages API). OpenAI SDK sends `/v1/chat/completions`. Match the SDK to what the provider supports.
- **Reasoning models**: `gpt-oss-120b` and similar return `reasoning` field instead of `content`. Always check both.
- **Config walk-up**: Tools search for config starting from the project directory walking up. Place config files in the project root, not `/root/`.
- **Env var priority**: Check which env vars the loader checks (`MYTHOS_API_KEY` vs `ANTHROPIC_API_KEY` vs bare `ANTHROPIC_API_KEY`).
- **npm update risk**: Dist patches get overwritten on `npm update`. Fork the tool or add a postinstall script for production use.
- **Silent catch blocks**: Many tools have `catch {}` with no logging. Always restore error visibility during debugging.

## References

- `references/openai-compatible-providers.md` — endpoint URLs, model names, config formats for specific providers.

# OpenCode Go Model Ecosystem

OpenCode Go is a $10/mo subscription providing open-source coding models. This reference explains the model IDs and their capability levels.

## Model ID Format

```
opencode-go/<model-id>
```

Example: `opencode-go/deepseek-v4-flash`, `opencode-go/qwen3.6-plus`

## Available Models (as of May 2026)

| Model ID | Provider/Origin | Relative Coding Ability |
|----------|----------------|------------------------|
| `deepseek-v4-flash` | DeepSeek V4 Flash | 🟡 Fast/cheap, decent for simple tasks |
| `deepseek-v4-pro` | DeepSeek V4 Pro | 🟢 Better reasoning, slower |
| `qwen3.5-plus` | Qwen 3.5 Plus | 🟡 Good all-rounder |
| `qwen3.6-plus` | Qwen 3.6 Plus | 🟢 Improved over 3.5 |
| `kimi-k2.5` | Kimi K2.5 | 🟡 Moonshot AI |
| `kimi-k2.6` | Kimi K2.6 | 🟢 Updated version |
| `minimax-m2.5` | MiniMax M2.5 | 🟡 Fast/cheap |
| `minimax-m2.7` | MiniMax M2.7 | 🟢 Better quality |
| `glm-5` | GLM-5 | 🟢 Zhipu AI flagship |
| `glm-5.1` | GLM-5.1 | 🟢 Best in GLM line |
| `mimo-v2.5` | MiMo V2.5 | 🟡 Good for code |
| `mimo-v2.5-pro` | MiMo V2.5 Pro | 🟢 Better reasoning |

## Capability Comparison vs Proprietary Models

| Level | OpenCode Go Models | Claude/GPT Equiv |
|-------|-------------------|------------------|
| 🟢 Top | GLM-5.1, Kimi K2.6, DeepSeek V4 Pro | ~ Claude Sonnet 4, GPT-5 |
| 🟡 Mid | Qwen3.6 Plus, MiMo-V2.5-Pro | ~ Claude Haiku, GPT-4o mini |
| 🔴 Entry | DeepSeek V4 Flash, MiniMax M2.5 | ~ GPT-4o mini, fast but basic |

## "Big-Pickle" Model ID

The OpenCode Telegram bot on this server uses:
```
OPENCODE_MODEL_PROVIDER=opencode
OPENCODE_MODEL_ID=big-pickle
```

This is likely one of:
- `deepseek-v4-flash` (most probable — default OpenCode Go model)
- A legacy/internal alias for an OpenCode Go model

**Capability:** Big-pickle is an open-source model, NOT a proprietary flagship. It's good for common coding tasks but does NOT rival Claude Opus 4.5 for:
- Complex architecture decisions
- Large-scale refactoring
- Multi-file reasoning
- Novel algorithm design

## Usage Limits (Go Subscription)

| Model | Requests/5h | Requests/Month |
|-------|-------------|----------------|
| DeepSeek V4 Flash | 31,650 | 158,150 |
| DeepSeek V4 Pro | 3,450 | 17,150 |
| Qwen3.5 Plus | 10,200 | 50,500 |

## API Endpoint

```
Base URL: https://opencode.ai/zen/go/v1
Endpoint: /chat/completions
Auth: Bearer <csk-... API key>
```

## When to Suggest a Model Upgrade

- User complains about quality: use `--model opencode-go/deepseek-v4-pro` or `opencode-go/glm-5.1`
- Complex task: use `deepseek-v4-pro` for better reasoning
- User needs Claude Opus level: requires a paid provider (OpenRouter/Anthropic), Go models won't cut it

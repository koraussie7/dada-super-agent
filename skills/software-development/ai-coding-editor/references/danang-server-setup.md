# Hermes Setup — DADA-AI / Danang's Server

> Captured from session 2026-05-14. Server IP: 185.55.243.225 (225/privseai)

## Hermes Gateway
- **Port**: 8643 (localhost only)
- **API Key**: `hermes-desktop-key`
- **Model ID**: `hermes-agent`
- **Purpose**: Local proxy for OpenCode LLM access. Used by JellyFish as text provider.
- **Provider chain**: opencode-go (primary) → opencode-zen-2 (fallback) → cerebras

## OpenRouter
- **API Key**: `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`
- **Endpoint**: `https://openrouter.ai/api/v1`
- **Models**: `anthropic/claude-sonnet-4-20250514` (primary), plus OpenCode Zen models

## Provider Config
### opencode-go (Primary)
- Endpoint: `https://opencode.ai/zen/go/v1`
- Default model: `deepseek-v4-flash` (free)
- API key env: `OPENCODE_API_KEY`

### opencode-zen-2 (Fallback)
- Endpoint: `https://opencode.ai/zen/go/v1`
- env: `OPENCODE_API_KEY_2`
- Models: deepseek-v4-flash, deepseek-v4-pro, kimi-k2.6, minimax-m2.7

### xAI
- Endpoint: `https://api.x.ai/v1`
- Model: `grok-4.20-reasoning`
- env: `XAI_API_KEY`

## Server Access
- **Main (225)**: 185.55.243.225, SSH port 2222, root
- **P2P (110)**: 185.55.240.110, root, password `Zu4rtnfsv`
- **VPS3 (15)**: 15.204.211.233, user ubuntu, password `YlTywz70QfB88CS`

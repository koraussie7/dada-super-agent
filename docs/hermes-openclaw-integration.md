# Hermes - OpenClaw Integration

## Overview (2026-08-06)

110 server(p2p): Hermes Telegram bot (@superdadaya_bot) now routes
through OpenClaw Gateway (:18790) for unified agent operation.

## Architecture

Telegram @superdadaya_bot -> telegram_bot.py -> OpenClaw Gateway 18790
-> openclaw/hermes agent (opencode-go/deepseek-v4-pro)
-> OpenCode Zen / Cerebras backends

## Key Config

1. Bot .env: OPENCODE_API_URL=http://127.0.0.1:18790/v1/chat/completions
   OPENCODE_MODEL=openclaw/hermes, key = gateway token
2. openclaw.json: hermes agent registered, gateway token auth

## Verify
curl -s http://127.0.0.1:18790/v1/models -H Authorization:Bearer-TOKEN
curl chat/completions with model openclaw/hermes

## Status
- [x] Gateway OK (openclaw/hermes responds)
- [x] Bot .env -> 18790
- [x] @superdadaya_bot polling OK

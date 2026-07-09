# Workspace Snapshot — 2026-05-16

## File Tree

```
~/shared-projects/
├── OPENCLAW-NOTICE.md          (727 bytes)
├── current-task.md             (857 bytes)
├── project-registry.md         (960 bytes)
├── session-2026-05-16.md       (1,554 bytes)
└── projects/
    ├── dada-ai.md              (488 bytes)
    ├── liberty-reach.md        (410 bytes)
    ├── liberty-web.md          (506 bytes)
    └── openclaw-gateway.md     (1,142 bytes)
```

## Registered Projects

| Project | Status | PM2 ID | Port |
|---------|--------|--------|------|
| openclaw-gateway | ✅ Running | 2 | 18789 |
| opencode-server | ✅ Running | 6 | 4096 |
| opencode-telegram-bot | ✅ Running | 0 | - |
| dada-ai-server | ✅ Running | 4 | 8000 |
| liberty-reach | ⏸️ Pending | - | - |
| liberty-web | ⏸️ Pending | - | - |

## Key Configuration Files

- OpenClaw: `/root/.openclaw/openclaw.json`
- OpenClaw AGENTS.md: `/root/.openclaw/workspace/AGENTS.md`
- OpenCode ecosystem: `/root/opencode-ecosystem.config.cjs`
- OpenCode server: port 4096 (PM2 id:6)
- OpenClaw gateway: port 18789 (PM2 id:2)

## Variables Set

- `OPENCODE_API_KEY` in PM2 ecosystem and `/root/.opencode.env`
- `OPENCODE_MODEL_PROVIDER=opencode` in Telegram bot `.env`
- `OPENCODE_MODEL_ID=big-pickle` in Telegram bot `.env`

## Notes

- All agents share same filesystem → no API needed for context sharing
- OpenClaw reads `AGENTS.md` at session start → already has shared workspace instructions

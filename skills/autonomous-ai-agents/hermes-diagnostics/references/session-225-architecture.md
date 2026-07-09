# 225 Server Architecture (Session Reference)

## Topology

macOS (brianyeon)
  │  ssh privseai@185.55.243.225:2222
  ▼
Ubuntu 24.04 Host (privseai · 185.55.243.225)  ← terminal() runs here via SSH backend
  │
  └─ KVM ──→ Kali VM (192.168.122.x)  ← Hermes Agent process runs here
                 ├─ Hermes Agent v0.16.0 (provider: opencode-go → big-pickle)
                 ├─ File tools, execute_code, memory, skills
                 └─ Telegram gateway connected

## Terminal Backend

Config: `terminal.backend: local` (but Hermes launched such that terminal commands
execute on the host via the SSH backend, while the agent process runs in the Kali VM).

## Model Configuration (as of June 13, 2026)

Main model:
  provider: opencode-go
  default: big-pickle  (was deepseek-v4-flash)
  base_url: https://opencode.ai/zen/go/v1

Fallback chain (in order):
  1. opencode-zen-2  (OPENCODE_API_KEY_2)
  2. opencode-zen-3  (OPENCODE_API_KEY_3)
  3. cerebras         (CEREBRAS_API_KEY → llama3.1-8b)
  4. google           (GOOGLE_API_KEY → gemini-2.0-flash)

## Key Fixes Applied

- Default model changed deepseek-v4-flash → big-pickle to stop Broken pipe crashes
- Added opencode-zen-3 provider with OPENCODE_API_KEY_3
- Updated fallback_providers to include opencode-zen-3
- Restored original OPENROUTER_API_KEY from .env.bak after accidental overwrite

## Notes

- Kali VM uses DHCP on libvirt network; IP changed from .22 → .109 during session
- Port 2223 on host DNATs → port 22 on Kali VM (old IP .22 needs update)
- Port 2223 on host DNATs → port 22 on Kali VM (old IP .22 needs update)
- qemu-guest-agent IS available (June 14 session verified: `virsh qemu-agent-command kali '{"execute":"guest-ping"}'` returns `{"return":{}}`)
- SSH key auth works from host (`ssh kali`) without password
- Tailscale installed on Kali VM June 14 (awaiting auth login)
- `.env` has `export OBSIDIAN_VAULT_PATH=/root/obsidian-vault` (on the HOST)
- Background processes: `sec_worker`, `omni_worker`, `ui_worker` run on the HOST (not in Kali)

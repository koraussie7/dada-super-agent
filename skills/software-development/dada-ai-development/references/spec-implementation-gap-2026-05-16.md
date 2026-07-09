# Spec vs Implementation Gap — 2026-05-16 Audit

> Result of cross-referencing project docs (README, PLAN, DESIGN_SYSTEM) against deployed privseai.com app.

## App State (Privseai.com)

**Deployed Flutter Web (WASM + CanvasKit) at** `/var/www/privseai/build/web/`
**FastAPI server (port 8000)** via `server/app/main.py` — PM2 `dada-ai-server`

### Bottom Nav (main.dart)

1. **Chat** — `ChatListScreen` (default tab)
2. **Loops** — `LoopsScreen`
3. **Ranking** — `LeaderboardScreen`
4. **Contacts** — `ContactsScreen`
5. **Settings** — `SettingsScreen`

### Server Issues

- ⚠️ PM2 `dada-ai-server`: **1356 restarts in 2h** (crash-looping, ~5s between restarts)
- ⚠️ LocalAI/Ollama models deleted — AI fallback via Gemini/OpenCode only
- ⚠️ Rust Core (`rust_core/`) not compiled

## Gap Table

| # | Feature | Source | Code | Nav | Servers | Priority |
|---|---------|--------|------|-----|---------|----------|
| 1 | **Commerce / Market** | README "Snap & Sell" | `live_commerce_screen.dart`, `market_screen.dart`, `commerce_service.dart` | ❌ Not in nav | ✅ `/commerce/*`, `/ai/preference/*` | 🟡 |
| 2 | **Wallet** | README "DADA Points" | `wallet_screen.dart`, `wallet_service.dart` | ❌ Not in nav | ✅ `/blockchain/*`, `/minima/*` | 🟡 |
| 3 | **Reward Dashboard** | README "DADA Points" | `reward_screen.dart`, `reward_dashboard.dart`, `reward_service.dart` | ❌ Settings submenu? | ✅ `/leaderboard/*` | 🟡 |
| 4 | **Home / Featured Feed** | README "Loops" | `home_screen.dart`, `main_home_screen.dart` | ❌ Not first tab | ✅ `/home/feed`, `/couple` | 🟡 |
| 5 | **Multi-Agent AI UI** | README + DESIGN_SYSTEM | Agent Bubble widgets in `shared/widgets/` | ❌ Not rendered | ✅ `/ai/code-assist` (multi-mode) | 🟠 |
| 6 | **Voice AI / TTS** | README "Voice AI" | `voice_input_button.dart`, `tts_service.dart`, `speech_service.dart` | ❌ Not in chat UI | ✅ TTS endpoints? | 🟠 |
| 7 | **Glass Agent UI** | DESIGN_SYSTEM.md | `glass_effect.dart`, `app_colors.dart` | ⚠️ Partial (dark theme, glass card) | N/A | 🟠 |
| 8 | **P2P Messaging** | README "P2P" | `p2p_service.dart`, `libp2p` via `rust_core/` | ❌ Not integrated | WS relay at `/ws/{id}` | 🔴 |
| 9 | **QR Scan** | code exists | `qr_scan_screen.dart` | ❌ No access path | N/A | 🟡 |
| 10 | Location-based P2P | Roadmap | ❌ | ❌ | ❌ | 🔴 |
| 11 | Puter WebOS | Roadmap | ❌ | ❌ | ❌ | 🔴 |
| 12 | Hyperspace/Golem | Roadmap | ❌ | ❌ | ❌ | 🔴 |
| 13 | DADA Coin economy | Roadmap + docs/tokenomics.md | ❌ | ❌ | ❌ | 🔴 |
| 14 | Voice/video calls | Roadmap | ❌ | ❌ | ❌ | 🔴 |

## Quick-Win Action Plan

### Phase 0 — Stability
1. Fix FastAPI crash-loop (1356 restarts)
2. Check `server/app/main.py` + router imports for errors

### Phase 1 — Nav Liquidity (code exists, not accessible)
1. Add **Home** as first tab (MainHomeScreen or HomeScreen)
2. Add **Commerce** tab or integrate into Loops/Chat
3. Add **Wallet** as Settings submenu
4. Add **QR Scan** to Contacts

### Phase 2 — Feature Completion
1. Agent Bubble UI components in Chat
2. Voice input button in Chat Input Bar
3. Reward points visible on Loops cards

### Phase 3 — Roadmap
1. Rust Core compilation + P2P bridge
2. Snap & Sell camera flow
3. Location-based features

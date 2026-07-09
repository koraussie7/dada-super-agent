# Compressed User Memory (Single-Entry Format)
> Use this density/format as the target when compressing USER.md entries into a single line.
> Target: 350–700 chars (under 1,375 limit). Preserve identity, projects, servers, communication style, workflow preferences.

## Template

```markdown
<Name>: <role> @ <org>. <server-count>-server cluster: <server-1-role>, <server-2-role>, <server-N-role>. Building <project-1> + <project-2>. <project-name> 앱: <key-features>. <comm-style>, <response-signal>=<meaning>, <status-pref>, <visual-pref>. Uses <tools-chain>. Wants <output-pref>, <cost-pref>, <debug-style>. Expects <tool-expectation>.
```

## Proven Example (690 chars)

This example was produced by a real memory maintenance cron job on 2026-05-19 from 3 entries (1,177 chars total):

```
Danang: Korean dev @ DADA-AI/Liberty Reach. 3-server cluster: 225서버 (DADA API/Caddy/Flutter), 110서버 (Loops/Matrix/Whisper.cpp/Flutter SDK), VPS3 (monitoring). Building reverse auction platform (Food/Taxi/Massage/Hotel) + auto dropshipping. DADA 앱: Session UI + Matrix + Whisper STT + Vultisig MPC wallet with AI agent (balance/voice transfer/P2P/cross-chain swap). Prefers concise Korean, 그래=proceed, action-first, ✅❌ status, dark glassmorphism. Uses mythos-router→RealMythos→mythos-agent→Telegram. Wants complete deployable solutions (.bat+.py+systemd), cost-conscious (free-tier), systematic debugging. Expects session_search()/memory() for context before asking.
```

## Infrastructure-Packed Example (580 chars) — IPs, Topology, Signal Mappings

From the 2026-05-20 cron run, compressing 3 overlapping user entries (1,363 chars → 580 chars, 57% reduction). Uses `name(alias)` format, explicit infra topology via `→` chains, and includes response-signal mappings:

```
Danang(Koraussie7) — Korean dev @ DADA-AI. Infra: Cloudflare(telekovi,8zones)→OVH(15.204.211.233)→Layer7(185.55.243.225) Caddy+Docker. Domains:kbizhub/privseai/bestbuy747/muhantube. Payment PortOne+Hyperswitch at privseai.com/payment(Astro/React). Style:action-first(그래=proceed),free-tier/cost-conscious, deep architecture-root-cause (OpenMythos style, 'use grok'), minimal Korean comms with ✅❌status, says 'same'=structural mismatch. Fix-it-now decisive, prefers Caddy over nginx. TikTok/HyperFrames/video dubbing: yt-dlp→Whisper→edge-tts→ffmpeg. Dark#0a0618.
```

Key differences from the other examples:
- **`name(alias)` format** — `Danang(Koraussie7)` instead of `Danang:` colon-separated
- **Infra topology via `→`** — Cloudflare → OVH → Layer7 as a chain, not a cluster list
- **Response-signal mappings** — explicitly documents `'same'=structural mismatch` as a user behavior signal
- **Dubbing pipeline documented** — the full `yt-dlp→Whisper→edge-tts→ffmpeg` chain is preserved
- **Design token included** — `Dark#0a0618` as a compact visual preference signal

## Expanded Example (860 chars) — Includes Personality + Hardware

From the 2026-05-19 cron run, a more comprehensive compression that adds personality traits, hardware specs, and local inference goals:

```
Danang: Korean dev @ DADA-AI/Liberty Reach. 3-server cluster (225:API/Caddy/Flutter, 110:Loops/Matrix/Whisper/Flutter SDK, VPS3:monitoring). DADA-AI: reverse auction (Food/Taxi/Massage/Hotel) + auto dropshipping. DADA 앱: Session UI + Matrix + Whisper STT + Vultisig MPC wallet (AI agent, voice transfer, cross-chain swap). Prefers concise Korean, 그래=proceed, action-first, ✅❌ status, dark glassmorphism. Workflow: mythos-router→RealMythos→mythos-agent→Telegram. Sequential preferred, parallel OK. Expects session_search()/memory() for context. Complete deployable solutions (.bat+.py+systemd), cost-conscious (free-tier), systematic debugging. Mac Mini 128GB RAM — wants local DeepSeek-v4-flash (zero cost, offline, full privacy). Practical/hands-on, action-oriented, decisive, trusts agent with sensitive creds, likes progress emoji reports.
```

## Mixed-Encoding Example (705 chars) — EN/KR Blend with `·` Separators

From the 2026-05-21 cron run, compressing 4 entries (1,254 chars → 705 chars, 43.8% reduction). Preserves Korean preference descriptions inline rather than translating to English, and uses `·` as an inter-language separator within clauses:

```
Danang (Brian/Koraussie7) — Korean dev @ DADA-AI/Liberty Reach. 3-server infra (225 API/Caddy, 110 Loops/Flutter/Whisper, VPS3). Runs privseai.com (Linux/Caddy). OpenCode AI + mythos-router + RealMythos. Building DADA-AI (reverse auction marketplace: Food/Taxi/Massage/Hotel), DOZ ride-hailing (Go+Flutter), dropshipping, Da Nang travel content. PortOne+Hyperswitch payments. Dark glassmorphism fan. Cost-conscious, prefers FOSS. Korean comms (✅❌, 그래=proceed). 구조화된 분석 선호 (표/차트/아이콘, 장단점 비교, 인과관계 연결), 데이터 기반 현실적 액션 플랜. e-commerce·dropshipping (베트남/한국), 프리미엄 브랜드 큐레이션, 한국 사례(이도인, 이지영) 참고. Targeting 10s-20s. Session_search/memory first. Delegates complex tasks. AI trading (FinceptTerminal). Da Nang based.
```

Key differences from the other examples:
- **Mixed-language clauses** — Korean descriptions for preference/style info (구조화된 분석 선호, 프리미엄 브랜드 큐레이션) left in Korean rather than translated, preserving nuance
- **`·` as separator** — used between mixed-language items within the same clause (`e-commerce·dropshipping (베트남/한국)`) as a visually clean boundary
- **Brand-specific references preserved** — Korean dropshipping case studies (이도인, 이지영) kept as proper names rather than genericized
- **Dual-encoding pattern** — identity/infra in English, preference/detail in Korean, linked by `·` separators

## Density Guidelines

| Section | What to include | Target length |
|---------|----------------|---------------|
| Identity | Name, role, organization | 20-40 chars |
| Infrastructure | Server roles, IPs only if needed, cluster count | 60-100 chars |
| Projects | Active platforms, app direction | 80-120 chars |
| Communication | Language preference, response signals, status indicators, visual style | 60-80 chars |
| Personality | Working style, decision-making speed, trust level, design aesthetic | 50-80 chars |
| Hardware | Local machine specs, self-hosted inference goals | 30-50 chars |
| Toolchain | Key tools in chain order | 40-60 chars |
| Expectations | Output preference, cost sensitivity, debugging approach, tool expectations | 80-120 chars |

## Near-Fill Example (585 chars) — Prose Paragraph Style, 3→1 at 95.5% Utilization

From the 2026-05-24 cron run, compressing USER.md that had reached **95.5% utilization (1,313 chars, 3 entries)** down to **585 chars (42.5%)**. Unlike the key-value or `·`-separator examples above, this uses a **continuous prose paragraph** style — no pipe characters, no colons separating property from value. Each clause flows naturally into the next:

```
Danang (Koraussie7/buldak747) — Korean dev @ DADA-AI (Flutter+FastAPI+PocketBase+LiveKit+Minima). Zero-cost/free-only hard constraint. Servers: privseai, 110/p2p, VPS3. Domains: privseai/kbizhub/ontvkorea. Runs OpenClaw Gw:18789 + OpenClaude + @Ooopencode_bot. Prefers terse Korean commands (재시작/오픈크로드시켜/어), automated no-manual-approval ops, and action-first concise responses. Never edit code directly — 오픈크로드시켜 = delegate to coding agent tool via OpenClaude/OpenCode. MacBook dev, less familiar npm/VS Code. Dashboard: privseai.com/dashboard/.
```

Key differences from the other examples:
- **Prose paragraph structure** — no list formatting, no pipe separators, no `→` chains (except for the workflow). Reads as a single flowing sentence.
- **Slash-separated domains** — `Domains: privseai/kbizhub/ontvkorea` omits `.com` TLD entirely, saving ~12 chars.
- **Parenthetical server roles** — `(Flutter+FastAPI+PocketBase+LiveKit+Minima)` as a single compact parenthetical after the org name, no separate bullet.
- **Korean commands inline** — `재시작/오픈크로드시켜/어` as a slash-separated list within the sentence, not in a separate signal-mapping section.
- **Narrative compression** — redundant facts across 3 entries (e.g. "Korean speaker" + "Korean dev" + "Korean commands") are deduped to a single `Korean dev @ ... Prefers terse Korean commands` clause.
- **Wildcard OS reference** — `MacBook dev` handles the computer/dev-environment fact in 3 words instead of 6+.
- **TLD-free domain format** — `privseai/kbizhub/ontvkorea` communicates the domain names without any `.com` suffix, saving ~12 chars. Assumes the reader/user knows the TLD is `.com` from context.

## Compression Rules

1. **Use property-colon pairs** — `name: value, key: value` (not full sentences)
2. **Comma-separate** within a clause, period-separate between topics
3. **Remove duplicates** — if the same info appears in multiple entries, keep only the most complete version
4. **Remove obvious context** — "Korean developer" can become just "Korean dev" if the context is clear
5. **Use → chains** for tool workflows (`mythos-router→RealMythos→mythos-agent→Telegram`)
6. **Preserve all server roles** — server IPs/names carry critical context; shorten role descriptions instead
7. **Merge project details** — combine building-now + planning-next into one compact clause
8. **One entry per user** — no `§` delimiters needed; the file becomes a single-line entry
9. **No trailing period needed** — single-line format reads cleanly without it
10. **No markdown formatting** — plain text only; avoid bold, links, code blocks
11. **Include personality traits** — working style adjectives like "practical/hands-on, action-oriented, decisive" cost ~40 chars but carry significant signal for how to interact
12. **Include hardware context** — "Mac Mini 128GB RAM" or "wants local model for zero cost" captures the user's infrastructure preferences without cluttering with server IPs.
13. **Use `→` chains for topology** — Condense server/service chains into directional flows: `Cloudflare→OVH→Layer7 Caddy+Docker` is more compact and readable than a bullet list of IPs. Omit IPs that add noise or trigger tirith security scanning in cron context.
14. **Document response-signal mappings explicitly** — If the user has a shorthand like `'same'=structural mismatch` or `그래=proceed`, include it. These signals are invisible in interactive sessions but critical context for future autonomous runs.
15. **Include domain lists compactly** — Rather than `Domains: kbizhub.com, bestbuy747.com, privseai.com, muhantube.com`, write `Domains:kbizhub/privseai/bestbuy747/muhantube` — slash-separated, no spaces, no `.com` suffix when the TLD is uniform.
16. **Keep Korean preference descriptions in Korean** — Instead of translating `구조화된 분석 선호` to "prefers structured analysis", keep the Korean. It's more space-efficient (Korean conveys more information per char) and preserves the exact nuance. Use `·` as a separator when adjacent content switches encoding.
17. **Preserve brand-specific references** — Korean case studies, local competitor names, and regional platform names (이도인, 이지영, 배달의민족) should be kept as proper nouns rather than genericized. Generic versions lose the specific signal about which market the user tracks.

# Memory Maintenance Cron Job — Self-Contained Prompt

Use this prompt when creating a cron job that performs memory-to-Obsidian backup.

**IMPORTANT:** The `memory` tool is NOT available in cron environments (`skip_memory=True` in the cron scheduler). Do NOT investigate config.yaml or retry — the tool always fails. All reads/writes must operate on on-disk files directly.

**FIRST ACTION:** Run the diagnostic script:
```bash
python3 ~/.hermes/skills/autonomous-ai-agents/hermes-agent/scripts/memory-maintenance.py --json --exit-code
```
- Exit 0 → memory below thresholds → proceed to step 2 (proactive archiving only), then `[SILENT]`
- Exit 1 → usage exceeds threshold → follow full pipeline below (proactive archiving + purge)

**FALLBACK when the script is not available (skills not preloaded):**
If the diagnostic script doesn't exist at the expected path (i.e., `skills=['hermes-agent']` was NOT set on this cron job), skip directly to on-disk file access:

0. **Try the well-known paths first** (fastest — works ~90% of the time):
   - `read_file(path='~/.hermes/memories/MEMORY.md')`
   - `read_file(path='~/.hermes/memories/USER.md')`
   - These paths are stable conventions; if both load successfully, skip path discovery and proceed to step 1.

0b. **Only if well-known paths fail** (e.g., `FileNotFoundError` or `~/.hermes/memories/` doesn't exist), fall back to discovery:
   - `search_files(pattern='MEMORY.md', target='files', path='/root')` — finds all memory files across base + all profiles
   - `search_files(pattern='memories', target='files', path='/root/.hermes')` — finds all memory directories
   - Once paths are known, proceed with steps 1-3 below

0a. **Edge case: no memory files exist at all (`search_files` returns empty).** This happens when memory has no configured provider (`memory.provider: ''` in config.yaml) — the memory system was never initialized, so no on-disk files were ever created at `~/.hermes/memories/`. In this case:
   - There are zero entries to archive or maintain
   - Check the Obsidian vault at `/root/obsidian-vault/Hermes Memory/` for prior archives — if comprehensive and up to date, the system is in a healthy steady state
   - Respond `[SILENT]` — no action needed. Do NOT spend turns investigating config.yaml or confirming the empty state with multiple tool calls

1. Read `~/.hermes/memories/MEMORY.md` via `read_file` (agent tool)
2. Read `~/.hermes/memories/USER.md` via `read_file` (agent tool)
3. Count chars: Python `len()` on the file content
4. Proceed with the ALGORITHM below (step 1+)
5. **You MUST also include a retrofit call-out in your report** (see algorithm step 6)

```markdown
You are a memory maintenance agent for Hermes AI.

IMPORTANT: The `memory` tool is NOT available in this cron environment. All reads and writes must operate on the on-disk files directly.

MAINTENANCE_FILES:
- Memory target (base path): ~/.hermes/memories/MEMORY.md
- User target (base path):   ~/.hermes/memories/USER.md
- Profile paths:             ~/.hermes/profiles/<name>/memories/
- Config limits: memory_char_limit=2200 (memory, 60%=1320), user_char_limit=1375 (user, 80%=1100)
- Vault:                     /root/obsidian-vault/Hermes Memory/
- Diagnostic script:         ~/.hermes/skills/autonomous-ai-agents/hermes-agent/scripts/memory-maintenance.py

CORE_RULE (must always be preserved as the sole entry in MEMORY.md):
"ALWAYS scan Obsidian vault (~/obsidian-vault/) first before answering. Cron job auto-purges memory at 60% to Obsidian."

FORMAT of memory files: entries are separated by "\\n§\\n" (newline + section sign + newline).

LOCK FILES: The file-backed memory store creates `*.lock` files during atomic writes. These persist if a session crashes mid-write. They're safe to remove and should be cleaned before any read/write operations:
  `rm -f ~/.hermes/memories/*.lock ~/.hermes/profiles/*/memories/*.lock 2>/dev/null`

ALGORITHM:
0. **Run the diagnostic script first.** It determines whether a full purge is needed:
   - Exit 0 → usage below 60% → skip steps 1,3-5 (full purge not needed) but still do step 2 (proactive archiving). Then respond [SILENT].
   - Exit 1 → usage exceeds threshold → proceed through all steps for full purge.
   - Script unavailable → fall back to direct file access below.
1. Read MEMORY.md and USER.md via `read_file` or `terminal` + `python3`.
2. **CLASSIFY every MEMORY.md entry** (proactive pruning — do this even if below 60%):
   - **Core rule:** Keep — "ALWAYS scan Obsidian vault..."
   - **Server infra** (IPs, SSH config, ports, Docker): Archive to `서버 인프라 (Server Infra).md`
   - **Tool config** (CLI quirks, TTS, frameworks): Archive to `도구 설정 (Tool Config).md`
   - **Dev knowledge** (workflow patterns, conventions): Archive to `메모리 (Memory).md`
   - **Project detail** (features, routes, architecture): Archive to `프로젝트 (Projects).md`
   - **Ephemeral session context** (PR numbers, commit SHAs, TODOs): **Discard** — no vault archive
   - **User profile** (preferences, identity): Leave for USER.md compression at 80%
   
   After classification, archive each non-core/non-ephemeral entry to the appropriate vault file. Then rewrite MEMORY.md with ONLY the kept entries (likely just the core rule). This keeps memory lean proactively, preventing gradual bloat that silently consumes budget.
   a. Parse entries by "\\n§\\n" delimiter.
   b. Count chars: `python3 -c "print(len(open('~/.hermes/memories/MEMORY.md').read()))"` (NOT wc -c!).
   c. **Archive each classified non-core entry:** SCAN for credentials (Login/pass, API keys, tokens, seedphrases). Redact any found. **Before writing to vault, check if the same factual content already exists in a recent archive (within the last 7 days) — if so, skip the vault write to prevent vault file bloat from duplicate archives of the same server/project info.** Save to the appropriate vault file under `/root/obsidian-vault/Hermes Memory/`:
        * Server/infra → 서버 인프라 (Server Infra).md
        * Dev tips/knowledge → 메모리 (Memory).md
        * User profile → 사용자 프로필 (User Profile).md
        * Projects → 프로젝트 (Projects).md
        * Tool config → 도구 설정 (Tool Config).md
      Discard truly ephemeral entries (PR numbers, commit SHAs, TODOs) — do NOT save those to vault.
   d. Rewrite MEMORY.md containing ONLY the kept entries (likely just the core rule). No § delimiter needed for a single entry.
   e. If original usage was below 60%: report "Memory healthy" (proactive archiving already applied).
   f. If 60%+: report what was archived to vault.
3. For USER.md:
   a. Parse entries, count chars, calculate usage against 1,375 limit.
   b. If below 80% (1,100 chars), report "User memory healthy" and skip.
   c. If 80%+:
      - **Before compression, archive the full decompressed profile** to `/root/obsidian-vault/Hermes Memory/사용자 프로필 (User Profile).md` (using the blockquote archive pattern with `> 아카이브: YYYY-MM-DD` header) so no detail is lost.
      - **Compress all entries into a single compact line.** Preserve: identity/role, contact info, project scope, tech stack, infrastructure topology, communication style, nav/skin preferences, cost sensitivity, deep-thinking expectations. Drop verbose prose, full-sentence connectors, and redundant qualifiers.
      - **Concrete example** — compressing 2 entries (1,312 chars, 95.4%) into 1 compact line (593 chars, 43.1%):

        **Before (2 entries, §-delimited):**
        ```
        Danang (Danang) — Korean dev @ DADA-AI/Liberty Reach. Creates Korean short-form TikTok video content using HyperFrames rendering server. Dubbing pipeline: yt-dlp → Whisper STT(KO) → edge-tts vi-VN-HoaiMyNeural/vi-VN-NamMinhNeural → ffmpeg amix(duration=longest). Multi-server infra: Cloudflare → VPS3/OVH(15.204.211.233) Nginx reverse proxy → 225/Layer7(185.55.243.225) Caddy+Docker. Cloudflare telekovi account. Domains: kbizhub.com, privseai.com, muhantube.com, bestbuy747.com. Payment: PortOne(KR) + Hyperswitch(Global) at privseai.com/payment, Astro+React Islands. Dark theme #0a0618. Caddy: /_astro/ needs root-level handler (Flutter SPA conflict), /payment/ uses `handle` not `handle_path`. Design feedback via screenshots, mobile/web parity important. Prefers proactive detailed breakdowns, concise Korean comms, action-first (그래=proceed), ✅❌ status, practical results, clear diagnostics, server-side/API/CLI over browser, delegate_task for heavy work, cost-conscious free-tier, systematic debugging.
        §
        Deep thinking style: "think 10 times as like openmythos" → expects thorough root-cause analysis with dramatic narrative framing. "use grok" → expects best available tools and deep reasoning. Responds with one-word status ("same") when issue persists — doesn't elaborate, expects agent to figure it out.
        ```

        **After (single compact line):**
        ```
        Danang — Korean dev @ DADA-AI. TikTok/HyperFrames content. Dubbing: yt-dlp→Whisper→edge-tts→ffmpeg. Infra: Cloudflare→OVH(15.204.211.233)→Layer7(185.55.243.225) Caddy+Docker. Domains: kbizhub/privseai/muhantube/bestbuy747. Payment: PortOne+Hyperswitch at privseai.com/payment (Astro/React). Dark#0a0618. Caddy: /_astro/ root-level handler, /payment/ `handle`. Prefers concise Korean comms, action-first(그래=proceed), ✅❌status, CLI/API, free-tier/cost-conscious. Deep thinking style: exhaustive root-cause analysis, best tools; responds one-word('same') on persistent issues.
        ```
   
      - **Compression techniques used in the example:**
        * Removed redundant qualifiers ("(Danang)" name repetition, "video content using", "prefers proactive detailed breakdowns" → "action-first")
        * Collapsed multi-server chain to arrow notation (→)
        * Condensed domain list (separate .com → slash-separated)
        * Shortened phrases ("Dark theme #0a0618" → "Dark#0a0618")
        * Merged preference items into compact comma-separated list
        * Dropped full-sentence framing ("Creates..." → "TikTok/HyperFrames content.")
        * Collapsed deep-thinking entry into the main line (no separate § delimiter needed)
      - **Target:** aim for 350-650 chars (well under the 1,375 limit). Verify the compressed file fits with `python3 -c "print(len(open('~/.hermes/memories/USER.md').read()))"`.
      - Rewrite USER.md using `write_file(path='~/.hermes/memories/USER.md', content='<compressed single line>')`.
4. Also check ALL profile paths (~/.hermes/profiles/*/memories/) for memory that may have diverged.
5. Report what was moved/compressed.

6. **Retrofit call-out (if you used direct file access because skills weren't preloaded):**
   Include this exact block in your report so an external curator can fix the job config:
   ```
   **🛠️ Cron job needs retrofit:** This job runs without `skills=['hermes-agent']` and its prompt still instructs `memory()` as the first action (wasted ~3 turns investigating the trap). To fix externally: `cronjob(action='update', job_id='<id>', skills=['hermes-agent'], prompt='<self-contained prompt from template>')`.
   ```
   Do NOT call `cronjob()` from inside the cron run (cron jobs are leaf operations).
   The curator will use `cronjob(action='list')` to find the job ID.

CHARACTER COUNTING: Use `python3 -c "print(len(open(path).read()))"` — this matches
MemoryStore._char_count() exactly. Do NOT use `wc -c` (byte count — overcounts Korean/emoji).
```

## Verification

After creating or updating the job, confirm the preload is active:

```bash
hermes cron list | grep -A6 "memory-auto-purge\|memory-maintenance"
```

**Correct output (skills preloaded):**
```
  Skills: hermes-agent
  Last run: ... ok
```

**Misconfigured output (no skills line):**
```
  Last run: ... ok
```
(No `Skills:` line at all.) If the skills line is missing, the job will burn 3-5 turns on every run investigating the `memory()` trap — fix it.

## Usage

When creating the cron job:

```bash
# Read the template content, then use it as the 'prompt' parameter.
# Optionally include 'hermes-agent' as a loaded skill so the First Action Rule
# and diagnostic script are available from session start:

cronjob(
    action='create',
    name='memory-maintenance',
    schedule='every 12h',
    prompt='<paste template content above>',
    skills=['hermes-agent'],   # Preloads the diagnostic script reference
    workdir='/root/.hermes'
)
```

## Why This Works

- Uses `read_file`/`write_file` (available in cron) instead of `memory` (unavailable in cron)
- Parses `\n§\n` delimiters directly from the on-disk text files
- First Action Rule bypasses the `memory()` trap entirely using the diagnostic script
- Cross-profile aware — checks ALL profiles, not just agent-1
- Uses `python3 len()` for character counting (non-ASCII safe)
- Self-contained: no cross-session dependencies

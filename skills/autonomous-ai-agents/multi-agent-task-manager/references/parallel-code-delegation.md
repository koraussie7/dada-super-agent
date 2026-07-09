# Parallel Code Delegation via delegate_task

Use this pattern when Danang posts multi-file code specs in TeamChat and wants them implemented in parallel (e.g., "Coder 2 — services 4개" + "Coder 3 — screens 5개").

## Read Specs from Server, Not Browser

Danang's "서버팀챗" (server team chat) = the raw `messages.json` file, NOT the web UI at `privseai.com/teamchat/`.

```bash
python3 -c "
import json
with open('/var/www/privseai/puter-apps/teamchat/messages.json') as f:
    msgs = json.load(f)
for i, m in enumerate(msgs):
    t = m.get('text','')
    if 'Coder' in t or 'hyperspace' in t.lower():
        print(f'MSG {i} [{m.get(\"time\")}] LEN={len(t)}')
"
```

## Pattern: Parallel delegate_task

Split work into independent groups that don't share file dependencies:

```python
delegate_task(
    tasks=[
        dict(
            goal="Create N service files with EXACT code from Danang",
            context="...full code or spec file path...",
            toolsets=['file']          # write-only, no reading needed
        ),
        dict(
            goal="Create N screen files + update main.dart/bottom_nav",
            context="...full code + instructions for missing screens...",
            toolsets=['file', 'terminal']  # needs to read existing files
        ),
    ]
)
```

## Managing Large Specs (>10K chars)

Danang often posts specs that are 24K-46K chars. Embedding these in delegate_task context costs tokens and can hit context limits.

**Better approach:** Save the spec to a temp file, then have the subagent read it:

```bash
# Step 1: Main agent saves spec to temp file
python3 -c "
import json
with open('/var/www/privseai/puter-apps/teamchat/messages.json') as f:
    msgs = json.load(f)
with open('/tmp/isek_spec.txt', 'w') as out:
    out.write(msgs[98].get('text',''))
"

# Step 2: In delegate_task context, tell subagent to read the file
context = """
Full spec at /tmp/isek_spec.txt (24K chars). Read it first.
..."
"""

# Step 3: Subagent reads it
with open('/tmp/isek_spec.txt') as f:
    spec = f.read()
```

## Key Rules

1. **Code fidelity:** When Danang provides exact code in messages.json, use it verbatim — do NOT modify. `write_file` the complete content as-is.

2. **Truncated messages:** TeamChat truncates at ~6880 chars. For truncated code (e.g., a screen file cut mid-widget), fill the missing part reasonably following the same style (same imports, same service calls, same theme). Document what was completed vs. original.

3. **Missing screens:** If Danang says "5 screens" but only specified 3 (3a, 3b, 3c), create the remaining 2 (3d, 3e) using the existing service patterns. Choose logical features: e.g., earnings/leaderboard screen for 3d, AI chat screen for 3e.

4. **Subagent toolsets:**
   - `['file']` — enough for write-only tasks (creating new files from known code)
   - `['file', 'terminal']` — needed when subagent must read existing files first (e.g., main.dart to find MultiProvider and patch)

5. **Cross-agent API divergence:** When subagent 1 writes service files and subagent 2 writes screen files that consume them, the screen subagent needs to know the exact service API (class names, method signatures, return types). Include the service API contracts in the screen subagent's context.

6. **Check existing files first:** Before writing new files, check if they already exist and what they contain — especially when the spec says "기존 파일 업데이트" (update existing file). Read the existing file, then decide whether to overwrite or patch.

7. **Dart type casting:** When iterating over `Map<String, dynamic>` entries and returning typed collections, use explicit `.map<String>()` or `.cast<String>()` — Dart's type inference may lose the generic type and return `List<dynamic>`:
   ```dart
   // ❌ Error: List<dynamic> returned as Future<List<String>>
   return cmds.entries.where((e) => e.value == true).map((e) => e.key).toList();
   
   // ✅ Fix: explicit type parameter
   return cmds.entries.where((e) => e.value == true).map<String>((e) => e.key as String).toList();
   ```

8. **Multi-coder parallel delegation via `tasks=[]`:** When Danang posts code for multiple independent coders (e.g., "Coder 2 — 4 services" + "Coder 3 — 5 screens"), the most efficient approach is a single `delegate_task` call with a `tasks` array — one subagent per coder group. Each subagent works independently with isolated context. This avoids sequential bottlenecks and finishes both groups in parallel. Group by file-dependency boundaries: services (no deps) → `['file']` tools only, screens + edits (need to read existing files) → `['file', 'terminal']`.

9. **Verification:** After both subagents finish, run:
   ```bash
   cd /root/DADA-AI/flutter_app && /opt/flutter/bin/flutter analyze 2>&1 | tail -30
   ```
   Ignore pre-existing errors. Fix new errors directly (main agent is faster than a subagent round-trip for one-line fixes).

10. **No auto-build:** Danang explicitly does NOT want Flutter build/deploy unless asked (고 빌드, Rebuild해, build 해). Stop after analyze and wait for signal.

## Build & Deploy (When Asked)

When Danang says "고 빌드" (Go build), run the full build/deploy pipeline:

### Step 1: Try WASM build first
```bash
cd /root/DADA-AI/flutter_app
/opt/flutter/bin/flutter build web --release --wasm --strip-wasm -O4 2>&1 | grep -E "Error|error|FAILED|Failed" | head -10
```

### Step 2: WASM fallback to HTML renderer
If WASM fails with `dart:html` errors (common with `geolocator_web`, maps, or any package using `dart:html` — WASM does not support this library), fall back to standard HTML renderer:
```bash
/opt/flutter/bin/flutter build web --release 2>&1 | tail -5
```
The HTML renderer build succeeds where WASM fails. Report the WASM→HTML fallback to Danang.

### Step 3: Deploy
```bash
# Copy build to Caddy root
cp -r /root/DADA-AI/flutter_app/build/web/* /var/www/privseai/build/web/

# Gzip static assets for performance
find /var/www/privseai/build/web -type f \( -name "*.wasm" -o -name "*.js" -o -name "*.html" -o -name "*.css" -o -name "*.json" \) -exec gzip -kf {} \; 2>/dev/null

# Fix permissions
chown -R www-data:www-data /var/www/privseai/build/web/

# Reload Caddy
systemctl reload caddy 2>/dev/null || caddy reload --config /etc/caddy/Caddyfile 2>/dev/null
```

### Step 4: Verify
```bash
curl -s -o /dev/null -w "%{http_code}" https://privseai.com/
# → Expected: 200
```

## Workflow Sequence

1. Read latest messages from `/var/www/privseai/puter-apps/teamchat/messages.json`
2. Identify task groups (Coder 1/2/3/4) and extract exact code per group
3. For specs > 10K chars, save to `/tmp/<name>_spec.txt`
4. Launch parallel delegate_task — one subagent per Coder group
   - Services (write-only): `toolsets=['file']`
   - Screens + edits: `toolsets=['file', 'terminal']`
5. After all complete, run `flutter analyze`
6. Fix any NEW errors directly (not via subagent)
7. Report summary to Danang: files created, files modified, analyze result

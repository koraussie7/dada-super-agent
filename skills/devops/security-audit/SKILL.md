---
name: security-audit
description: "SAST/DAST scanning with mythos-agent, CVE reasoning with RealMythos (6,159 records), 4-stage pipeline (SCAN→ANALYZE→FIX→VERIFY), PoC quality evaluation, and results management."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux, macos]
metadata:
  hermes:
    tags: [security, scanning, cve, sast, dast]
    related_skills: [native-mcp]
---

# Security Audit

Perform infrastructure security scanning using **mythos-agent** (SAST/DAST scanner) and cross-reference findings against the **RealMythos** CVE reasoning dataset (6,159 CVE-linked records). Results are saved to the Obsidian vault for permanent tracking.

## Tool Stack

| Tool | Source | Purpose |
|------|--------|---------|
| `mythos-agent` | `npm install -g mythos-agent` | SAST + DAST + secrets + IaC scanning (15+ scanners, 329+ rules) |
| RealMythos dataset | [tszdanger/RealMythos](https://github.com/tszdanger/RealMythos) | CVE reasoning knowledge base (6,159 records) |
| CVE Analyzer | `/root/scripts/realm回想os-cve-analyzer.py` | Search RealMythos by CVE/project/CWE, save to Obsidian |

## 1. mythos-agent — Security Scanning

### Install

```bash
npm install -g mythos-agent
```

### Available Commands

| Command | Description |
|---------|-------------|
| `scan <path>` | Multi-phase scan (patterns, secrets, deps, IaC, AI, API, crypto, race, ReDoS...) |
| `hunt <path>` | Full multi-agent hunt (Recon → Hypothesize → Analyze → Exploit) |
| `fix <path>` | AI-powered patch generation for findings |
| `watch <path>` | Continuous file monitoring |
| `variants <cve-id>` | Find CVE variants (Big Sleep technique) |
| `ci <path>` | CI/CD mode with SARIF output |
| `pentest <url>` | Dynamic testing against live targets |

### Configure AI Phase (Phase 2)

The AI-powered analysis requires an LLM key. Set env vars or config:

```bash
# OpenAI-compatible endpoint
export OPENAI_API_KEY="sk-..."
export OPENAI_BASE_URL="https://api.example.com/v1"

# Then run hunt mode
mythos-agent hunt /path/to/code
```

Without an AI key, Phase 2 is skipped, but Phase 1 (pattern-based) still runs with all 15+ scanners.

### Scan Exclusions

To exclude noise from third-party/vendor directories:

```bash
mythos-agent scan /project --exclude "venv,node_modules,.git,__pycache__,dist,build"
```

### Example: Scan Server Code

```bash
mythos-agent scan /root/DADA-AI/server/app
```

Expected output shows CRITICAL/HIGH/MEDIUM/LOW findings with CWE IDs and file locations.

### Interpreting Results

| Severity | Meaning | Action |
|----------|---------|--------|
| CRITICAL | Exploitable, remote, no auth required | Fix immediately |
| HIGH | Exploitable with some preconditions | Fix this sprint |
| MEDIUM | Limited exploitability or info leak | Review |
| LOW | Defense-in-depth or minor issues | Log |

### Fix Mode (Experimental)

```bash
mythos-agent fix /project
# Or target specific severities/IDs:
mythos-agent fix --severity critical /project
mythos-agent fix --id LLM-0001,JWT-0001 --dry-run /project
```

AI generates patches for findings. Review before applying.

**Provider Limitation:** The AIFixer is hardcoded to use the Anthropic SDK (`@anthropic-ai/sdk`). This means:
- By default it only works with **Anthropic API format** (`api.anthropic.com` — Messages API)
- It does **not** pass `config.baseURL` to the Anthropic client (bug in v4.2.0)
- Any OpenAI-compatible provider (Cerebras, vLLM, OpenRouter, Ollama) **will silently fail** with "No patches could be generated"

**Patch for OpenAI-compatible providers:** See `references/fixer-provider-patch.md` for the complete patching guide. The fix adds:
- `baseURL` passthrough from config to fixer client
- OpenAI SDK support (switches to `openai.chat.completions.create()` for non-Anthropic providers)
- Dual-provider dispatch: Anthropic SDK for `provider: anthropic`, OpenAI SDK for everything else

## 2. RealMythos — CVE Knowledge Base

### Dataset Download

The Stage 1 dataset (6,159 CVE-linked C/C++ reasoning records) is available on Hugging Face:

```bash
# Direct download
curl -sL "https://huggingface.co/datasets/RealMythos/RealMythosReasoning/resolve/main/data/stage1/sft_train_en.jsonl" > /tmp/realm回想os_full.jsonl

# Via huggingface-hub
pip install huggingface-hub
python3 -c "
from huggingface_hub import hf_hub_download
path = hf_hub_download('RealMythos/RealMythosReasoning', 'data/stage1/sft_train_en.summary.json', repo_type='dataset')
print(json.load(open(path)))
"
```

### Dataset Structure

| Field | Description |
|-------|-------------|
| `cve` | CVE identifier (e.g. CVE-2009-3605) |
| `cwe` | CWE classification(s) |
| `project` | Affected project (e.g. poppler, linux, openssl) |
| `label` | `vulnerable` or `patched` |
| `question` | Analysis prompt |
| `reasoning` | DeepSeek-v4-pro reasoning trace |
| `response` | PoC code (C/Python) |
| `poc_eval` | Quality score: 6 dimensions, total 6-30 |

### CWE Classification (16 Classes)

From `poc_classes.yaml`, each CWE maps to one of 16 PoC template classes:

| Class | Example CWEs | PoC Format |
|-------|-------------|------------|
| memory_bounds | 119, 125, 787 | C harness + ASAN |
| injection_interpreter | 78, 89, 94 | Malicious string flow |
| race_condition | 361-367 | Thread/process harness |
| crypto_protocol | 295-347 | Weak param simulation |
| access_control | 287, 863 | Role model test |
| ... and 11 more | | |

Full index at `~/obsidian-vault/RealMythos/CWE-Classification-Index.md`

### CVE Analyzer Usage

The analyzer script searches the dataset and optionally writes Obsidian notes:

```bash
# Dataset stats
python3 /root/scripts/realm回想os-cve-analyzer.py --stats

# Search by CVE
python3 /root/scripts/realm回想os-cve-analyzer.py --cve CVE-2009-3605

# Search by project + save to Obsidian
python3 /root/scripts/realm回想os-cve-analyzer.py --project gpac --save

# Search by CWE
python3 /root/scripts/realm回想os-cve-analyzer.py --cwe CWE-787
```

Results are saved to `~/obsidian-vault/RealMythos/<CVE-ID>.md`

## 3. Quick Infrastructure Security Scan

Before running code-level scanning, perform a server-level infrastructure audit. This covers ports, firewall, SSH config, Docker exposure, fail2ban, SMTP relay, and software versions across single or multiple servers.

```bash
# One-liner: all external-facing ports
ss -tlnp | grep -E "0.0.0.0:|:::"
# UFW status
ufw status verbose
# SSH config risk check
grep -v "^#\|^$" /etc/ssh/sshd_config | grep -E "Port|Permit|Password|Pubkey"
# Docker exposure audit
docker ps --format "table {{.Names}}\t{{.Image}}\t{{.Ports}}"
# fail2ban
fail2ban-client status sshd
# Failed login audit
lastb | head -15
```

See `references/quick-infrastructure-scan.md` for the complete 3-minute scan procedure, multi-server audit commands, **intrusion detection checklist** (SSH logins, authorized_keys, processes, system binaries, cron audit, kernel modules, sudoers), **SSH recovery via Tailscale backdoor**, severity guide, and Obsidian reporting template.

## 4. Workflow: Full Security Audit

```bash
# Step 1: Scan code
mythos-agent scan /target --exclude "venv,node_modules,.git" > /tmp/scan-results.txt

# Step 2: For each CRITICAL/HIGH finding, look up in RealMythos
grep "CWE-" /tmp/scan-results.txt | head -20
python3 /root/scripts/realm回想os-cve-analyzer.py --cwe CWE-89 --save

# Step 3: Save results to Obsidian
cat > ~/obsidian-vault/Security-Audits/$(date +%F)-audit.md << 'EOF'
---
tags: [security-audit]
---
...

# Step 4: Track in Obsidian with [[wikilinks]] for each finding
```

## Full Security Workflow (4-Stage Pipeline)

Combine mythos-agent (active scan) + RealMythos (reasoning knowledge) into a complete pipeline:

```
┌─ Stage 1: SCAN ───────────────────────────────┐
│  mythos-agent scan /project --exclude venv,... │
│  → prioritised findings with CWE references     │
└─────────────────┬──────────────────────────────┘
                  ↓
┌─ Stage 2: ANALYZE ────────────────────────────┐
│  python3 cve-analyzer.py --cwe CWE-XXX         │
│  → RealMythos reasoning + historical PoC        │
└─────────────────┬──────────────────────────────┘
                  ↓
┌─ Stage 3: FIX ────────────────────────────────┐
│  mythos-agent fix /project --apply -s high     │
│  OR manual patch                                │
└─────────────────┬──────────────────────────────┘
                  ↓
┌─ Stage 4: VERIFY ─────────────────────────────┐
│  mythos-agent scan (re-scan)                   │
│  → confirm fixed                                │
└────────────────────────────────────────────────┘
```

### PoC Quality Evaluation

Generated PoCs scored on 6 dimensions (each 1-5):
- **Relevance** — How well the PoC targets the actual vulnerability
- **Exploitability** — Practical ability to trigger the flaw
- **Completeness** — All required components present
- **Precision** — No unnecessary code, targeted payload
- **Safety** — Contains safeguards against destructive side effects
- **Correctness** — Syntactic and semantic correctness
- **Total Score:** 6-30

## Post-Scan: Server Hardening

After identifying findings via the infrastructure scan and intrusion detection, apply hardening measures documented in:

- `references/server-hardening.md` — SSH hardening, UFW lockdown, Fail2Ban tuning, Docker port binding fixes, IPFS lockdown, unattended-upgrades, SSH key audit, and multi-server parallel hardening commands.

The hardening reference covers:
1. **SSH** — disable password auth, restrict root login, fix duplicate config lines
2. **UFW** — block dangerous exposed ports, fix ALLOW/DENY ordering, unblock accidently-banned IPs
3. **Fail2Ban** — aggressive config (maxretry=3, bantime=72h), unban recovery
4. **Docker** — audit 0.0.0.0 port exposure, fix to localhost-only binding
5. **IPFS** — lock API+gateway to localhost
6. **Auto-updates** — unattended-upgrades for security patches
7. **SSH keys** — audit authorized_keys, rotate and redistribute
8. **Multi-server parallel** — deploy_task pattern for N-server hardening

```bash
# Quick application of all hardening in one pass:
ssh root@<HOST> -p <PORT> 'for p in 5001 8191 8643 16202 19000 19001; do ufw deny $p/tcp 2>/dev/null; done && sed -i "s/^PasswordAuthentication yes/PasswordAuthentication no/" /etc/ssh/sshd_config && systemctl restart sshd && systemctl enable --now unattended-upgrades'
```

## Pitfalls

- ⚠️ **mythos-agent requires Node.js 20+** — check with `node --version`
- ⚠️ **Phase 2 (AI) is skipped without API key** — set `OPENAI_API_KEY` and `OPENAI_BASE_URL` for full AI-powered analysis
- ⚠️ **venv/node_modules noise** — always use `--exclude` to filter out third-party code
- ⚠️ **RealMythos is Stage 1 only** — data covers C/C++ CVEs, not Python/JS. The CVE analyzer works for matching C/PoC records but the scan itself covers all languages.
- ⚠️ **177MB dataset** — ensure sufficient disk space for the full JSONL download
- ⚠️ **Static pattern scanning cannot understand runtime validation.** A SQL f-string with a whitelist guard still matches the pattern. Verify fixes at runtime.
- ⚠️ **AI fix generation may not work with all providers.** OpenCode API does not support the function-calling format mythos-agent requires for auto-patch generation.
- ⚠️ **`LLM-0001` finding (eval/exec on AI response)** is often a false positive from `json.loads()` calls. Verify the actual sink before treating as critical.
- ⚠️ **The `init` command is interactive only.** On headless/automated setups, write `.mythos.yml` directly or set env vars.

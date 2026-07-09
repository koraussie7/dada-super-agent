---
name: realmythos-reasoning
description: Security reasoning methodology from RealMythos (6,159 CVE records). Structured C/C++ vulnerability analysis patterns — buffer overflow, input validation, info leak, race conditions, and more.
---

# RealMythos Security Reasoning Methodology

Based on the RealMythos dataset (6,159 CVE-linked C/C++ security reasoning records). Load this skill when doing **code review, vulnerability analysis, or security audit** to apply structured reasoning patterns.

## Core Analysis Framework

### Step 1: Context Mapping
- **What** does the function do? (parse input, copy data, allocate memory, validate?)
- **Where** do inputs come from? (network, file, user input, internal API?)
- **What** are the constraints? (buffer size, allocation size, type limits?)
- **Who** calls this? (trusted/untrusted context?)

### Step 2: Trace Data Flow
- Identify **attacker-controlled inputs** and trace them through the code
- Look for **size/length values** derived from input — these are prime suspects
- Check **array indices** and **loop bounds** computed from input
- Examine **implicit casts** between signed/unsigned types

### Step 3: Boundary Verification
- Is there a **bounds check**? If yes, does it correctly handle edge cases? (off-by-one, signedness)
- Check **post-increment** patterns: `buf[idx++] = val` — idx checked BEFORE or AFTER increment?
- Verify **allocation sizes**: `malloc(n * sizeof(T))` — can `n` overflow the multiplication?
- Look for **implicit truncation**: 64-bit size stored in 32-bit variable

### Step 4: Common Vulnerability Patterns by CWE

#### CWE-119: Buffer Overflow
```
buf[controlled_index] = controlled_data  ← no bounds check?
memcpy(buf, src, controlled_size)          ← size from input?
Allocation = user_supplied_size            ← integer overflow?
```
**Key indicators:** Missing/incomplete bounds check, signed comparison of unsigned value, integer overflow in size calculation, post-increment index without guard.

#### CWE-20: Input Validation
```
int n = recv(fd, buf, sizeof(buf), 0);    ← negative return?
switch(user_type): case UNEXPECTED: ...    ← missing default?
```
**Key indicators:** Negative return values treated as success, missing default in switch, enum values out of range, string operations on untrusted input.

#### CWE-125: Out-of-bounds Read
```
while(buf[i] != '\0') { ... i++; }          ← no length limit?
memcmp(buf, expected, user_len)             ← length from attacker?
```
**Key indicators:** Missing null terminator, read beyond buffer boundary, comparison length attacker-controlled.

#### CWE-476: NULL Pointer Dereference
```
result = malloc(size);                      ← NULL not checked?
ptr->field = val;                           ← NULL from function return?
```
**Key indicators:** Unchecked malloc/calloc return, function returns NULL not handled, dereference before NULL check.

#### CWE-362: Race Condition
```
if(access(path, R_OK) == 0) {              ← TOCTOU!
    fd = open(path, O_RDONLY);
}
check → use gap with shared resource
```
**Key indicators:** TOCTOU (time-of-check-time-of-use), non-atomic check+act, shared resource without lock.

### Step 5: PoC Construction
- Minimal trigger: smallest input that reaches the vulnerable path
- Must **not** depend on ASLR/heap layout when possible
- For buffer overflow: demonstrate controlled write past boundary
- For OOB read: demonstrate information leak via adjacent memory
- Verify PoC produces observable effect: crash, leak, or controlled write

### Step 6: Label Decision
- **vulnerable**: clear exploit path, attacker controls the dangerous value
- **not vulnerable**: boundary is enforced, input is sanitized, or path is unreachable
- **uncertain**: needs more context (augmented_context should help)

## Key CWEs in Dataset (by frequency)
| CWE | Name | Count |
|-----|------|-------|
| CWE-119 | Buffer Overflow | ~1,391 |
| CWE-20 | Input Validation | ~591 |
| CWE-200 | Information Leak | ~517 |
| CWE-125 | OOB Read | ~480 |
| CWE-189 | Numeric Errors | ~431 |
| CWE-264 | Permissions/Auth | ~431 |
| CWE-399 | Resource Mgmt | ~406 |
| CWE-703 | Error Handling | ~382 |
| CWE-476 | NULL Deref | ~259 |
| CWE-362 | Race Condition | ~160 |

## Generalization: Non-Security Debugging

The 6-step methodology works for ANY multi-component system debugging, not just security:

| Step | Security Context | Production Debugging Context |
|-----|-----------------|------------------------------|
| **1. Context Mapping** | What does function do? Where are inputs? | What is app stack? (Flutter → API → Caddy → filesystem) |
| **2. Trace Data Flow** | Trace attacker-controlled inputs | Trace `video_url` from API response through Caddy to MP4 file |
| **3. Boundary Verification** | Bounds checks, signedness, edge cases | Check each layer: Caddy config, Cloudflare, file existence, codec |
| **4. Pattern Match** | CWE vulnerability patterns | HTTP 525 (SSL), missing domain block, missing thumbnails |
| **5. PoC** | Write exploit to demonstrate | Test URL via curl, verify HTTP 200 + content-type |
| **6. Label Decision** | Vulnerable or not | Root cause identified → fixed ✅ |

### Data Validation: API Response vs Filesystem Mismatch

A common cross-domain bug: the API returns URLs referencing files that don't exist on disk.

```bash
# Dump all file references from API response
curl -s http://localhost:PORT/api/endpoint | python3 -c "
import json,sys
d=json.load(sys.stdin)
# Collect all URLs containing filenames
urls = []
for item in d.get('data', []):
    for key in ['video_url', 'thumbnail_url', 'file_url']:
        if key in item and item[key]:
            urls.append(item[key])
for u in urls:
    print(u)
" > /tmp/api_refs.txt

# Check each referenced file against the filesystem
for ref in $(cat /tmp/api_refs.txt); do
    fname=$(basename "$ref" | sed 's/\?.*//')
    path=$(find /storage -name "$fname" 2>/dev/null)
    if [ -n "$path" ]; then echo "✅ $fname → $path"
    else echo "❌ $fname MISSING"; fi
done
```

This catches: missing thumbnails, incorrect file extensions, stale references after cleanup, path prefix mismatches.

Great for: API debugging, video/streaming issues, CI failures, auth flows, config drift.

## Usage
Load this skill when doing:

* **Code review** of C/C++ codebases
* **Security audit** of network-facing components
* **Vulnerability research** — use the structured reasoning chain
* **PoC development** — apply the PoC construction methodology
* **Multi-component debugging** — apply the 6-step chain to any production issue
* **Pair with mythos-router** SWD protocol for verified analysis

### CVE Analyzer CLI

Search the full 6,159-record dataset directly from the command line:

```bash
# Dataset stats (top CWEs, top projects, PoC score distribution)
python3 /root/scripts/realm回想os-cve-analyzer.py --stats

# Search by CVE
python3 /root/scripts/realm回想os-cve-analyzer.py --cve CVE-2009-3605

# Search by project
python3 /root/scripts/realm回想os-cve-analyzer.py --project openssl

# Search by CWE class
python3 /root/scripts/realm回想os-cve-analyzer.py --cwe CWE-787

# Save matching records as Obsidian notes
python3 /root/scripts/realm回想os-cve-analyzer.py --project gpac --save
```

The full dataset lives at `~/realm回想os_full.jsonl` (177 MB, 6,159 JSONL records).

## Pipeline Code (Stage 1 Reproducibility)

The data-generation pipeline lives at `/tmp/RealMythos/stage1-dataset/pipeline/`:

```
pipeline/reasoning_expr/
├── run_reasoning.py    ← 7-step pipeline (context aug → reasoning → PoC eval → rewrite → SFT → baseline)
├── prompt_router.py    ← CWE → PoC class router (fast path + LLM fallback)
├── prompt_templates/
│   └── poc_classes.yaml  ← 16 vulnerability classes with analysis focus + PoC format
├── poc_eval.py         ← 6-dimension PoC quality scoring
├── context_augmentation.py ← self-contained check + missing context generation
└── prepare_hf_stage1_dataset.py ← HF dataset export
```

Run individual pipeline steps:
```bash
python run_reasoning.py --mode pipeline --steps 1 2 3 --max-pairs 3
```

## Quick Reference Files

| File | Contents |
|------|----------|
| `references/dataset-guide.md` | How to query RealMythos from HuggingFace for few-shot prompting |
| `references/examples.md` | CWE-119/20/362 with full reasoning chains and PoC code |
| `references/pipeline-commands.md` | Full CVE analyzer CLI reference + pipeline run commands |
| `references/analyzer-reference.md` | CVE analyzer script usage and programmatic API |
| `references/video-debugging-worked-example.md` | Non-security application of the 6-step method to video playback debugging |

## Related Skills

| Skill | Relation |
|-------|----------|
| `vulnerability-analysis` | Pipeline automation + CVE analyzer scripts (merged into this skill) |

# RealMythos Dataset — Quick Reference

**HuggingFace:** https://huggingface.co/datasets/RealMythos/RealMythosReasoning

Format: JSONL (one JSON object per line), 6,159 records.

## Schema

| Field | Type | Description |
|-------|------|-------------|
| `cve` | string | CVE identifier (e.g. CVE-2017-15650) |
| `cwe` | string[] | CWE classifications (e.g. ["CWE-119"]) |
| `project` | string | Affected project (e.g. musl, openssl, linux) |
| `label` | string | "vulnerable" or "not_vulnerable" |
| `self_contained` | bool | True if context is enough for analysis |
| `augmented_context` | string | Extra context provided (may be null) |
| `question` | string | The analysis prompt (vulnerable? root cause? PoC?) |
| `reasoning` | string | Full chain-of-thought reasoning (~800-1500 words) |
| `response` | string | PoC exploit code or mitigation |
| `reasoning_source` | string | How reasoning was generated |
| `poc_eval` | object | PoC quality assessment (relevance, accuracy, exploitability) |
| `review_flag` | string | Human review flag (may be null) |

## Querying for Few-Shot Prompting

### By CWE
```python
import requests, json
url = "https://huggingface.co/datasets/RealMythos/RealMythosReasoning/resolve/main/data/stage1/sft_train_en.jsonl"
for line in requests.get(url).iter_lines():
    if not line: continue
    d = json.loads(line)
    if "CWE-119" in d.get("cwe", []) and d["label"] == "vulnerable":
        print(d["reasoning"][:500])  # Use as few-shot example
        break
```

### By CVE
```bash
curl -sL "https://huggingface.co/datasets/RealMythos/RealMythosReasoning/resolve/main/data/stage1/sft_train_en.jsonl" \
  | grep "CVE-2014-3509" | python3 -m json.tool
```

## Use Cases

- **Few-shot prompting for code review** — extract reasoning chains matching the target CWE
- **SWD prompt enhancement** — inject reasoning patterns into mythos-router's system prompt
- **Pattern library** — use the 6-step framework from the parent skill

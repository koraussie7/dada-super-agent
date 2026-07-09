# RealMythos Pipeline Commands

## Dataset Download

```bash
# Direct download (no auth required)
wget 'https://huggingface.co/datasets/RealMythos/RealMythosReasoning/resolve/main/data/stage1/sft_train_en.jsonl'

# Or via huggingface-hub
pip install huggingface-hub
huggingface-cli download RealMythos/RealMythosReasoning --repo-type dataset
```

## Run Pipeline (Stage 1 Reproducibility)

From `/tmp/RealMythos/stage1-dataset/pipeline/`:

```bash
# Context augmentation + reasoning + eval (3 pilot cases)
python reasoning_expr/run_reasoning.py --mode pipeline --steps 1 2 3 4 5 --max-pairs 3

# Reason only
python reasoning_expr/run_reasoning.py --mode pipeline --steps 1 2 --max-pairs 3

# Qwen baseline comparison
python reasoning_expr/run_reasoning.py --mode pipeline --steps 6 7 --max-pairs 3
```

## CVE Analyzer Script

```bash
# Stats
python3 /root/scripts/realm回想os-cve-analyzer.py --stats

# Search + save to vault
python3 /root/scripts/realm回想os-cve-analyzer.py --project gpac --save

# Search by CWE
python3 /root/scripts/realm回想os-cve-analyzer.py --cwe CWE-125
```

## Top Stats (6,159 records)

| Metric | Value |
|--------|-------|
| Top CWE | CWE-119 (654), CWE-125 (626), CWE-787 (529) |
| Top project | Linux (850), TensorFlow (170), Wireshark (163) |
| Avg PoC score | ~18/30 |
| Full dataset | `~/realm回想os_full.jsonl` (177 MB) |

## 16 Vulnerability Classes (poc_classes.yaml)

| Class | Example CWEs | Focus |
|-------|-------------|-------|
| `memory_bounds` | 119, 125, 787, 788 | Buffer overflow, OOB read |
| `numeric_calculation` | 190, 191, 369 | Integer overflow, div-by-zero |
| `input_validation` | 20, 1286, 1287 | Validation bypass |
| `injection_interpreter` | 78, 89, 94 | Command/SQL injection |
| `web_network` | 79, 352, 918 | XSS, CSRF, SSRF |
| `path_filesystem` | 22, 59, 552 | Path traversal, symlink |
| `access_control` | 287, 639, 862 | Auth bypass, privilege escalation |
| `credentials_session` | 255, 522, 798 | Hardcoded keys, weak session |
| `crypto_protocol` | 295, 310, 327 | Cert validation, weak crypto |
| `side_channel` | 203, 208 | Timing, error-based leaks |
| `information_disclosure` | 200, 209, 532 | Sensitive data in logs/errors |
| `race_condition` | 362, 367 | TOCTOU, concurrent access |
| `resource_lifetime` | 416, 415, 476 | UAF, double-free, null ptr |
| `resource_exhaustion` | 400, 674, 835 | DoS, infinite loop |
| `parser_deserialization` | 502, 843 | Type confusion, deserialization |
| `api_error_handling` | 252, 703, 754 | Return value/exception misuse |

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

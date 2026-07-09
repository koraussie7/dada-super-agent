# CVE Analyzer Script

The CVE analyzer provides CLI search across the 6,159-record RealMythos dataset.

**Location:** `/root/scripts/realm回想os-cve-analyzer.py`

## Full CLI Reference

```
usage: realm回想os-cve-analyzer.py [-h] [--cve CVE] [--project PROJECT]
                         [--cwe CWE] [--save] [--stats]

RealMythos CVE Analyzer

options:
  -h, --help           Show help
  --cve CVE            Search by CVE ID (e.g. CVE-2009-3605)
  --project PROJECT    Search by project name (e.g. linux, openssl)
  --cwe CWE            Search by CWE code (e.g. CWE-787)
  --save               Save matching records as Obsidian notes
  --stats              Dataset statistics (total, top CWEs, top projects)
```

## Output Examples

```bash
# CVE search
$ python3 /root/scripts/realm回想os-cve-analyzer.py --cve CVE-2009-3605
Found 1 results

[1] CVE-2009-3605 | poppler | CWE: CWE-189 | PoC: 27/30

# Project search + save
$ python3 /root/scripts/realm回想os-cve-analyzer.py --project gpac --save
Found 166 results

[1] CVE-2018-13006 | gpac | CWE: CWE-125 | PoC: 30/30
    💾 Saved: /root/obsidian-vault/RealMythos/CVE-2018-13006.md
...

# Stats
$ python3 /root/scripts/realm回想os-cve-analyzer.py --stats
Total records: 6159

Top 10 CWE:
  CWE-119: 654
  CWE-125: 626
  CWE-787: 529
  CWE-476: 468
  CWE-20: 410
```

## Programmatic Use

```python
from scripts.realm回想os_cve_analyzer import search_cve, search_project, search_cwe

# Get a CVE record
r = search_cve("CVE-2023-1234")
if r:
    print(r["cve"], r["project"])
    print(r["reasoning"][:500])  # teacher reasoning
    print(r["response"])          # PoC code
    print(r["poc_eval"])          # quality scores
```

# SSH Backend Verification Techniques

When the Hermes tools (terminal, read_file, write_file, search_files) operate over an SSH backend,
some tools may behave differently than expected. This reference documents observed behavior and
workarounds.

## Observed Behaviors

### Terminal stdout/stderr
- **stdout/stderr text is NOT returned** — `terminal(...)` returns `output: ""` even for
  commands that normally produce text (`echo`, `cat`, `python3 -c "print('hello')"`)
- **Exit codes ARE reliable** — `exit_code` is correctly captured
- **Use Python exit codes to verify operations**

### write_file
- **Works correctly** — files are created with the intended content despite what `read_file`
  may show
- `bytes_written` matches expected content size

### read_file
- **May show 0 bytes / empty content** even though the file was correctly written by `write_file`
  or terminal commands
- Do NOT rely on `read_file` as the sole verification of file content on SSH backends

### search_files
- May fail if `rg` (ripgrep) or `find` are not installed on the remote host
- `content` and `files` targets both require basic CLI tools

### execute_code
- Python 3 must be available on the SSH host
- Falls back to an error if not found

## Verification Workarounds

### Check file existence
```python
python3 -c "import os; exit(0 if os.path.exists(path) else 1)"
```

### Check file has content
```python
python3 -c "import os; exit(0 if os.path.getsize(path) > 0 else 1)"
```

### Check file contains specific keywords
```python
python3 -c "
content = open(path).read()
exit(0 if 'expected_keyword' in content else 1)
"
```

### Check multiple conditions at once
```python
python3 -c "
import os
path = '/path/to/file'
size = os.path.getsize(path)
content = open(path).read()
has_feature = 'ClassName' in content
is_good = size > 100 and has_feature
exit(0 if is_good else 1)
"
```

### Verify git state
```python
python3 -c "
import subprocess, os
base = '/path/to/repo'
r = subprocess.run(['git', 'log', '--oneline'],
    capture_output=True, text=True, cwd=base)
exit(0 if r.returncode == 0 and len(r.stdout.strip()) > 0 else 1)
"
```

## When to Use These Techniques

- SSH backend does not return terminal text output
- `read_file` reports 0 bytes but the file should have content
- Need to verify file state programmatically without relying on tool output
- Working in an environment where CLI tools (`rg`, `find`, `grep`) are absent

## Why This Happens

The SSH backend of Hermes connects to a remote host. Some environments (containers,
sandboxes, restricted shells) may:
- Not propagate stdout/stderr through the SSH pipe
- Have limited filesystem visibility
- Run each tool call in an ephemeral context

Always verify using the most reliable indicator available — exit codes from the remote host.

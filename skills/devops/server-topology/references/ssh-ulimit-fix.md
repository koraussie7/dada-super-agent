# SSH Session Ulimit Fix — "Too Many Open Files"

## Problem
```
Command execution failed: OSError: [Errno 24] Too many open files: '</path/to/something>'
```

Hermes terminal commands (especially `execute_code()` with nested `terminal()` calls) exhaust the SSH session's per-process file descriptor limit.

## Quick Diagnosis

```bash
# 1. Current session limit
ulimit -n
ulimit -Sn   # soft (usually 1024 — the problem)
ulimit -Hn   # hard (usually 1048576 — fine)

# 2. System-wide usage
cat /proc/sys/fs/file-nr
# Format: 9536  0  9223372036854775807
#         ^used ^unused ^max
# If used < max by wide margin → per-process limit is the issue

# 3. Hermes process FD usage
ls /proc/<pid>/fd/ 2>/dev/null | wc -l

# 4. PAM limits active?
grep pam_limits.so /etc/pam.d/ssh* /etc/pam.d/sshd* 2>/dev/null
```

## Typical Findings

| Check | Problem Value | Healthy Value |
|-------|--------------|---------------|
| `ulimit -Sn` | **1024** | 65536+ |
| `file-nr used` | 9536 | Under 1M |
| Hermes FD count | 47 | Under 200 (depends on concurrent work) |
| PAM limits | Active | Active |

## Fix

### Immediate (one command)
```bash
ulimit -n 65536
```
⚠️ Only lasts for the current terminal() call.

### Persistent (survives reconnect)

**1. Shell init files**
```bash
echo "ulimit -n 65536" >> /root/.bashrc
echo "ulimit -n 65536" >> /home/hermes/.bashrc  # if hermes user exists
```

**2. limits.conf**
```bash
cat >> /etc/security/limits.conf << 'EOF'
root soft nofile 65536
root hard nofile 1048576
hermes soft nofile 65536
hermes hard nofile 1048576
* soft nofile 65536
* hard nofile 1048576
EOF
```

**3. systemd sshd override**
```bash
mkdir -p /etc/systemd/system/ssh.service.d/
cat > /etc/systemd/system/ssh.service.d/limits.conf << 'EOF'
[Service]
LimitNOFILE=65536
EOF
```

**4. systemd user@ override** (covers user-scoped processes)
```bash
mkdir -p /etc/systemd/system/user@.service.d/
cat > /etc/systemd/system/user@.service.d/limits.conf << 'EOF'
[Service]
LimitNOFILE=65536
EOF
```

**5. Apply**
```bash
systemctl daemon-reload
```

## Verification
```bash
ulimit -n  # should show 65536 or higher
```

## Root Cause

- Default SSH login (via PAM) applies a soft limit of 1024
- Hermes terminal commands create subprocesses via bash — each `|`, `$(...)`, or pipe opens a new FD
- `execute_code()` creates a temp dir, writes script.py, runs Python which calls terminal() which creates more subprocesses
- With 1024 limit, complex commands exhaust FDs quickly under heavy execution
- System-wide `fs.file-max` is almost never the bottleneck (default is millions on modern kernels)

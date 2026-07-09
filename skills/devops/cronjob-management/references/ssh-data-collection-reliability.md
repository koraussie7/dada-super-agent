# SSH Data Collection Reliability Patterns

## When This Applies

Cron jobs that SSH into a remote server, fetch status data (JSON, metrics, status endpoints), and write to a local dashboard file. Common in multi-server monitoring setups.

## The Stale Data Trap

The most common failure: SSH connection fails (daemon down, firewall change, port change, network blip) and the script silently leaves **stale data** in place. The dashboard shows a "green" status long after the server went dark.

### Weak fallback (what to avoid)

```python
# BAD: Only creates fallback if file doesn't exist yet
except Exception as e:
    print(f"ERR: {e}")
    if not output_path.exists():
        output_path.write_text(fallback_json)
```

This means: day 1, file exists with `status: "running"`. Day 7, SSH has been down for 6 days but the file still says `status: "running"`. No one notices.

### Strong fallback (recommended)

```python
# GOOD: Always write current state — "unreachable" is honest data
except Exception as e:
    stale = json.loads(output_path.read_text()) if output_path.exists() else {}
    fallback = {
        **stale,
        "worker": {**stale.get("worker", {}), "status": "unreachable"},
        "health": {"score": 0, "issues": ["SSH unreachable"]},
        "last_updated": datetime.utcnow().isoformat() + "Z",
        "fetch_error": str(e),
    }
    output_path.write_text(json.dumps(fallback, indent=2))
    print(f"ERR: {e} — wrote degraded status")
```

Key design choice: preserve the last-known-good data (uptime, disk usage, file counts) alongside the `"status": "unreachable"` signal. This tells the viewer both: (a) the server is currently unreachable, and (b) here's what we knew before it went dark.

## SSH Connectivity Diagnosis (from a cron context)

When the SSH connection fails, here's the fast diagnosis sequence a debugging agent would follow:

| Step | What to check | How | Signal |
|------|---------------|-----|--------|
| 1 | Host reachable? | `ping -c 2 -W 3 $IP` | 0% loss = reachable |
| 2 | Port 22 open? | `timeout 2 bash -c "echo >/dev/tcp/$IP/22"` | OK = reachable |
| 3 | Port scan (if 22 closed) | Loop common SSH ports: 2222, 8022, 9922, 443, 8443 | Any open? |
| 4 | Try all known host variants | Try `~/.ssh/config` aliases, public IP, and Tailscale IP separately — the same server may be accessible through multiple paths with different ports | At least one should work |
| 5 | SSH key exists? | `ls -la /root/.ssh/id_*` | File found? |
| 6 | SSH config alias? | `cat /root/.ssh/config` | Host alias defined? |
| 7 | Verbose SSH | `ssh -vvv -o ConnectTimeout=5 $HOST` | Where does it hang? |

### Port Discovery Tactics

When the default SSH port (22) fails, **don't assume the server is down** — many Tailscale/ZeroTier setups use non-default ports. The same physical server may be reachable through multiple IP:port pairs:

```bash
# Try both public and Tailscale IPs across common ports
for port in 22 2222 8022 443 8443; do
  for ip in "185.55.240.110" "100.116.169.93"; do
    timeout 2 bash -c "echo >/dev/tcp/$ip/$port" 2>/dev/null && echo "OPEN: $ip:$port"
  done
done
```

**Real example (July 2026):** The `p2p` server (110/Tailscale node) was unreachable on port 2222 (its Tailscale SSH port) from the main Hermes server, but reachable on port 22 (its public SSH port). Both IPs pointed to the same physical machine with different port mappings. The same server had three SSH config aliases (`p2p`, `110`, `110-server`, `110-pub`) — each with a different IP:port combination.

**Priority order:** Try `~/.ssh/config` aliases first (they encode the most reliable known-good path), then try the full cartesian product of known IPs × known ports for that host.

## Multi-Source Fallback Pattern (Cloud → SSH → Degraded)

For the highest availability, a dashboard data-collection script should try **two independent fetch sources** before writing a degraded status. Each source has a different failure mode, so they don't fail together:

| Source | Failure mode | Recovery |
|--------|-------------|----------|
| **Cloud/S3** (HTTP GET) | Permissions changed, file deleted/expired, bucket policy changed | SSH fallback |
| **SSH** (direct server read) | Daemon down, SSH port changed, firewall rule changed, network partition | S3 may still work |
| **Degraded** (fallback status) | Both sources down | Alert escalation |

### Implementation pattern

```python
def main():
    json_data = fetch_from_s3()
    source = "S3"
    if not json_data:
        json_data = fetch_via_ssh()
        source = "SSH"

    if json_data:
        write_dashboard(json_data, source)   # live data
    else:
        write_degraded_status("Both sources failed")
```

Key design rule: **SSH must read a live status file** from the remote server, not SSH → yet another S3 command (that just moves the failure point). The SSH path should use `ssh host cat /path/to/status.json` or a local endpoint that returns immediately.

### Real example (July 2026)

`fetch-loop-worker.py` was failing because the S3 JSON file (pushed by a bash script from a remote server) returned 404. Root cause: the push script on the remote server had:
1. **Unquoted multi-line bash variable** — `STATUS_JSON={...}` wraps JSON across multiple lines without quotes. Bash captures only the first token on the `=` line (`{`), making `$STATUS_JSON` an empty string. Fix: `STATUS_JSON='{...}'` (single quotes preserve newlines and special chars) or read from a file via `$(cat /path/to/file)`.
2. **Broken AWS CLI** — Python dependency conflict (`KeyError: 'opsworkscm'`) on the remote server prevented any S3 upload. This was a separate issue that the SSH fallback bypassed entirely.

The fix: added an SSH fallback that reads `/var/www/loop-master-worker/status.json` directly from the 110 server via `ssh root@185.55.240.110 cat /var/www/loop-master-worker/status.json`. The script now tries S3 first (fast, no server load) and falls back to SSH. The dashboard never shows "unreachable" unless both sources fail.

```python
# Python with subprocess (no paramiko dependency needed for simple file reads)
import subprocess

def fetch_via_ssh():
    result = subprocess.run(
        ["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=5", "root@host",
         "cat", "/path/to/status.json"],
        capture_output=True, text=True, timeout=15
    )
    if result.returncode != 0:
        return None
    return result.stdout.strip()
```

## Script Robustness Checklist

When writing or reviewing an SSH data-fetch cron script:

- [ ] **Uses SSH config alias** — not a hardcoded IP + key path pair. This survives key rotations and host migrations.
- [ ] **Timeout is set** — `timeout=10` on `ssh.connect()` and/or a shell-level `timeout` wrapper. A stuck SSH should never outlive the cron job.
- [ ] **Stale data is overwritten on failure** — always write current state, even if it's "unreachable". Never leave last-week's "running" status in place.
- [ ] **Multi-source fallback** — try a cloud source (S3/HTTP) AND a direct server source (SSH) before falling to degraded. Two independent failure modes provide better coverage than one.
- [ ] **Fetch error is included in output** — the dashboard or downstream consumer should know *why* the data is stale.
- [ ] **Serializable output** — JSON is preferred. The output should be directly consumable by the dashboard without further processing.
- [ ] **Preserves known-good data** — when writing a degraded status, keep the last-known-good readings (uptime, disk, counters) alongside the unreachable flag.
- [ ] **Logs to stderr** — cron captures STDERR and may deliver it. Use `print(f"ERR: ...", file=sys.stderr)` for operator-visible failures.
- [ ] **Idempotent** — running the script twice with the same inputs produces the same result. No side effects beyond writing the output file.

## Real Example (May 2026)

The `fetch-loop-worker.py` script fell into the stale data trap:
- SSH key was hardcoded as `id_ed25519` but the SSH config used `id_225to110` — minor mismatch, but when SSH was also unreachable on port 22, the weak fallback preserved an old `status: "running"` entry in the dashboard.
- The dashboard continued to show "health score: 90" hours after the server became unreachable.
- A stronger fallback would have overwritten with `status: "unreachable"` and `health.score: 0`, giving immediate visibility of the outage.

## Related

- `cronjob-management` → SKILL.md → "Script Management" section — paramiko setup patterns
- `cronjob-management` → `references/memory-maintenance-cron-pattern.md` — broader cron job reliability patterns
- `multi-server-worker-farm` — SSH-based distributed job orchestration (complementary: that skill covers running jobs *on* remote servers; this reference covers fetching data *from* them)

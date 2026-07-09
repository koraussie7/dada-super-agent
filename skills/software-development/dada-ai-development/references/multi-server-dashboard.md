# Progress Dashboard Setup

Created 2026-05-14 for Liberty Reach project monitoring. Live at `https://privseai.com/dashboard/`.

## Directory
`/var/www/privseai/puter-apps/progress-dashboard/`

## Files

| File | Purpose |
|------|---------|
| `index.html` | Dashboard UI (Puter.js SDK compatible), 30s auto-refresh |
| `dashboard-data.sh` | Local data collector — gathers privseai stats + SSH to p2p |
| `remote_collect.sh` | Remote script piped via SSH to 185.55.240.110 |
| `data.json` | Live data file, rewritten every 5 minutes |
| `app.json` | Puter app manifest |
| `PLAN.md` | Copy of the multi-agent collaboration plan |

## Data Flow

```
cron (every 5min) 
  → dashboard-data.sh 
    → local: df, free, uptime, git status, flutter build info, systemctl
    → ssh pipe: remote_collect.sh → 185.55.240.110 → hostname, disk, mem, docker ps, nginx, ports
  → /teamchat/api/teamchat/data.json (static)
    → browser auto-refreshes every 30s via fetch()
```

## Multi-Server SSH Data Collection Pattern

The remote collector is a standalone bash script that outputs `KEY=VALUE` lines:

```bash
# remote_collect.sh (local file, piped through SSH)
echo "HOST=$(hostname)"
echo "DISK_PCT=$(df -h / | awk 'NR==2{print $5}' | tr -d '%')"
echo "MEM=$(free -m | awk 'NR==2{printf "%d_%dMB_%d%%", $3, $2, $3*100/$2}')"  # _ instead of / to avoid shell issues
echo "DOCKER=$(docker ps --format '{{.Names}}|{{.Status}}' | head -10 | tr '\n' ',' | sed 's/,$//')"
```

**Key insight:** The remote script outputs simple `KEY=VALUE` pairs (no quoting). The main script parses them with a `while IFS='=' read -r key value` loop + `case` statement rather than `eval`. This avoids shell injection from values containing `(`, `)`, `|`, `&`, etc.

**Mistakes made (learn from them):**
1. ❌ `eval "$P2P_DATA"` — fails on `P2P_MEM=4062/7937MB (51%)` (parentheses = subshell syntax error)
2. ❌ `ssh ... 'bash -s' <<< "$script_var"` — here-strings with heredoc-assigned vars have escaping issues
3. ❌ Temporary SCP + remote exec — timing bug if script is deleted before SCP
4. ✅ Final: standalone `remote_collect.sh` file → `ssh ... 'bash -s' < /path/to/remote_collect.sh`

## JSON Output Structure
```json
{
  "timestamp": "2026-05-14T17:31:22Z",
  "servers": {
    "privseai": { "hostname":"privseai", "ip":"185.55.243.225", "uptime":"...", "disk_used_pct":"68%", "disk_used":"78G", "disk_total":"116G", "mem_used_pct":"15", "load":"...", "caddy":"active", "openclaw":"running", "docker":"" },
    "p2p": { "hostname":"p2p", "ip":"185.55.240.110", "uptime":"...", "disk_used_pct":"63%", "disk_used":"73G", "disk_total":"117G", "mem":"4062/7937MB (51%)", "load":"...", "nginx":"active", "docker_containers":"container1|Up 3 hours,...", "ports":"..." }
  },
  "git": { "branch":"main", "last_commit":"...", "last_author":"...", "last_date":"2 days ago", "total_commits":"9", "uncommitted":"28" },
  "flutter": { "deployed":"true", "wasm_size":"2.4M", "build_date":"2026-05-14 15:02", "wasm_gzip":"902K" },
  "services": { "caddy":"active", "openclaw":"running", "docker":"0 running" },
  "plan": { "exists":true }
}
```

## Caddy Route
```caddy
handle_path /dashboard/* {
    root * /var/www/privseai/puter-apps/progress-dashboard
    file_server
}
```

## Cron
```bash
*/5 * * * * cd /root/DADA-AI && bash /var/www/privseai/puter-apps/progress-dashboard/dashboard-data.sh > /var/www/privseai/puter-apps/progress-dashboard/data.json 2>/dev/null
```

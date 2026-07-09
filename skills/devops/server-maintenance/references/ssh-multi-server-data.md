# SSH Multi-Server Data Collection Pattern

For collecting metrics from a remote server without leaving temp files. Used by the progress dashboard but applicable to any multi-server maintenance task.

## Recommended Approach

Create a **standalone remote collector script** on the local machine, then pipe it through SSH:

```bash
# Local file: /path/to/remote_collect.sh
cat > remote_collect.sh << 'SCRIPT'
#!/bin/bash
echo "HOST=$(hostname)"
echo "DISK_PCT=$(df -h / | awk 'NR==2{print $5}' | tr -d '%')"
echo "DISK_USED=$(df -h / | awk 'NR==2{print $3}')"
echo "MEM=$(free -m | awk 'NR==2{printf "%d_%dMB_%d%%", $3, $2, $3*100/$2}')"  # underscores not parentheses!
echo "UPTIME=$(uptime -p | sed 's/up //')"
echo "DOCKER=$(docker ps --format '{{.Names}}|{{.Status}}' | head -10 | tr '\n' ',' | sed 's/,$//')"
echo "NGINX=$(systemctl is-active nginx 2>/dev/null || echo inactive)"
SCRIPT

# Execute remotely (no scp needed):
sshpass -p 'password' ssh -o StrictHostKeyChecking=no root@REMOTE_IP 'bash -s' < remote_collect.sh
```

## Parsing the Output

Parse with `while read` + `case` (NOT `eval`):

```bash
while IFS='=' read -r key value; do
  case "$key" in
    HOST)    REMOTE_HOST="$value" ;;
    DISK)    REMOTE_DISK="$value" ;;
    MEM)     REMOTE_MEM="$value" ;;
    DOCKER)  REMOTE_DOCKER="$value" ;;
  esac
done <<< "$REMOTE_DATA"
```

## Common Pitfalls

1. **❌ `eval "$DATA"` fails on parentheses.** Values like `(51%)` or `(healthy)` cause syntax errors because bash interprets them as subshell syntax.
2. **❌ Heredocs inside heredocs** (`$(cat << 'INNER' ... INNER)`) for variable assignment → unpredictable escaping.
3. **❌ Temp SCP files** → timing bugs if the cleanup (`rm -f`) runs before SCP completes.
4. **✅ Pipe directly** — `ssh ... 'bash -s' < script.sh` is reliable and clean.

## Alternative (SSH Key)

```bash
ssh-keygen -t ed25519 -f ~/.ssh/remote_collect -N ""
ssh-copy-id -i ~/.ssh/remote_collect.pub root@REMOTE_IP
ssh -i ~/.ssh/remote_collect root@REMOTE_IP 'bash -s' < script.sh
```

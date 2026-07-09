# Disk Analysis Commands Reference

## Quick disk usage scan (timeout-safe)
```bash
# Major directories — each with timeout to prevent hanging
for path in /var/lib/docker /var/lib/containerd /home /opt /usr/local /var/log /tmp /root; do
  echo -n "$path: " && timeout 10 du -sh "$path" 2>/dev/null || echo "(timeout)"
done
```

## Docker storage breakdown
```bash
# Summary
docker system df

# Images with sizes
docker images

# Container real sizes
docker ps -a --size --format "table {{.Names}}\t{{.Size}}\t{{.Image}}"

# Container-internal disk view (same as host partition)
docker exec <container> df -h /
```

## Large file finder
```bash
# Files > 100MB
find / -type f -size +100M -exec ls -lh {} \; 2>/dev/null | sort -k5 -rh | head -30
```

## /opt subdirectory scan (no wildcard — slower)
```bash
ls /opt/ | while read d; do echo -n "/opt/$d: " && timeout 10 du -sh "/opt/$d" 2>/dev/null || echo "timeout"; done
```
Note: If there's a very large directory like `vespa`, it may still timeout.

## Network connectivity to another server
```bash
# Quick check
ping -c 2 -W 2 <ip_or_hostname>

# ARP table
ip neigh | grep <pattern>

# Resolve
grep <pattern> /etc/hosts

# Full SSH check (best before planning migration)
ssh -o StrictHostKeyChecking=no -o ConnectTimeout=5 root@<IP> "df -h /; free -h; uname -a"
```

## Verification Before Deletion
```bash
# 3-step check: processes → project references → git activity
ps aux | grep -i <tool-name>
grep -r "<tool-name>" /root/DADA-AI/ /home/*/ 2>/dev/null | head -10
cd /path/to/project && git log --oneline -5
```

## Docker prune limitation
```bash
# Before assuming prune will help:
docker ps                     # Any stopped containers? If all running → prune reclaims 0B
docker images | grep "<none>" # Any dangling images to clean?
```

## Typical large items found on this server (116G total, 90% full)
| Path | Size | Notes |
|------|------|-------|
| /var/lib/containerd | ~26G | Docker image layers cache (overlaps with docker storage) |
| /var/lib/docker | ~18G | Container writable layers + volumes |
| Marqo image | ~23G | Single largest Docker image |
| /home/OpenMythos | ~5.2G | venv + project files |
| /opt/android-sdk | ~4.9G | Android build tools (safe to delete if unused) |
| /usr/local | ~3.9G | System packages |
| /opt/flutter | ~3.1G | Flutter SDK |
| /home/hermes | ~3.7G | Agent workspace |
| /var/log | ~1.1G | System logs |

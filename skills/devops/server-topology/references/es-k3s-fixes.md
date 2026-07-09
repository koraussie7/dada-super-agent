# Elasticsearch & K3s Metrics-Server Recovery

Recovery techniques discovered during 110 server incident where ES consumed 233% CPU and k3s metrics-server was stuck 0/1 Ready.

## Elasticsearch Crash Loop (233% CPU)

### Symptom
- `mastodon-es-1` container consuming 200-270% CPU
- Container in restart loop (CrashLoopBackOff)
- `docker logs` shows `AccessDeniedException` related to `nodes/` directory
- Load average pegged at 7-8 on 4-core system

### Root Cause
ES runs as UID 1000 (elasticsearch user) inside the container. When the data directory bind mount (`/root/mastodon/es-data`) is owned by `root:root`, the elasticsearch user cannot create the `nodes/` subdirectory, causing an infinite permission-denied restart loop.

### Fix
```bash
docker stop mastodon-es-1
chown -R 1000:1000 /root/mastodon/es-data
docker start mastodon-es-1
```

After fix: ES CPU drops from 233% → 0.59%, cluster status becomes **green**.

### Diagnosis
```bash
# Check ES logs
docker logs mastodon-es-1 --tail 50
# Look for: AccessDeniedException, Permission denied

# Check data dir ownership
ls -la /root/mastodon/es-data/

# Check ES cluster health (once running)
curl -s http://localhost:9200/_cluster/health | python3 -m json.tool
```

### Prevention
- When setting up ES containers with bind mounts, ensure the host directory is owned by UID 1000
- Add `chown -R 1000:1000 /path/to/es-data` to the setup script
- Monitor ES CPU with `docker stats mastodon-es-1`

## K3s Metrics-Server Not Ready

### Symptom
- `kubectl get pods -n kube-system` shows `metrics-server-xxx` as **0/1 Ready**
- Multiple restarts (4+)
- Other k3s services (coredns, traefik, local-path) working fine

### Root Cause
When k3s is configured with `--bind-address=<internal-ip>` (e.g., Tailscale IP 100.116.169.93), the kubelet's InternalIP auto-detects as the public IP. The metrics-server tries to scrape kubelet at the public IP where nothing is listening.

From `kubectl describe pod metrics-server-xxx`:
```
Readiness probe failed: Get "https://185.55.240.110:10250/readyz": dial tcp 185.55.240.110:10250: connect: connection refused
```

### Fix

Add iptables DNAT rules to redirect the public IP:10250 to the internal IP:10250:

```bash
# Redirect public IP kubelet port to internal IP
iptables -t nat -A OUTPUT -d 185.55.240.110 -p tcp --dport 10250 -j DNAT --to-destination 100.116.169.93:10250
iptables -t nat -A POSTROUTING -d 100.116.169.93 -p tcp --dport 10250 -j MASQUERADE

# Persist rules
mkdir -p /etc/iptables
iptables-save > /etc/iptables/rules.v4

# Auto-restore on boot
cat > /etc/systemd/system/iptables-restore.service << 'EOF'
[Unit]
Description=Restore iptables rules
Before=network-pre.target

[Service]
Type=oneshot
ExecStart=/sbin/iptables-restore /etc/iptables/rules.v4
RemainAfterExit=yes

[Install]
WantedBy=multi-user.target
EOF

systemctl daemon-reload
systemctl enable iptables-restore.service
```

Additionally, add a cron for daily restore (in case rules get flushed):

```bash
(crontab -l 2>/dev/null | grep -v 'iptables-restore'
echo "0 6 * * * /sbin/iptables-restore < /etc/iptables/rules.v4") | crontab -
```

After fix: `kubectl get pods -n kube-system` shows **1/1 Ready**.

### Verify
```bash
# Check metrics-server logs
kubectl logs -n kube-system -l k8s-app=metrics-server --tail 20

# Check if kubelet is reachable
curl -sk https://100.116.169.93:10250/readyz

# Verify metrics API works
kubectl top nodes
```

### Prevention
- Set `--kubelet-arg=address=0.0.0.0` or bind to all interfaces during k3s install
- Use `--advertise-address=<public-ip>` instead of `--bind-address=<internal-ip>`
- Or accept that iptables DNAT rules are needed and include them in bootstrap

## Alternative: Fix During K3s Install

```bash
curl -sfL https://get.k3s.io | INSTALL_K3S_EXEC="server \
  --bind-address=0.0.0.0 \
  --advertise-address=<public-ip> \
  --node-ip=<public-ip>" sh -
```

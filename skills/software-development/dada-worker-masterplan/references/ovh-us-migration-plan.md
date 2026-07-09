# OVH US Region Migration Plan (225 Server)

## Current State (Pre-Migration)

| Item | Current (225) | Source |
|------|--------------|--------|
| **Provider** | VNPT Corp (Vietnam, Da Nang) | `ipinfo.io/185.55.243.225` |
| **IP** | 185.55.243.225 | — |
| **vCPU** | 4 | `nproc` |
| **RAM** | 16 GB | `free -h` |
| **System Disk** | 240 GB SSD (208 GB used — **90%** ⚠️) | `df -h /` |
| **Data Disk** | 1 TB HDD (197 GB used at `/mnt/storage`) | `du -sh /mnt/storage` |
| **Bandwidth** | VNPT international bottleneck | — |
| **Cost** | ~$30-50/mo (estimated) | — |

## OVH US VPS 2026 Plans

**Datacenters:** Vint Hill, VA / Beauharnois, CA — ~130-170ms latency to Korea.

| Plan | vCPU | RAM | NVMe | Bandwidth | **Price/mo** | Fits? |
|------|:----:|:---:|:----:|:---------:|:------------:|:-----:|
| VPS-1 | 4 | 8 GB | 75 GB | 400 Mbps | **$6.46** | ❌ disk too small |
| VPS-2 | 6 | 12 GB | 100 GB | 1 Gbps | **$9.99** | ❌ disk too small |
| VPS-3 | 8 | 24 GB | 200 GB | 1 Gbps | **$19.97** | ⚠️ 200 GB insufficient for full 405 GB data |
| VPS-4 | 8 | 32 GB | 300 GB | 1 Gbps | **$33.97** | ⚠️ still short |
| **VPS-5** | **16** | **64 GB** | **350 GB** | **2.5 Gbps** | **$57.97** | ✅ need data cleanup |
| **VPS-6** | **16** | **64 GB** | **640 GB** | **2.5 Gbps** | **$97.97** | ✅ full data fits |
| Advance-1 | Xeon 10c | 64 GB | 2×960 GB NVMe | 1 Gbps | **$134** | overkill |

## Migration Strategy

### Phase 1: Pre-migration (1-2 hours)
- Disk cleanup on 225: old logs, unused Docker images/volumes, stale dramas on 1TB HDD
- Order OVH US VPS (VPS-5 recommended: $57.97/mo — 350 GB NVMe)
- Install Ubuntu 24.04 LTS, basic security (SSH keys, fail2ban, UFW)
- Install Tailscale, add to tailnet

### Phase 2: Data Transfer (3-4 hours)
- `rsync -avz --progress /mnt/storage/ root@<OVH_IP>:/mnt/storage/`
- `rsync -avz --progress /var/www/ root@<OVH_IP>:/var/www/`
- `rsync -avz --progress /root/ root@<OVH_IP>:/root/` (excluding .hermes if not needed)
- Docker images: `docker save` + rsync + `docker load`
- PostgreSQL dump/restore
- Redis RDB copy

### Phase 3: Service Bring-up (1-2 hours)
- Install Docker + docker-compose plugin
- Copy Caddy config, start Caddy, TLS auto-provision
- Start all Docker containers
- PM2 process restore
- Verify all subdomains

### Phase 4: DNS Cutover (30 min)
- Lower TTL to 60s (3 days before)
- Change A records from 185.55.243.225 → new OVH US IP
- Cloudflare purge cache
- Monitor for 1 hour

### Phase 5: Decommission (after 2 weeks)
- Keep 225 running for 2 weeks as rollback target
- After verification, stop 225 or repurpose as backup/storage

## Transfer Time Estimates

| Data | Size | VPS-5 (2.5 Gbps) |
|------|:----:|:-----------------:|
| System (240 GB SSD) | ~180 GB | ~10 min |
| Data (1 TB HDD) | ~197 GB | ~11 min |
| Docker images | ~5 GB | <1 min |
| PostgreSQL dump | ~500 MB | <1 min |
| **Total** | **~382 GB** | **~20 min** |

Rsync does incremental sync, so subsequent transfers are faster.

## Key Risks

| Risk | Impact | Mitigation |
|------|--------|------------|
| US→Korea latency 150ms | Mastodon/app feel slow | Cloudflare CDN caching |
| Disk at 90% before migration | rsync fails | Pre-migration cleanup required |
| IP change | All IP-based configs break | DNS-based, Tailscale for backdoor |
| Service downtime | 30 min - 2 hours | Off-peak execution |

## Recommended Plan

- **Best value:** VPS-5 ($57.97) + clean 1TB HDD data (reduce 197 GB → 100 GB)
- **No-hassle:** VPS-6 ($97.97) — 640 GB fits everything
- **Budget:** VPS-3 ($19.97) + Backblaze B2 ($5/TB) — only core services on VPS, media offloaded

## Server Location Reference (Verified)

| Server | Public IP | Actual Location | Provider |
|--------|-----------|----------------|----------|
| 225 (privseai) | 185.55.243.225 | Da Nang, Vietnam | VNPT Corp (AS45899) |
| 110 (p2p) | 185.55.240.110 | Paris, France | Layer7 Networks (AS199912) |
| VPS3 (legacy) | 15.204.211.233 | OVH US | OVH US |

Previously documented as "OVH Germany" — this is incorrect. 225 is VNPT Vietnam, 110 is Layer7 Paris (not OVH).

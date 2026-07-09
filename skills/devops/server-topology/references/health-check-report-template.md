# Server Health Check Report Template

A structured template for comprehensive server health check reports.
Adapt section content as needed for the specific server being inspected.

## Example Report (110-server, 2026-06-20)

### 1. 기본 정보
| 항목 | 상태 |
|---|---|
| 호스트명 | p2p |
| OS | Ubuntu 22.04.5 LTS (Jammy) |
| 커널 | 5.15.0-179-generic x86_64 |
| 가동 시간 | 12일 ✅ |
| Load Average | 5.34 / 5.85 / 5.81 |
| 시간대 | Asia/Seoul (KST), NTP 동기화 ✅ |

### 2. CPU
- Intel Xeon Gold 6230 @ 2.10GHz — 4 vCPU
- Load: 5+ on 4 cores → slightly elevated

### 3. 메모리 & 스왑
- RAM: 15GB / 6.1GB used (41%) / 8.9GB Available ✅
- Swap: 2GB 중 583MB 사용 (29%) ✅

### 4. 디스크 🟡
- /dev/vda1: 117GB 중 80GB 사용 (69%)
- Inodes: 11% ✅
- Docker 이미지 38.81GB + Build Cache 10.65GB (100% reclaimable)
- /var/lib/docker + /var/lib/containerd = largest consumers

### 5. Docker
- 33 containers (31 running, 2 restarting loops-*)
- Images: 26, 38.81GB
- Build Cache: 10.65GB 🔸 prune 가능

### 6. Network
- eth0: 185.55.240.110
- Tailscale: 100.116.169.93
- UFW: active (80,443 open, Tailscale full access)
- fail2ban: sshd 감시 중
- Nginx reverse proxy: 15+ domains

### 7. Kubernetes 🟡
- k3s: stuck in "activating (start)" for 1 week+ 🔴
- API server at 100.116.169.93:6443 unreachable
- k8s pods still running via Docker (traefik, coredns, metrics-server)

### 8. SSL Certs ✅
- 15 Let's Encrypt certs, all valid
- 가장 임박: 3pl.kowinsblue.com (29일 후)

### 9. Services 🟡
- 5 failed services: certbot, k3s, rclone-webdav, mongod, sigma-bot
- rclone-loops.service: FUSE mount collision
- sigma-bot: missing venv

### 10. Errors
- sigma_global_bot venv 경로 없음
- rclone 마운트 충돌

### 11. Summary

| Category | Status |
|---|---|
| OS 안정성 | 🟢 12일 uptime |
| CPU 부하 | 🟡 5+ load / 4코어 |
| 메모리 | 🟢 8.9GB available |
| 디스크 | 🟡 69% — 10GB 캐시 정리가능 |
| Docker | 🟡 Loops 재시작 루프 |
| Kubernetes | 🔴 k3s 시작 실패 |
| 네트워크 | 🟢 UFW + fail2ban 정상 |
| SSL | 🟢 전부 유효 |
| 서비스 | 🟡 5개 실패 |

### 권장 액션
1. **Docker Build Cache 정리** → `docker builder prune -af` (+10.6GB)
2. **Loops 컨테이너** 재시작 루프 진단
3. **k3s** 재시작 또는 재설치
4. **certbot.service** 실패 원인 확인
5. **rclone-loops / rclone-webdav** 마운트 문제 정리
6. **sigma-bot** venv 복원 또는 비활성화

## Report Formatting Rules

1. **Emoji indicators** (🟢/🟡/🔴) on summary sections and table
2. **Korean language** when user initiated in Korean; English otherwise
3. **Structured by system layer** — basic → CPU → memory → disk → Docker → network → K8s → SSL → services → logs
4. **Action items ranked** by impact, not by effort
5. **Bullet lists over tables** when targeting Telegram (no pipe table support)
6. **Key numbers bolded** — focus attention on what matters (usage %, days remaining, sizes)

## Reference: Common Risk Thresholds

| Metric | 🟢 Green | 🟡 Yellow | 🔴 Red |
|--------|----------|-----------|--------|
| Disk usage | <70% | 70-90% | >90% |
| Memory usage | <50% | 50-80% | >80% |
| Swap usage | <10% | 10-50% | >50% |
| CPU load (per core) | <0.7 | 0.7-1.5 | >1.5 |
| Uptime | >1 day | 1-7 days | <1 day |
| SSL expiry | >60 days | 14-60 days | <14 days |
| Docker containers restarting | 0 | 1-2 | 3+ |
| Failed services | 0 | 1-3 | 4+ |
| NTP sync | synced | — | not synced |

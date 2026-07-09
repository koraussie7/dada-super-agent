#!/usr/bin/env bash
# ── DADA 디스크 캐시 정리 스크립트 ──
# Run weekly via cron: cronjob action=create script=disk-cleanup.sh no_agent=true schedule="0 3 * * 0" deliver=origin
set -e

echo "=== Disk Cleanup $(date -u +%Y-%m-%dT%H:%M:%SZ) ==="

# 1. Gradle 캐시 (빌드 캐시만, 설정은 유지)
if [ -d /root/.gradle/caches ]; then
  CACHE_SIZE=$(du -sh /root/.gradle/caches 2>/dev/null | cut -f1)
  rm -rf /root/.gradle/caches
  echo "Gradle cache: ${CACHE_SIZE} → freed"
fi

# 2. npm 캐시
npm cache clean --force 2>/dev/null && echo "npm cache: cleared" || true

# 3. yarn 캐시
yarn cache clean 2>/dev/null && echo "yarn cache: cleared" || true

# 4. pnpm 불필요 패키지 제거
pnpm store prune 2>/dev/null && echo "pnpm: pruned" || true

# 5. apt 패키지 캐시
apt-get clean -y 2>/dev/null && echo "apt cache: cleared" || true

# 6. journald 7일 이상 로그 삭제
journalctl --vacuum-time=7d 2>/dev/null && echo "journal: vacuumed (7d)" || true

# 7. Docker 빌드 캐시 (unused)
docker builder prune -a -f 2>/dev/null && echo "docker builder: pruned" || true

# 8. Docker 사용안하는 볼륨
docker volume prune -f 2>/dev/null && echo "docker volumes: pruned" || true

# 9. Docker 사용안하는 이미지 (dangling only — safe for automated runs)
docker image prune -f 2>/dev/null && echo "docker images: pruned" || true

# 결과
echo "=== Result ==="
df -h / | tail -1
echo "=== Done ==="

#!/bin/bash
# Post-disk-upgrade setup script
# Run this AFTER the 1TB SATA disk is attached and server is back up
# Usage: bash ~/.hermes/scripts/setup-new-disk.sh

set -e

echo "=============================="
echo "  새 디스크 셋업 스크립트"
echo "=============================="
echo ""

# 1. Detect new disk
echo "🔍 현재 디스크 상태:"
lsblk -o NAME,SIZE,TYPE,FSTYPE,MOUNTPOINT | grep -v loop
echo ""

# Find the new disk (biggest one that's not mounted)
NEW_DISK=""
for disk in $(lsblk -nd -o NAME 2>/dev/null | grep -v loop); do
  SIZE=$(lsblk -nd -o SIZE /dev/$disk 2>/dev/null | sed 's/G//')
  # Check if any partition is mounted
  MOUNTED=$(lsblk -n -o MOUNTPOINT /dev/$disk 2>/dev/null | grep -v "^$" | head -1)
  if [ -z "$MOUNTED" ] && [ "${SIZE%.*}" -ge 500 ]; then
    NEW_DISK="/dev/$disk"
    break
  fi
  # Also check partitions
  for part in $(lsblk -n -o NAME /dev/$disk 2>/dev/null | tail -n +2); do
    MOUNTED=$(lsblk -n -o MOUNTPOINT /dev/$part 2>/dev/null | grep -v "^$" | head -1)
    if [ -z "$MOUNTED" ]; then
      PART_SIZE=$(lsblk -nd -o SIZE /dev/$part 2>/dev/null | sed 's/G//')
      if [ "${PART_SIZE%.*}" -ge 500 ]; then
        NEW_DISK="/dev/$part"
        break 2
      fi
    fi
  done
done

if [ -z "$NEW_DISK" ]; then
  echo "❌ 새 디스크를 찾을 수 없습니다."
  echo "디스크가 아직 안 붙었거나, 이미 마운트되어 있을 수 있습니다."
  echo "직접 확인: lsblk"
  exit 1
fi

echo "✅ 새 디스크 발견: $NEW_DISK"
echo ""

# 2. Check if already formatted
FSTYPE=$(lsblk -nd -o FSTYPE $NEW_DISK 2>/dev/null)
if [ -z "$FSTYPE" ]; then
  echo "📀 파티션 생성 중..."
  echo -e "g\nn\n\n\n\nw" | fdisk $NEW_DISK 2>&1 | tail -3
  
  # Get the new partition
  PART="${NEW_DISK}1"
  if [ ! -b "$PART" ]; then
    PART="${NEW_DISK}p1"
  fi
  
  echo "📀 포맷 중 (ext4)..."
  mkfs.ext4 -F $PART 2>&1 | tail -3
  TARGET_DEVICE="$PART"
elif [ "$FSTYPE" == "ext4" ]; then
  echo "✅ 이미 ext4로 포맷됨"
  TARGET_DEVICE="$NEW_DISK"
else
  echo "⚠️ 기존 파일시스템: $FSTYPE"
  echo "포맷하지 않고 사용합니다."
  TARGET_DEVICE="$NEW_DISK"
fi

echo ""

# 3. Create mount point
echo "📁 마운트 포인트 생성 (/data)..."
mkdir -p /data

# 4. Mount
echo "🔗 마운트 중..."
mount $TARGET_DEVICE /data
echo "✅ 마운트 완료: $TARGET_DEVICE → /data"

# 5. Add to fstab
if ! grep -q "/data" /etc/fstab 2>/dev/null; then
  UUID=$(blkid -s UUID -o value $TARGET_DEVICE)
  echo "UUID=$UUID  /data  ext4  defaults,nofail  0  2" >> /etc/fstab
  echo "✅ /etc/fstab 등록 완료"
else
  echo "✅ /etc/fstab 이미 등록됨"
fi

echo ""

# 6. Create directory structure on new disk
echo "📂 디렉토리 구조 생성..."
mkdir -p /data/{cache,backups,logs,docker,projects,media,tmp}

# 7. Move big cache directories
echo ""
echo "============================================"
echo "  선택적 캐시 이전 (선택사항)"
echo "============================================"
echo ""
echo "이전 가능한 디렉토리:"
echo "  1) /root/.cache          → /data/cache/root-cache (심볼릭 링크)"
echo "  2) /root/.cache/uv       → /data/cache/uv (심볼릭 링크)"
echo "  3) /root/.npm            → /data/cache/npm (심볼릭 링크)"
echo "  4) Docker 저장소         → /data/docker (daemon.json 변경)"
echo "  5) /root/.hermes         → /data/hermes (심볼릭 링크)"
echo "  6) Hyperspace (8.2G)     → /data/hyperspace (심볼릭 링크)"
echo "  7) Gradle 캐시           → /data/cache/gradle (심볼릭 링크)"
echo "  8) 전부 다!"
echo ""
echo "실행 후 직접 선택: bash ~/.hermes/scripts/migrate-to-data.sh"
echo ""

# 8. Summary
echo "=============================="
echo "  셋업 완료!"
echo "=============================="
df -h /data
echo ""
echo "다음 단계: bash ~/.hermes/scripts/migrate-to-data.sh"

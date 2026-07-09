# Server Disk Cleanup — Quick Reference

Order by typical savings (largest first):

## 1. Gradle Old Versions
- `rm -rf ~/.gradle/caches/<major.minor>*`
- Check versions: `ls -d ~/.gradle/caches/[0-9]* | sort -V`
- Keep only the latest
- Typical savings: 3-8 GB

## 2. Docker (`docker system prune -a -f`)
- ⚠️ Check volumes first: `du -sh /var/lib/docker/volumes/*/_data/`
- Don't prune volumes without confirmation

## 3. UV Cache (`uv cache prune`)
- Removes stale duplicate Python venv archives
- 200+ archive versions common on Python-heavy dev servers
- Typical savings: 1-5 GB

## 4. Rust target (`rm -rf */target`)
- Find: `find /root -type d -name target -exec du -sh {} \; | sort -rh`

## 5. /tmp large files
- `ls -lhS /tmp/ | head -10`
- Common: `hsp-update-*`, `flutter.tar.xz`, `node-compile-cache`

## 6. Snap cache (`rm -rf /var/lib/snapd/cache/*`)
- Check: `snap list`, `du -sh /root/snap/`

## 7. Android SDK duplicate
- `flutter config --list | grep android-sdk`
- If `/opt/android-sdk` is active, delete `/root/android-sdk`

## 8. APT cache (`apt clean && apt autoremove -y`)

## 9. Pip cache (`pip cache purge`)

## 10. NPM cache (`npm cache clean --force`)

## 11. Flutter snap data (`rm -rf /root/snap/*`)
- Only if `which flutter` points to `/opt/flutter` not snap

## 12. AI model files (`/root/localai/models/`)
- ⚠️ Check if LocalAI is running first
- Remove individual .gguf files

## 13. Build artifacts (`flutter_app/build/`, `__pycache__/`)
## 14. Logs > 100MB (`find /var/log -size +100M`)
## 15. Journal logs (`journalctl --vacuum-time=3d`)

# Two Flutter Source Trees: DADA-AI vs liberty-reach

## Source Locations
| Source | Path | Has Git? | Role |
|--------|------|----------|------|
| DADA-AI | `/root/DADA-AI/flutter_app/lib/` | ✅ `koraussie7/DADA-AI` | Source of truth — all features |
| liberty-reach | `/root/liberty-reach/flutter_app/lib/` | ❌ | Build source for deployment |

## Deployment Flow
1. Features are coded in DADA-AI
2. `build_deploy.sh` extracts `flutter_web_design.tar.gz` → liberty-reach → builds
3. Output copied to Caddy root: `/var/www/privseai/build/web/`
4. Caddy reloaded

## When Copying Features DADA-AI → liberty-reach
- Check all import paths in copied files
- Add missing pubspec.yaml deps (e.g., `geolocator`)
- Add missing AppColors constants (e.g., `scaffoldBg`)
- Run `flutter pub get && flutter build web --release` to catch errors

## Bottom Nav Preference (Verified 2026-05-17)
DADA-AI style (6 tabs, DO NOT change without asking):
- 🏠 홈 | ▶️ Loops | 🏨 Hotels | 👥 연락처 | 🎁 Reward | ⚙️ 설정

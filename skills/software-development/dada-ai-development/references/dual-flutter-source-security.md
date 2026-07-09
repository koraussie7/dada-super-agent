# Dual Flutter Source + Git Security Cleanup

## Dual Flutter App Sources

The DADA-AI project has TWO Flutter app source trees:

| Location | Purpose | Nav Tabs |
|----------|---------|----------|
| `/root/DADA-AI/flutter_app/lib/` | Development source | 홈, Loops, Hotels, 연락처, Reward, 설정 |
| `/root/liberty-reach/flutter_app/lib/` | **Deployment source** (built by build_deploy.sh) | Home, Chat, Loops, Commerce, Hotel, Settings |

### Deployment Flow
1. `build_deploy.sh` extracts `flutter_web_design.tar.gz` → overwrites `/root/liberty-reach/flutter_app/lib/`
2. Builds from `/root/liberty-reach/flutter_app/`
3. Copies output to `/var/www/privseai/build/web/`
4. `caddy reload --config /etc/caddy/Caddyfile`

### Critical Rules
- **Edit liberty-reach, not DADA-AI** — changes to `/root/DADA-AI/flutter_app/lib/` are NOT reflected in builds
- **Check bottom_nav.dart before deploying** — the two trees have different nav tabs. If the user says "메뉴가 틀려", you used the wrong nav variant
- **DADA-AI main.dart** is simpler (no P2P/Chat/Loops). Liberty-reach main.dart has ALL services merged

## Git Security Cleanup

When .env files, .db files, venv/, or __pycache__ are tracked in git:

### Check what's exposed
```bash
# Find sensitive files in git
git ls-files .env* '*.db' '__pycache__/' 'server/venv/'
# Check contents of .env files (do they contain API keys?)
cat .env.local
```

### Cleanup Procedure
```bash
# 1. Update .gitignore first
echo ".env.local" >> .gitignore
echo ".env" >> .gitignore
echo "*.db" >> .gitignore
echo "*_backup.py" >> .gitignore
echo "*.old" >> .gitignore
echo "*.bak" >> .gitignore

# 2. Remove from tracking (keep local copies)
git rm --cached .env.local
git rm --cached *.db
git rm --cached -r server/venv/          # 100k+ files!
git rm --cached -r __pycache__/
git rm --cached Dockerfile.old Dockerfile.new web_server_backup.py

# 3. Delete physical backup files
rm -f Dockerfile.old Dockerfile.new web_server_backup.py

# 4. Commit & push
git add .gitignore
git commit -m "🔒 보안: .env/DB/venv/__pycache__ git 추적 제거"
git push origin main
```

### Key Checks
- `.env.local` had only config (ports), no API keys — but still needs removal
- `*.db` files (leaderboard.db, transactions.db, point_charges.db) — potential user data exposure
- `server/venv/` — 100K+ files, 300MB removed from git
- After cleanup, verify: `git ls-files .env* '*.db'` should return nothing

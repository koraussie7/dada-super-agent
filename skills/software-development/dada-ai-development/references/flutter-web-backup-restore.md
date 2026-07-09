# Flutter Web Backup & Selective Feature Migration (DADA-AI)

## Backup Directory Layout

All builds live under `/var/www/privseai/build/`:

| Directory | Description |
|-----------|-------------|
| `web` | Currently deployed build |
| `web_bak` | Oldest known-good backup (`26671bd` era, 51MB) |
| `web_bak_latest` | Previous deploy (auto-created on each new deploy) |
| `web_bak_<timestamp>` | Timestamped manual backup |
| `web_bak_marqo` | Named build variant |

**Restore any backup:** `cd /var/www/privseai/build && mv web web_tmp && cp -a <backup_name> web && rm -rf web_tmp`

## When the New Build Changes the UI

**Symptom:** `flutter analyze` passes (0 errors), build succeeds, but the app renders a completely different UI from what the user expects.

**Root cause:** A recent large commit overhauled the UI (e.g., `bdf6976` added 89 files, 15K+ lines — new nav, new tabs, AI voice button).

**Diagnosis:**
```bash
# Checks
git log --oneline -1
git diff HEAD~1..HEAD --stat | tail -3
grep '<title>' /var/www/privseai/build/web_bak/index.html
grep '<title>' /var/www/privseai/build/web/index.html
```

## Selective Feature Migration

When the user wants the OLD UI but needs specific features from the new code:

1. **Find the last good commit** — match backup creation date to git log:
   ```bash
   ls -la /var/www/privseai/build/web_bak/
   git log --format="%ai %s" -20
   ```

2. **Branch from the old commit:**
   ```bash
   git checkout <old-commit-hash> -b old-ui-with-feature
   ```

3. **Copy only desired feature files** from the new commit:
   ```bash
   git checkout <new-commit> -- \
     path/to/stt_service.dart \
     path/to/tts_service_web.dart \
     path/to/js_helpers.dart
   ```

4. **Handle class renames:** The new code may have renamed classes (e.g., `TTSService` → `TtsService`). Either:
   - Patch new files to keep the old class name (preferred — fewer changes)
   - Or update all screen references to the new name

5. **Add providers** to `main.dart`:
   ```dart
   ChangeNotifierProvider(create: (_) => SttService()..initialize()),
   ChangeNotifierProvider(create: (_) => TTSService()..initialize()),
   ```

6. **Add route** for settings screen:
   ```dart
   '/settings/voice': (_) => const TTSSettingsScreen(),
   ```

7. **Verify zero errors:** `flutter analyze | grep " error "`

## Commit History Reference

| Date | Commit | Description |
|------|--------|-------------|
| May 19 | `bdf6976` | Big UI overhaul (shopping mall, Hyperspace, ISEK, AGiXT, STT/TTS, new nav) |
| May 17 | `26671bd` | Last commit before UI overhaul (old UI working) |

Branches:
- **`main`** — all features, new UI
- **`old-ui-with-stt-tts`** — old UI + STT/TTS only (currently deployed as working fallback)

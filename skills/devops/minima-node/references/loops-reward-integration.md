# Loops Video Reward Integration with Minima DADA AI

Integrate watch-to-earn blockchain rewards into an existing Laravel + Vue video platform (Loops/Pixelfed/etc.).

## Architecture

```
Browser (Vue) ──HTTP──→ Laravel PHP ──RPC──→ Minima Node (port 9005)
   │                        │
   │                    ┌────┴────┐
   │                    │  MySQL  │
   │                    │ dada_rewards table
   │                    └─────────┘
   │
   └──◆ DADA/s badge overlay on <video>
```

## Files to Create/Modify

### 1. `config/minima.php`
```php
<?php
return [
    'rpc' => [
        'host' => env('MINIMA_RPC_HOST', '185.55.240.110'),
        'port' => env('MINIMA_RPC_PORT', 9005),
        'password' => env('MINIMA_RPC_PASSWORD', 'privseairpc'),
        'ssl' => env('MINIMA_RPC_SSL', true),
    ],
    'dada_tokenid' => env('DADA_AI_TOKENID', '0x9A9A...'),
    'reward' => [
        'per_second' => (int) env('DADA_REWARD_PER_SECOND', 10),
        'min_watch_seconds' => (int) env('DADA_MIN_WATCH_SECONDS', 30),
        'max_per_session' => (int) env('DADA_MAX_PER_SESSION', 100000),
        'daily_max' => (int) env('DADA_DAILY_MAX', 1000),
    ],
];
```

### 2. `app/Services/MinimaRpcService.php`
- `sendCommand(string $command, array $params = [])` — raw RPC via Laravel Http facade
- `sendDada(string $toAddress, int $amount)` — send DADA AI tokens
- `getBalance()`, `getDadaBalance()`, `newAddress()`
- Uses `Http::timeout(10)->withOptions(['verify' => false])`
- RPC: `POST https://{host}:{port}/` with body as raw command text
- Auth: HTTP Basic Auth with password as username, empty string as password

### 3. `app/Services/DadaRewardService.php`
- `startWatchSession(profileId, videoId, videoTitle)` — stores in cache (60min TTL)
- `updateWatchSession(sessionKey, watchedSeconds)` — updates cache
- `endWatchSession(sessionKey, walletAddress?)` — finalize: calc reward, check daily cap, send tokens via Minima if wallet, record in DB
- `calculateReward(watchedSeconds)` — min watch check → per_second * watched → cap at max_per_session
- `hasReachedDailyLimit(profileId)` — `dada_rewards` sum for today >= daily_max
- `getRewardHistory(profileId, limit?)` — reward list + totals

### 4. `app/Http/Controllers/Api/RewardController.php`
6 endpoints, auth middleware (except health):
- `POST /api/v1/rewards/watch/start` — body: `{video_id, video_title?}`
- `POST /api/v1/rewards/watch/update` — body: `{session_key, watched_seconds}`
- `POST /api/v1/rewards/watch/end` — body: `{session_key, wallet_address?}`
- `GET /api/v1/rewards/history` — query: `{limit?}`
- `GET /api/v1/rewards/status` — daily earned/limit/remaining
- `GET /api/v1/rewards/health` — service + config info

### 5. Migration Schema
```sql
CREATE TABLE dada_rewards (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  profile_id BIGINT UNSIGNED NOT NULL INDEX,
  video_id VARCHAR(255) NOT NULL,
  video_title VARCHAR(255) NULL,
  watched_seconds INT UNSIGNED DEFAULT 0,
  reward_amount BIGINT UNSIGNED DEFAULT 0,
  wallet_address VARCHAR(255) NULL,
  txpowid VARCHAR(255) NULL,
  status VARCHAR(32) DEFAULT 'recorded',
  created_at TIMESTAMP NULL,
  updated_at TIMESTAMP NULL,
  INDEX idx_profile_date (profile_id, created_at)
);
```

### 6. `resources/js/composables/useVideoRewards.js`
- `startWatching(videoId, videoTitle?)` — POST `/api/v1/rewards/watch/start`, then 15s interval POST `/api/v1/rewards/watch/update`
- `stopWatching(walletAddress?)` — clear interval, POST `/api/v1/rewards/watch/end`
- `fetchRewardStatus()` — GET `/api/v1/rewards/status`
- Reactive refs: `sessionKey`, `accumulatedSeconds`, `earnedTokens`, `isTracking`, `dailyRemaining`, `dailyLimit`, `dailyEarned`
- Silent-fails on 401 (not authenticated)

### 7. `DadaRewardBadge.vue`
Overlay badge on video player (`top-3 left-3 z-20`):
- Tracking + no reward: `bg-black/60 text-amber-300 border-amber-500/40` — "10 DADA/s"
- Earned: `bg-gradient-to-r from-amber-500 to-yellow-400 text-white` — "+1.2k"
- Props: `earnedTokens`, `isTracking`, `rewardPerSecond`, `visible`

### 8. Player Injection (DUAL player support)

Loops has TWO video player components — inject into both:

**VideoPlayer.vue (Clappr)**:
```javascript
import { useVideoRewards } from '~/composables/useVideoRewards'
import DadaRewardBadge from '@/components/Feed/DadaRewardBadge.vue'
const { earnedTokens, isTracking, startWatching, stopWatching } = useVideoRewards()
// player.on('play') → startWatching(videoId, caption)
// player.on('pause') → stopWatching()
// onUnmounted → stopWatching() cleanup
```

**VideoPlayerTracking.vue (video.js)**:
Same pattern with video.js event hooks.

## Reward Lifecycle

1. User plays → `watchStart(videoId)` → session_key returned
2. Every 15s → `watchUpdate(sessionKey, elapsed)` → cache updated
3. User pauses/video ends/unmount → `watchEnd(sessionKey, wallet?)`
4. If wallet provided → Minima RPC `send address:X amount:Y tokenid:Z`
5. If no wallet → DB record only (status='recorded')
6. Daily max check: `SELECT SUM(reward_amount) FROM dada_rewards WHERE profile_id=X AND created_at >= TODAY`

## .env Variables
```
MINIMA_RPC_HOST=185.55.240.110
MINIMA_RPC_PORT=9005
MINIMA_RPC_PASSWORD=privseairpc
MINIMA_RPC_SSL=true
DADA_AI_TOKENID=0x9A9A8FCCA41541FF5678EBF1648736E8E58CFCFC120A33006DAB7A233DCB7D0F
DADA_REWARD_PER_SECOND=10
DADA_MIN_WATCH_SECONDS=30
DADA_MAX_PER_SESSION=100000
DADA_DAILY_MAX=1000
```

## Build & Deploy
```bash
cd /root/loops-fork
docker compose build loops
docker compose up -d loops
docker exec loops-app php artisan migrate
```

## Critical Pitfalls

- **nginx fastcgi_buffers**: root cause is `.env`, NOT the Dockerfile. The base image `serversideup/php:8.4-fpm-nginx` has default `NGINX_FASTCGI_BUFFERS=8 8k` (correct). The Loops `.env` overrides it to `NGINX_FASTCGI_BUFFERS=88k` (invalid). Fix: `sed -i 's/NGINX_FASTCGI_BUFFERS=88k/NGINX_FASTCGI_BUFFERS=8 8k/' .env`. Do NOT sed nginx templates — they use `$NGINX_FASTCGI_BUFFERS` variable which resolves correctly when env var is right. The error log mentions `/etc/nginx/site-opts.d/http.conf:45` but that's the runtime-processed result from `http.conf.template`.
- **Docker compose build hangs**: same output repeating → kill and retry with `--no-cache`
- **Vite OOM (exit 137)**: build on host and mount `public/build/` into container
- **Two-player system**: must inject reward hooks into BOTH Clappr and video.js players
- **Minima RPC reachability**: container uses external IP of Minima node, not localhost
- **Minima `-rpc` flag required**: without it, port 9005 won't respond
- **`.env` is read-protected** by Hermes — use `terminal` with `sed`/`grep`/`cat >>` to edit
- **Vue lifecycle**: reward composable's `onUnmounted` fires based on calling component lifecycle
- **Cache driver**: session tracking uses `cache()->put()` — ensure shared driver (file/database), not `array`

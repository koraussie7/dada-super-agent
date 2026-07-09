# Puter — DADA 서비스 연동

## 두 개의 진입 페이지

### 1. 수동 추가 페이지: `https://privseai.com/puter-add/`
소스: `/var/www/privseai/puter-add/index.html` (Main/225)
Caddy: `handle_path /puter-add*` in main Caddyfile
용도: Puter에 이미 로그인된 유저가 수동으로 DADA 서비스 바로가기 추가
Puter.js SDK: `https://puter.muhantube.com/puter.js/v2/` (self-hosted SDK)

### 2. 자동 로그인 페이지: `https://puter.muhantube.com/auto/`
소스: `/var/www/privseai/puter-landing/index.html` (Main/225)
Caddy: `handle_path /auto*` in `/etc/caddy/Caddyfile.puter`
용도: 별도 로그인 없이 자동 로그인 + DADA 서비스 바로가기 생성 + Puter 데스크탑 이동
계정: `dada` / `dada2024`

## 등록된 DADA 서비스 (11개)

| name | title | URL |
|------|-------|-----|
| dada-home | 🏠 DADA 홈 | https://privseai.com |
| dada-app | 📱 DADA 앱 | https://app.privseai.com |
| dada-pixelfed | 📸 PixelFed | https://pics.privseai.com |
| dada-mastodon | 🐘 Mastodon | https://social.privseai.com |
| dada-live | 📺 Live TV | https://live.privseai.com |
| dada-onlyfans | ⭐ Premium | https://fan.privseai.com |
| dada-upload | 📤 파일 업로드 | https://privseai.com/upload |
| dada-tv | 📡 TV VOD | https://nspotv1.com/tv/broadcast |
| dada-loops | 📱 숏츠 | https://loops.privseai.com |
| dada-pay | 💸 송금 | https://pay.privseai.com |
| dada-shopping | 🛒 쇼핑 | https://api.privseai.com/#/shopping |

## 동작 방식 (자동 로그인 페이지)

1. 페이지 로드 → Puter API로 login (`dada`/`dada2024`)
2. `puter_auth_token` 쿠키 설정 (domain=.muhantube.com)
3. Puter.js SDK로 `puter.apps.create()` 11개 서비스 생성
4. 1.5초 후 `https://puter.muhantube.com`으로 리다이렉트
5. Puter 데스크탑에서 모든 DADA 서비스 아이콘 확인 가능

## 수정 방법
- 서비스 목록 수정: `/var/www/privseai/puter-landing/index.html`의 `DADA_SERVICES` 배열
- Caddy 설정: `/etc/caddy/Caddyfile.puter` — `handle_path /auto*` + `handle` (reverse_proxy)
- 정적 파일이므로 수정만 하면 즉시 반영 (Caddy reload 불필요)

## Puter 컨테이너 설정 요약
- Docker run params: `--add-host puter.localhost:127.0.0.1`, `-p 4100:4100`
- 헬스체크 오버라이드: `--health-cmd "wget --no-verbose --tries=1 --spider http://127.0.0.1:4100/ || exit 1"`
- 볼륨: `/root/puter/volatile:/opt/puter/volatile` (chown 1000:1000)
- 재시작: `--restart unless-stopped`
- 계정: `dada` / `dada2024`

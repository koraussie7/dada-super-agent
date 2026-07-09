---
name: device-guest-session
title: Device Guest Session
description: 브라우저 지문 기반 guest 세션 시스템 - device-id.js로 UUID 생성, cross-subdomain 쿠키, 기기 인증 페이지
---

# Device Guest Session

## 구성 요소
- device-id.js: /var/www/device-auth/ - 지문 UUID 생성, localStorage, .privseai.com 쿠키
- 인증 페이지: /var/www/device-auth/index.html
- Caddy: handle /device-id.js { root /var/www/device-auth; file_server }

## 서비스 적용
1. Caddy 블록에 /device-id.js 핸들 추가 (SPA는 route 블록 주의)
2. HTML 템플릿에 script src="/device-id.js" defer 삽입
3. Cookie domain=.privseai.com 으로 모든 서브도메인 공유

## 이미 적용된 서비스 (9개)
- privseai.com (Mastodon) - HAML application.html.haml
- social.privseai.com (Mastodon) - 동일 HAML
- app.privseai.com (Flutter) - Caddyfile.kbizhub + build/web/index.html
- auth.privseai.com (Authentik) - Caddy main block handle
- puter.muhantube.com (Puter) - Caddyfile.puter + puter-landing/index.html
- peertube.kbizhub.com (PeerTube) - Caddyfile.peertube handle
- muhantube.com (DM Dashboard) - Caddy main block handle
- universe.privseai.com (Universe) - index.html
- loops.privseai.com (Loops) - welcome.blade.php

## Caddy Notes
- SPA 서비스(app.privseai.com)는 Caddy directive order 문제: `route` block에서 `handle /device-id.js` 사용 불가. 대신 `handle /device-id.js { }`를 site-block level에 배치. route가 handle보다 먼저 평가되므로 SPA catch-all에 `not path /device-id.js` 조건 추가 필수.

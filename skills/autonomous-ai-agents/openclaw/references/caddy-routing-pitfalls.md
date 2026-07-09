# Caddy 라우팅 관련 참고 (OpenClaw + 서브앱)

## `handle_path` vs `handle` 차이

| 지시어 | 동작 | 예: `/teamchat/test` |
|--------|------|---------------------|
| `handle_path /teamchat/*` | prefix 매칭 + **prefix 제거 후** backend 전달 | backend는 `/test`만 받음 |
| `handle /teamchat/*` | prefix 매칭 + **prefix 유지** | backend는 `/teamchat/test` 받음 |

## 핵심: `handle_path`는 trailing slash 없는 경로를 매칭하지 않음

**문제:** `handle_path /teamchat/*`는 `/teamchat/test`는 매칭하지만 `/teamchat`(bare path)는 매칭 안 함 → 404

**해결:** bare path 리다이렉트 추가:
```caddy
redir /teamchat /teamchat/ 308
handle_path /teamchat/* {
    ...
}
```

이 패턴은 모든 `handle_path` 서브앱에 동일하게 적용됨: `/dashboard`, `/hermes`, `/nemu`, `/teamchat`, `/cs-dashboard` 등.

## 운영중인 Caddy 서브앱 라우트 (privseai.com)

```caddy
# 정적 파일 (Flutter Web SPA) — 최우선순위 아님
handle {
    file_server
}

# 서브앱들 — handle_path 사용 (prefix 제거됨)
handle_path /teamchat/*    → static files: /var/www/privseai/puter-apps/teamchat
handle_path /teamchat/api/* → reverse_proxy localhost:8765
handle_path /hermes/*      → static files: /var/www/privseai/puter-apps/hermes-terminal
handle_path /nemu/*        → static files: /var/www/privseai/puter-apps/nemu
handle_path /dashboard/*   → static files: /var/www/privseai/puter-apps/progress-dashboard
handle_path /cs-dashboard/* → static files: /var/www/privseai/puter-apps/cs-dashboard

# API 프록시
handle_path /api/*          → reverse_proxy localhost:8000 (Flutter API)
handle_path /loops/*        → reverse_proxy localhost:8000 (비디오 피드)
handle_path /home/*         → reverse_proxy localhost:8000 (홈 피드)
handle_path /ai/*           → reverse_proxy localhost:8000
handle_path /blockchain/*   → reverse_proxy localhost:8000
handle_path /health         → reverse_proxy localhost:8000

# 비디오 스트리밍
handle_path /videos/*       → file_server /root/youtube_shorts

# Flutter SPA fallback (마지막)
handle {
    @not_file { not file }
    rewrite @not_file /index.html
    file_server
}
```

## 중요 규칙
1. **API 리버스 프록시는 반드시 `handle` 사용** (`handle_path`는 prefix 제거하므로 API 라우트 깨짐) → 근데 위 설정에서는 `handle_path` 사용 중. API가 /teamchat/api/ 형태일 때는 괜찮음.
2. Caddyfile 수정 후 반드시 `caddy reload`
3. Cloudflare 사용 중이면 캐시 퍼지도 고려

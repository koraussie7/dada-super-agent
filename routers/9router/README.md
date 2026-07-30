# 9Router — UAE Integration Guide

## 개요
9Router는 40+ AI 프로바이더를 스마트 라우팅하는 모델 게이트웨이입니다.
UAE에서는 9Router를 **기본 AI 라우터**로 사용합니다.

## 설치

```bash
# 글로벌 설치
npm install -g 9router

# 실행
9router start --port 20128

# PM2 등록
pm2 start $(which 9router) --name 9router -- start --port 20128
```

## UAE 연동 설정

### 1. OpenCode Free Provider 추가

9Router Dashboard에서:
1. **Providers** → **Add Provider**
2. Provider: `opencode-free`
3. Auth: `none` (no auth 필요없음)
4. 저장

또는 API로 직접 추가:
```bash
curl -X POST http://localhost:20128/api/providers \
  -H "Content-Type: application/json" \
  -d '{
    "name": "opencode-free",
    "base_url": "https://api.opencode.ai/v1",
    "auth_type": "none"
  }'
```

### 2. UAE 라우팅 프리셋

9Router의 3단계 fallback을 UAE 목적에 맞게 설정:

```json
{
  "model": "gpt-4o-mini",
  "routing": {
    "tier1": { "provider": "claude-code-pro", "budget": "subscription" },
    "tier2": { "provider": "deepseek", "cost_limit": 0.001 },
    "tier3": { "provider": "opencode-free", "cost": 0 }
  }
}
```

### 3. RTK Token Saver

9Router의 RTK 기능으로 토큰 20-40% 절약:
```bash
9router config set rtk-saver true
9router config set rtk-compression high
```

## 명령어 모음

```bash
9router status                      # 상태 확인
9router providers list              # 프로바이더 목록
9router logs                        # 로그 보기
9router config set                  # 설정 변경
```

## 참고

- GitHub: https://github.com/decolua/9router
- UAE에서는 9Router가 Tier 0~2 커버

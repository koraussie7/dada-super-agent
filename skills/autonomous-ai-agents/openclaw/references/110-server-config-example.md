# 110서버 OpenClaw Gateway 설정 참고

## 서버 정보
- **호스트명**: p2p
- **IP**: `185.55.240.110` (110서버, Flutter 빌드 서버)
- **OS**: Ubuntu 22.04 LTS
- **Node.js**: v24.14.0 (`/opt/node-v24/bin/node`) — **일반 `/usr/bin/node` 아님 주의**
- **npm**: 11.9.0
- **OpenClaw**: v2026.5.18
- **UFW**: 18789/tcp allow (2026-05-19 추가)

## 실행 방식
PM2 없이 **직접 node 프로세스**로 실행:
```
nohup /opt/node-v24/bin/node /opt/node-v24/lib/node_modules/openclaw/dist/index.js gateway --port 18789 >> /root/openclaw-gateway.log 2>&1 &
```

## Gateway 설정 (`~/.openclaw/openclaw.json`)
```json
{
  "gateway": {
    "mode": "local",
    "port": 18789,
    "bind": "lan",
    "auth": {
      "mode": "token",
      "token": "9392e30431f66e813a08d97aa0901cc33b0a0f3d25b5108c728618bfd6ba6427"
    },
    "controlUi": {
      "allowInsecureAuth": true,
      "allowedOrigins": ["*"]
    },
    "trustedProxies": ["127.0.0.1", "::1"]
  },
  "models": {
    "providers": {
      "opencode": {
        "api": "openai-completions",
        "baseUrl": "http://185.55.240.110:18789",
        "apiKey": "9392e30431f66e813a08d97aa0901cc33b0a0f3d25b5108c728618bfd6ba6427",
        "models": [
          { "id": "opencode-default", "name": "OpenCode Default" }
        ]
      }
    }
  }
}
```

⚠️ **참고**: 위 `opencode` provider의 `baseUrl`이 gateway 자신(18789)을 가리키고 있습니다. OpenClaw Gateway는 OpenAI 호환 API 엔드포인트가 아니므로, 일반 HTTP 클라이언트가 `http://185.55.240.110:18789/v1/chat/completions`를 호출하면 **404**가 반환됩니다. 이 설정은 오직 OpenClaw 내부에서만 유효합니다.

## 바인딩 이슈
Gateway 바인드는 `"0.0.0.0"` 불가 → 반드시 `"lan"` 사용.
외부 접속 위해 UFW에서 18789/tcp allow 필요.

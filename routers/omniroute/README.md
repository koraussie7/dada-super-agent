# OmniRoute — UAE Integration Guide

## 개요
OmniRoute는 290+ 프로바이더, 500+ 모델을 자동 fallback하는 AI 게이트웨이입니다.
UAE에서는 OmniRoute를 **만능 Fallback 레이어**로 사용합니다.

## 설치

```bash
# npm global 설치
npm install -g omniroute

# PM2 등록
pm2 start $(which omniroute) --name omniroute -- start --port 20129
```

## UAE 연동 설정

### 1. Free Provider 설정

```bash
# 무료 프로바이더 필터
omniroute config set filter-providers free

# Caveman 압축 활성화 (토큰 95% 절약!)
omniroute config set compression 95

# OpenCode Free 연결
omniroute providers add opencode-free
```

### 2. Fallback 체인 구성

```json
{
  "fallback_chain": [
    "opencode-free",
    "ollama-local",
    "groq-free",
    "huggingface-free"
  ],
  "strategy": {
    "timeout": 30000,
    "retry": 2,
    "use_cache": true
  }
}
```

### 3. UAE 연동 API

OmniRoute는 UAE와 다음과 같이 연동됩니다:

```javascript
// uae/router.js
const omniroute = require('omniroute');

async function callOmniRoute(model, messages) {
  return await omniroute.chat({
    model: model || 'auto',
    messages: messages,
    fallback: true,
    compression: 95
  });
}
```

## 명령어 모음

```bash
omniroute status                   # 상태 확인
omniroute providers list           # 프로바이더 목록
omniroute models list              # 사용 가능한 모델
omniroute logs                     # 로그
omniroute config set <key> <val>   # 설정
```

## 참고

- GitHub: https://github.com/diegosouzapw/OmniRoute
- UAE에서는 OmniRoute가 마지막 Fallback 레이어 (Tier 3+)

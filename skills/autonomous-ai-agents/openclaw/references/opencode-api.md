# OpenCode API (zen/go) 참조

OpenCode의 AI 채팅 API는 `/zen/go/v1` 엔드포인트를 통해 OpenAI 호환 형식으로 제공됨.

## 기본 정보

| 항목 | 값 |
|------|-----|
| Base URL | `https://opencode.ai/zen/go/v1` |
| 채팅 완료 | `POST /chat/completions` |
| 모델 목록 | `GET /models` |
| 인증 | `Authorization: Bearer <API_KEY>` |
| Content-Type | `application/json` |

## 사용 가능한 모델 (2026-05 기준)

```
minimax-m2.7
minimax-m2.5
kimi-k2.6
kimi-k2.5
glm-5.1
glm-5
deepseek-v4-pro
deepseek-v4-flash
qwen3.6-plus
qwen3.5-plus
```

## OpenAI 호환 요청/응답

**요청:**
```json
{
  "model": "deepseek-v4-flash",
  "messages": [
    {"role": "system", "content": "You are a helpful assistant."},
    {"role": "user", "content": "Hello!"}
  ]
}
```

**응답:**
```json
{
  "id": "...",
  "object": "chat.completion",
  "model": "deepseek-v4-flash",
  "choices": [
    {
      "index": 0,
      "message": {
        "role": "assistant",
        "content": "Hello! How can I help?",
        "reasoning_content": "Thinking step by step..."
      }
    }
  ]
}
```

⚠️ **참고:** OpenCode는 응답에 `reasoning_content` 필드를 포함함 (CoT 추론 과정). 이는 표준 OpenAI 응답에 없는 추가 필드이므로, 응답 파싱 시 `message.content`만 읽고 `reasoning_content`는 무시해야 함.

## OpenClaw Provider 설정

```json
{
  "models": {
    "providers": {
      "opencode-go": {
        "api": "openai-completions",
        "baseUrl": "https://opencode.ai/zen/go/v1",
        "apiKey": "sk-...",
        "models": [
          {"id": "deepseek-v4-flash", "name": "DeepSeek V4 Flash"},
          {"id": "deepseek-v4-pro", "name": "DeepSeek V4 Pro"}
        ]
      }
    }
  }
}
```

## Python httpx 사용 예

```python
import httpx

async with httpx.AsyncClient(timeout=60) as client:
    resp = await client.post(
        "https://opencode.ai/zen/go/v1/chat/completions",
        headers={
            "Authorization": f"Bearer {API_KEY}",
            "Content-Type": "application/json"
        },
        json={
            "model": "deepseek-v4-flash",
            "messages": [
                {"role": "system", "content": "You are a helpful assistant."},
                {"role": "user", "content": user_msg}
            ]
        }
    )
    data = resp.json()
    reply = data["choices"][0]["message"]["content"]
```

## 주의사항

- `/zen/go/v1` 경로에서 `/go/`가 빠지면 `ModelError: Model xxx is not supported` 발생
- 올바른 URL: `https://opencode.ai/zen/go/v1/chat/completions`
- 틀린 URL: `https://opencode.ai/zen/v1/chat/completions` (❌ 401 ModelError)
- API 키가 만료되면 401 Unauthorized 응답

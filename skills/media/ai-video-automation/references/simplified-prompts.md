# Simplified Prompts for Resource-Constrained Free Models

Free models like `deepseek-v4-flash-free` have limited context windows and
can't process long multi-paragraph system prompts. These patterns were
discovered through iterative testing on Opencode's free tier.

## The Problem

A full prompt with system message + JSON template + examples can be 800-1200
tokens. Free models either return empty content (`finish_reason=length`
with `length=0`) or time out.

## The Fix

### 1. Remove System Messages

```python
# ❌ BAD: system + user messages (too long, free model returns empty)
payload = {
    "model": "deepseek-v4-flash-free",
    "messages": [
        {"role": "system", "content": "You are a YouTube Shorts script writer..."},
        {"role": "user", "content": long_prompt_with_json_template}
    ]
}

# ✅ GOOD: single user message
payload = {
    "model": "deepseek-v4-flash-free",
    "messages": [
        {"role": "user", "content": short_prompt}
    ]
}
```

### 2. Remove max_tokens

Setting max_tokens to 1000+ causes empty responses:

```python
# ❌ BAD: finish_reason=length with empty content
payload = {..., "max_tokens": 1000}

# ✅ GOOD: let the model decide
payload = {..., "temperature": 0.7}  # no max_tokens!
```

### 3. Shorten Prompt Drastically

Full vs simplified prompt (session-proven):

```python
# ✅ SIMPLIFIED (works with free models)
prompt = f"""Create a YouTube Shorts script in Korean.

Topic: {topic}
Duration: {duration} seconds

Return JSON only (no markdown):
{{"title":"...","script":"Korean narration text 80-100 chars","captions":[{{"start":0,"end":5,"text":"..."}},{{"start":5,"end":10,"text":"..."}},...],"hashtags":["#tag1","#tag2"]}}"""
```

### 4. Set Longer Timeouts

Free models are slow. Set both connect and read timeout:

```python
response = requests.post(url, headers=headers, json=payload,
    timeout=(15, 120))  # (connect, read) — read up to 120s
```

## Verification

Test with a minimal message first:

```python
r = requests.post(url, headers=headers, json={
    "model": "deepseek-v4-flash-free",
    "messages": [{"role": "user", "content": "Say hi"}]
}, timeout=(10, 60))

data = r.json()
content = data["choices"][0]["message"].get("content", "")
reason = data["choices"][0].get("finish_reason", "")
print(f"finish={reason} length={len(content)} content={content[:200]}")
```

Expected: `finish=stop length=30+ content='Hello!...'`

If `finish=length length=0`: too much prompt content or max_tokens too low.
If `finish=stop length=0`: API issue (try different model).

## Free Model Comparison (Opencode/zen/v1)

| Model | Speed | Reliability | Best For |
|-------|-------|-------------|----------|
| `deepseek-v4-flash-free` | Fast | High | Scenario generation, JSON output |
| `big-pickle` | Very slow | Medium | Only as fallback |

# Gemini AI Drama Analysis Reference

## API Setup

```bash
# 1. Get free API key
#    https://aistudio.google.com/apikey

# 2. Set environment variable
export GEMINI_API_KEY="AIzaSy..."
```

**Free tier limits**:
- 60 requests per minute
- 1,500 requests per day
- Models: `gemini-2.0-flash` (fastest, adequate)
- No credit card required for free tier (but billing must be enabled in GCP)

## API Endpoint

```
POST https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key=API_KEY
```

## Request Format (Multimodal)

```json
{
  "contents": [{
    "parts": [
      {"text": "Analyze these frames from a Korean drama..."},
      {"inline_data": {"mime_type": "image/jpeg", "data": "base64..."}},
      {"text": "Frame at 120s."}
    ]
  }],
  "generationConfig": {
    "temperature": 0.3,
    "maxOutputTokens": 1024,
    "response_mime_type": "application/json"
  }
}
```

## Prompt for Drama Analysis

```
You are a viral shorts editor. Analyze these frames from a Korean drama "{title}"
({duration}s total). Identify the {N} MOST engaging moments for YouTube Shorts.

For each, provide: exact start time, end time (~{SHOT_DURATION}s), and reason
(like "dramatic reveal", "emotional dialogue", "plot twist", "funny reaction").

Return ONLY: [{"start": float, "end": float, "reason": "..."}]
```

## Frame Sampling

```bash
ffmpeg -y -ss {ts} -i input.mp4 -vframes 1 -vf "scale=640:-2" -q:v 10 frame.jpg
```

- 640px width, 20 frames at regular intervals ≈ 1MB payload

## Error Handling

| Code | Meaning | Recovery |
|------|---------|----------|
| 429 | Quota exceeded ("quota exceeded for metric: ...free_tier_requests, limit: 0") | Retry after `retryDelay` or fall to Tier 2. Daily free limit is 1,500 req. If `limit: 0` is persistent, enable billing in GCP (no charge for free tier). |
| 429 | Prepayment credits depleted ("Your prepayment credits are depleted") | The project has billing enabled but prepaid credits exhausted. Top up or switch to a free-tier project. |
| 403 | Invalid key/billing | Enable billing in GCP Console or create new key |
| 404 | Wrong model name | Use `gemini-2.0-flash` (v1beta version) |

**"limit: 0" error**: Google Cloud project needs billing enabled (no charge for free tier). Without billing, the effective quota is literally 0 requests.

**API key format variants**:
- Free tier keys: `AIzaSy...` (standard Google API key format)
- Billed project keys: `AQ.Ab8RN6...` (Cloud Console key format)
- Both authenticate via: `https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key=KEY`
- Key format does NOT indicate quota status; test with a minimal text request first

## Implementation

Script: `/root/scripts/drama_ai_analyzer.py`

```bash
# Standalone test
python3 ~/scripts/drama_ai_analyzer.py drama.mp4 --title "드라마" --dry-run --shots 5

# With key
export GEMINI_API_KEY="AIza..."
python3 ~/scripts/drama_ai_analyzer.py drama.mp4 --title "드라마" --output segments.json
```

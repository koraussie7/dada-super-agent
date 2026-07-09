# Gemini Frame Analysis for Drama Segment Selection

## API Setup

**Endpoint**: `POST https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key={API_KEY}`

**API Key**: Free from https://aistudio.google.com/apikey
- Free tier: 60 requests/min, 1,500 requests/day per model
- No credit card required for free tier
- Key format: `AIzaSy...`

## Request Format

```json
{
  "contents": [{
    "parts": [
      {"text": "System prompt describing the task..."},
      {"inline_data": {"mime_type": "image/jpeg", "data": "base64_encoded_image"}},
      {"text": "Frame at 0s."},
      {"inline_data": {"mime_type": "image/jpeg", "data": "base64_encoded_image"}},
      {"text": "Frame at 36s."}
      // ... up to 20 frames
    ]
  }],
  "generationConfig": {
    "temperature": 0.3,
    "maxOutputTokens": 1024,
    "response_mime_type": "application/json"
  }
}
```

## Prompt Design

```
You are a viral shorts editor. Analyze these frames from a Korean drama
"{TITLE}" ({DURATION}s total).

For each frame, note the timestamp. Identify the {COUNT} MOST engaging
moments that would work as YouTube Shorts clips.

For each selection, provide:
1. The exact start time in seconds
2. The exact end time (each clip should be ~{SHOT_DURATION}s)
3. A brief reason why this moment is engaging

IMPORTANT: Select moments that are DISTRIBUTED across the video.

Return ONLY a JSON array:
[{"start": float, "end": float, "reason": "..."}, ...]
```

## Frame Extraction

Extract 20 keyframes at even intervals across video duration:

```bash
ffmpeg -y -ss {timestamp} -i {video} -vframes 1 -vf "scale=640:-2" -q:v 10 {output.jpg}
```

- 640px width (small enough for fast API calls, large enough for analysis)
- JPEG quality 10 (small file size)
- 20 frames per video (balance: enough for coverage, under API limits)
- Interval: `max(8, duration / 20)` seconds

## Response Parsing

Gemini returns JSON wrapped in various formats. Handle:

1. Pure JSON: `json.loads(response_text)`
2. Markdown-wrapped: `re.search(r'\[.*\]', text, re.DOTALL)`
3. Extra commentary before/after the array

Always validate segments:
- start < video_duration
- end > 0
- end - start > 0.5 (minimum meaningful clip)

## Rate Limit Handling

Error: `429 RESOURCE_EXHAUSTED`

Check the `quotaId` field to determine which limit was hit:

| quotaId | Limit | Action |
|---------|-------|--------|
| `GenerateRequestsPerMinutePerProjectPerModel-FreeTier` | 60/min | Wait 40-60s, retry |
| `GenerateRequestsPerDayPerProjectPerModel-FreeTier` | 1,500/day | Wait until UTC midnight |
| `generate_content_free_tier_input_token_count` | 1M tokens/min | |
| `generate_content_free_tier_requests, limit: 0` | 0 (billing not enabled) | Enable billing in GCP Console |

**When `limit: 0` and no retry delay**: This means the quota allocation is literally 0 for the free tier. This happens when the GCP project has no billing account linked. Fix:

1. Go to https://console.cloud.google.com/billing
2. Link a billing account (you still won't be charged for free tier usage)
3. Wait 5min for propagation

**Fallback**: When Gemini is unavailable, the pipeline silently falls back to time-based sampling (no API needed).

## Request Budget

20 frames × ~15KB each = ~300KB per request
At 60 req/min: ~18MB/min bandwidth
Typical response time: 1-3s

## Credits

- Video frame sampling technique
- Gemini multimodal API prompt engineering
- Fallback to deterministic time-based selection when API unavailable

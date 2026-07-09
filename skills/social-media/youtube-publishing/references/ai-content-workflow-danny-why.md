# Danny Why "Claude Code + YouTube = $62,000/Month" Workflow

**Reference video**: https://www.youtube.com/watch?v=WODnqHPLR38
**Analysis article**: https://www.stowelabs.dev/claude-code-youtube-62000-month-the-actual-workflow-7-prompts-wp-plugin/
**Published**: May 2026 | **Channel**: Danny Why | **Views**: 49,000 (24h)

## Overview

A proven six-step, 45-minute-per-video automation pipeline that uses Claude Code (AI agent) to create affiliate product review videos for YouTube, with WordPress blog post auto-publishing. The $62K/month claim is the channel's affiliate income, not a tool output promise.

This pattern is directly adaptable to the drama shorts pipeline: replace Amazon product research with USADISK drama downloads, and adapt the TTS + auto-caption + upload flow.

## Six-Step Pipeline (45 min/video)

```mermaid
flowchart LR
    A[Steal Trending Niche] --> B[Lock Affiliate Product]
    B --> C[AI Script Draft]
    C --> D[Free TTS Narration]
    D --> E[Scroll Capture + Captions]
    E --> F[WordPress Auto-Publish]
```

| Step | Duration | Tool | Output |
|------|----------|------|--------|
| 1. Steal trending niche | 5m | YouTube search | Product category + ASIN |
| 2. Lock one affiliate product | 5m | Amazon URL + Claude | JSON profile (pros/cons/FAQs) |
| 3. Draft script | 5m | Claude (Prompt 3) | 2-voice, 800 words, 14 scenes |
| 4. Free TTS | 3m | `edge-tts` | Two neural voice tracks |
| 5. Scroll capture + captions | 20m | Playwright + ffmpeg | Vertical 9:16 video with burn-in subs |
| 6. Publish | 7m | WordPress plugin | Video + post + schema |

## The 7 Claude Prompts

### 1 — Pick a Trending Niche
```
Find me 5 trending product niches on Amazon Best Sellers where items have:
- 4.4+ star ratings, 1000+ reviews, $20-$200 price, released last 6 months
Skip categories saturated with affiliate review sites (creatine, mattresses).
```

### 2 — Build Product Intelligence Profile
```
Research this Amazon product: <URL>
Extract into JSON: name, brand, vendor, price, rating, review_count,
7 pros from 5-star reviews, 7 cons from 1-2 star reviews,
5 buyer-intent FAQs, 5 competing products.
Be downside-honest. Don't invent stats.
```

### 3 — Write Two-Voice Review Script
```
5-minute review script. Dialogue between Riley (host, asks questions)
and Morgan (analyst, calls out downsides). 14 scenes, 800 words.
Cover: who it's for, #1 reason to buy, #1 reason to skip,
hidden cost, bottom-line verdict. Write like a friend.
```

### 4 — Generate SRT Captions
```
Convert script to SRT. Max 80 chars/cue, split at sentence breaks,
timestamps at ~3 words/second.
```

### 5 — Write WordPress Post Body
```
Self-contained HTML post with: FTC disclosure, affiliate CTA,
7 pro bullets, 7 cons, specs table, 5 FAQs (FAQPage schema), footer CTA.
Semantic HTML, no inline styles, no h1.
```

### 6 — Sanity-Check Affiliate Disclosure
```
Verify the post includes clear FTC disclosure at top and bottom.
```

### 7 — (Implicit) Upload/Publish
Handled by WordPress plugin or YouTube API.

## Key Technology Choices

### edge-tts (Not ElevenLabs)

[`edge-tts`](https://github.com/rany2/edge-tts) is a **free** Python CLI that uses Microsoft Edge's neural TTS API. No API key needed.

```bash
pip install edge-tts
edge-tts --voice ko-KR-SunHiNeural --text "안녕하세요" --write-media output.mp3
```

Key advantages over ElevenLabs ($5-22/month, $0.30/min):
- Completely free, no API key
- Neural voices (Korean, Japanese, English, etc.)
- Local execution, no network dependency after install
- Multiple voice options per language

Korean voices available: `ko-KR-SunHiNeural` (female), `ko-KR-InJoonNeural` (male), `ko-KR-HyunsuNeural` (male, younger)

### Playwright Scroll Capture

Instead of a video editor, the pipeline uses Playwright (browser automation) to:
1. Open a webpage with the script/scrolling content
2. Record the browser viewport at 1080×1920
3. Combine with TTS audio via ffmpeg

This eliminates the need for traditional video editing software.

### WordPress Custom Plugin

A custom plugin that takes a JSON payload and:
- Creates a WordPress post with full HTML body
- Embeds the YouTube video
- Adds FAQPage structured data (schema.org)
- Inserts affiliate disclosure banners
- Sets featured image from video thumbnail

Plugin is open-source (linked in the reference article).

## Adaptation Points for Drama Shorts Pipeline

| Danny Why Pattern | Drama Shorts Adaptation |
|-------------------|------------------------|
| Amazon product research | USADISK drama search (already automated) |
| 2-voice script (Claude) | Drama script via OpenCode LLM (Gemini had quota issues) |
| edge-tts narration | BGM overlay (already implemented —our approach) |
| Playwright scroll capture | FFmpeg audio-based scene detection (already implemented) |
| Auto-captions burn-in | FFmpeg drawtext overlays (already implemented) |
| WordPress auto-publish | YouTube API upload (OAuth setup in progress) |

## Anti-Patterns Observed

1. **$62K/month claim is marketing, not a guarantee** — The actual workflow generates reviews on a channel with existing traffic. New channels won't see this revenue.
2. **Claude Code costs money** — $20/month subscription + API usage. The user can substitute OpenCode (free) or DeepSeek.
3. **Product review niche is saturated** — The "steal trending niche" advice is sound but competition is fierce in high-value categories.
4. **45 min/video assumes no debugging** — First few videos on a new setup take 2-3x longer due to tool configuration.
5. **Affiliate disclosure is legally required** — FTC requires clear disclosure. Korean equivalent: 한국 공정거래위원회 고시. Without it, both YouTube and the FTC can penalize the channel.

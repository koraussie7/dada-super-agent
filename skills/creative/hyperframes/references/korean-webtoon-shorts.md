# Korean Webtoon-Style Animated Shorts — Production Recipe

## Overview

Create YouTube Shorts / TikTok-style vertical videos in the style of Korean webtoon animation channels (숏츠툰, 컬투컷툰/YOUTOO, 박태준만화회사). The recipe combines:

- **HyperFrames** — HTML/CSS/GSAP composition framework for video rendering
- **Supertonic 3** — Korean TTS (31 languages, 10 voices)
- **CSS-only character art** — no image generation needed
- **LLM (OpenCode / Hermes Gateway)** — script generation

## When to Use

- User wants a Korean webtoon-style animated YouTube Short
- User provides a YouTube Short link for recreation/remake
- User wants to turn a story/conversation into an animated short
- No image/video generation API available (use pure CSS characters)

## Example Channels (Reference Style)

| Channel | Style | Content |
|---------|-------|---------|
| 숏츠툰 | Clean webtoon line art, romance/drama | Listener stories, relationship comedy |
| YOUTOO (컬투컷툰) | Expressive caricatures, speech bubbles | Cultwo Show radio stories animated |
| 박태준만화회사 (PTJ) | Chibi/SD cute style, flat colors | Original comedy, Galaxy vs iPhone |

## Production Pipeline

### Step 1: Find Content

Get a transcript from a YouTube Short:
```bash
python3 <skill_dir>/scripts/fetch_transcript.py "https://youtube.com/shorts/VIDEO_ID" --language ko
```
Or generate an original script using an LLM.

### Step 2: Write Script

Create a structured scene breakdown. Each scene has:
- **Background setting** (lobby, elevator, bar, office, etc.)
- **Narration** — Korean text for TTS
- **Visual description** — character actions, reactions
- **Duration** — seconds per scene (match TTS audio length)

Format example:
```
TITLE: 엘리베이터 그녀
SCENE 1|아파트 로비|또 그녀로군. 벌써 7번째야.|남자가 엘리베이터 앞에 서 있음|4
SCENE 2|엘리베이터 내부|말을 걸어볼까... 근데 아무 말도 안 나와|둘이 좁은 공간에 서 있음|5
```

### Step 3: Generate TTS

Use **Supertonic 3** (installed globally or via `pip3 install supertonic`):

```bash
# Female voice (F1-F5) or Male voice (M1-M5)
supertonic tts '또 그녀로군. 벌써 7번째야.' -o assets/scene1.wav --lang ko --voice F1
supertonic tts '사실 나 매일 아침 7시에 일부러 여기 와.' -o assets/scene4.wav --lang ko --voice M1
```

The model autoloads on first run (~1.5s) then generates ~3s of audio in ~2s. Files are WAV format (no conversion needed).

**Voice guide:**
- F1-F5: Female (warm, bright, calm, professional, cheerful)
- M1-M5: Male (warm, deep, casual, confident, gentle)

### Step 4: Scaffold Project

```bash
cd /root
hyperframes init my-shorts --example blank
```

Set dimensions for 9:16 vertical shorts:
```html
<meta name="viewport" content="width=1080, height=1920" />
<!-- Root element: -->
<div id="root" data-width="1080" data-height="1920" data-duration="22">
```

### Step 5: Build CSS Characters

Create webtoon-style characters entirely with CSS (no images needed):

**Head:** `width: 140px; height: 140px; background: #f5d0a9; border-radius: 50%; border: 4px solid #333;`
**Hair:** Layered divs with `border-radius: 50%` for different hairstyles
**Body:** `width: 100px; height: 200px; border-radius: 15px; border: 4px solid #333;`
**Eyes:** Small circles inside head — `width: 16px; height: 20px; background: #333; border-radius: 50%;`
**Mouth:** CSS borders or background shapes for expressions (smile, open, surprise, laugh)
**Speech bubble:** `border-radius: 20px; border: 4px solid #333;` with `::after` triangle

**Expression variations (all CSS-only):**
```
Normal:   .eye { width: 16px; height: 20px; border-radius: 50%; }
Smile:    .eye-smile { width: 25px; height: 8px; border-radius: 4px; }
Shock:    .eye-shock { width: 30px; height: 35px; border-radius: 50%; }
Laugh:    .mouth-laugh { width: 50px; height: 25px; border-radius: 0 0 25px 25px; background: #333; }
Surprise: .mouth-surprise { width: 20px; height: 25px; background: #333; border-radius: 50%; }
```

### Step 6: Structure the Composition

Each scene is a `.clip` div with:
```html
<div id="scene1" class="clip scene" data-start="0" data-duration="5" data-track-index="1">
  <!-- Background, characters, speech bubbles -->
  <audio id="audio1" data-start="0.5" data-duration="3.2" data-track-index="2" src="assets/scene1.wav"></audio>
</div>
```

**Audio element requirements (CRITICAL):**
- Every `<audio>` element MUST have a **unique `id`** (e.g., `id="audio1"`, `id="audio2"`)
- Without `id`, the renderer produces **silent audio** — the linter errors with `media_missing_id`
- Same `id` on multiple audio elements is invalid HTML (only first element is discoverable)
- `data-start` and `data-duration` control when audio plays relative to composition start
- Audio files go in `assets/` directory

### Step 7: Animate with GSAP

Register the timeline:
```js
window.__timelines = window.__timelines || {};
const tl = gsap.timeline({ paused: true });
```

Animation patterns:
```
// Entrance: animate from invisible
tl.from("#element", { opacity: 0, y: 50, duration: 0.4 }, timelineStartTime);

// Pop-in effect (speech bubbles)
tl.to("#bubble", { opacity: 1, scale: 1, duration: 0.3, ease: "back.out(2)" }, 1.5);

// Shake effect (elevator shaking)
tl.to("#element", { rotation: 3, duration: 0.1, repeat: 5, yoyo: true }, 10);

// Floating hearts
tl.to("#heart", { opacity: 1, y: -30, duration: 0.5 }, 7);
```

**CRITICAL RULE:** If an element uses CSS `transform: translateX(-50%)` for centering, GSAP's `x`, `y`, or `rotation` animation will **overwrite the full CSS transform** and break centering. Fix:
- Remove `transform: translateX(-50%)` from CSS
- Use GSAP's `xPercent: -50` instead in the tween

### Step 8: Wire Transitions Between Scenes

Scenes must visually transition (no jump cuts). Since HyperFrames manages visibility via the `.clip` class, scenes auto-fade/crossfade when `data-start` aligns. For dramatic transitions:
- Use color-scheme changes (scene 1: warm lobby → scene 2: cool elevator interior)
- Animate entrance of new scene elements via GSAP
- The `.clip` class hides previous scenes automatically at their end

### Step 9: Validate

```bash
npm run check   # Runs: lint + validate + inspect
```

Fix all errors before rendering. Common issues:
- `media_missing_id` — audio needs unique `id`
- `gsap_css_transform_conflict` — remove CSS `transform`, use GSAP `xPercent`
- `gsap_animates_clip_element` — animate children, not the `.clip` element itself

### Step 10: Render

```bash
# Foreground (fast, but may timeout on long renders)
hyperframes render

# Background (recommended for 20s+ videos)
hyperframes render &
# Or use terminal(background=true, notify_on_complete=true)
```

Output: `renders/<project-name>_<timestamp>.mp4`

## Template: Scene Layout

```
┌──────────────────────┐
│   (Speaker tag)      │
│   ┌──────────────┐   │
│   │  Speech      │   │
│   │  Bubble      │   │
│   └──────┬───────┘   │
│          │            │
│   ┌──────┐ ┌──────┐  │
│   │Char A│ │Char B│  │
│   │  👩  │ │  👨  │  │
│   └──────┘ └──────┘  │
│                      │
│   [Caption Text]     │
└──────────────────────┘
```

## ⚠️ Quality Warning: CSS Characters Are Crude

This recipe's Step 5 (CSS character art) produces **primitive stick-figure characters** that many users find "조잡해" (too rough/unpolished). **Before building with CSS characters, check with the user first.** If they expect polished output comparable to 실제 숏츠툰 or YOUTOO animations, CSS characters will NOT meet their expectations.

**Better alternative for educational/info content:** Use the `references/glass-morphism-design.md` design system instead — gradient backgrounds, glass cards, emoji-only characters, and kinetic typography. This produces professional-looking video with no character art at all.

**When CSS characters ARE acceptable:**
- The user explicitly approves a "webtoon stick figure" style
- The content is quick-and-dirty prototyping (show concept, iterate on script)
- The humor comes from the crude style itself (intentionally "bad" art)

## ⏱️ Critical: Timing Sync Must Be Exact

The #1 cause of bad video is out-of-sync audio/video. **Do NOT guess TTS durations.**

Actual Supertonic 3 durations are MUCH longer than you'd assume:
| Text length | Assumed duration | Actual duration |
|-------------|-----------------|-----------------|
| 5-6 Korean words | 3-4s | 7-8s |
| 10-12 Korean words | 5-6s | 10-12s |
| Long sentence | 6-7s | 12-13s |

**Workflow:**
1. Generate all TTS files first (`supertonic tts 'text' -o assets/s01.wav --lang ko --voice F1`)
2. Measure each: `ffprobe -v error -show_entries format=duration -of default=nw=1:nk=1 assets/s01.wav`
3. Set scene `data-duration` = actual_seconds + 0.5s buffer
4. Set scene `data-start` cumulatively (scene 2 start = scene 1 start + scene 1 duration)
5. Set audio `data-duration` = actual_seconds (exact audio length)
6. Set root `data-duration` = sum of all scene durations
7. Update GSAP timeline times to match new scene boundaries

Formula: `data-start[N] = data-start[N-1] + data-duration[N-1]`

**Example fix from real session:**
```diff
- data-duration="32"          # Wrong: assumed 32s total
+ data-duration="53"          # Correct: actual audio sum = 51s + buffers

- data-duration="4.0"         # Wrong: assumed 4s for s01
+ data-duration="7.9"         # Correct: actual audio = 7.87s
```

## Tools Reference

| Tool | Purpose | Command |
|------|---------|---------|
| HyperFrames | HTML→MP4 renderer | `hyperframes` CLI |
| Supertonic 3 | Korean TTS (31 langs) | `supertonic tts` |
| Edge TTS | Vietnamese, Myanmar TTS | `edge-tts` |
| Hermes Gateway | LLM provider (local proxy) | port 8643, key `hermes-desktop-key` |

## Example Projects from Session

| Project | Story | Scenes | Duration | Size |
|---------|-------|--------|----------|------|
| `korean-webtoon-shorts/` | 엘리베이터 그녀 (elevator romance) | 5 | 22s | 930 KB |
| `youtoo-style-shorts/` | 예수님 사진 (Cultwo Show story) | 8 | 28s | 1.3 MB |
| `smalltalk-animation/` | 스몰토크 꿀팁 (YourCeline style) | 6 | 32s | — |

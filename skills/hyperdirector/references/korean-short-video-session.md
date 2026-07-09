# HyperFrames Korean Video Creation Session

Date: 2026-05-20
Project: Hermes Agent + HyperFrames 30s Korean Short

## What We Built
A 30-second vertical (1080×1920) Korean-language YouTube Shorts-style video about Hermes Agent + HyperFrames. Used the HyperDirector workflow with the `tiktok-vertical-kit` template (30s variant).

## Scene Structure
| Scene | Time | Content |
|---|---|---|
| scene_01 | 0s–4s | Hook: "무료 AI 비디오? 진짜?" |
| scene_02 | 4s–12s | Point 1: 로컬에서 무료 실행 |
| scene_03 | 12s–19s | Point 2: 비디오가 코드다 |
| scene_04 | 19s–26s | Point 3: 자동화 파이프라인 |
| scene_05 | 26s–30s | CTA: 지금 시작하세요 |

## Key Fix: Blank Screen Issue

### Root Cause
The first render produced a blank 39KB video. The cause was using CSS variable font names:
```css
/* BROKEN — produces blank video */
--font-headline: -apple-system, BlinkMacSystemFont, 'Noto Sans KR', sans-serif;
font-family: var(--font-headline);

/* WORKS — renders visible text */
font-family: 'Inter', 'Noto Sans KR', sans-serif;
```

### Debug Sequence
1. Initial render: 39.5 KB, all scenes black — [Compiler] said `No deterministic font mapping for: var(--font-headline)`
2. Second render: 466.9 KB, text visible — [Compiler] said `Fetched 77 font face(s) for "Inter" from Google Fonts`

### Render Stats
- Draft quality: 30fps, 900 frames, 1m 23s (v1) / 1m 04s (v2)
- Screenshot mode fallback active (`HeadlessExperimental.beginFrame` unavailable)
- Fonts fetched via Google Fonts CDN by the compiler

## Key Learnings
1. Always use explicit `font-family` strings — never CSS variable indirection
2. Font mapping is the #1 cause of blank renders; check the Compiler log for "No deterministic font mapping"
3. `npx hyperframes doctor` is useful but doesn't warn about font issues — manual compiler log inspection needed
4. Scene transitions with `slide_up` + GSAP `power3.out` work well in screenshot mode
5. `.clip` visibility is managed by the framework — never set `visibility` or `opacity` on clip elements via GSAP (causes lint errors)

## Audio Workflow (Korean TTS)
Built-in Kokoro TTS has no Korean voice. Workflow used:
1. Generate narration via Hermes `text_to_speech` tool (edge provider, Korean text)
2. Output is .ogg — convert to .wav with: `ffmpeg -i input.ogg -acodec pcm_s16le -ar 44100 output.wav`
3. Place .wav in `assets/` directory
4. Add `<audio>` element with `class="clip" data-start="0" data-duration="N"`
5. Lint will catch missing `data-start`/`data-duration`/`class="clip"` on audio

## Visual Improvements (v3)
After user feedback (blank bg, no audio), v3 added:
- Gradient backgrounds per scene (`bg-gradient-1` through `bg-gradient-5`)
- Floating particles (`.particle-sm`, `.particle-md`, `.particle-lg`)
- Glow orbs with `filter: blur(80px)` for atmospheric lighting
- Grid overlay (`background-image: linear-gradient(...)`)
- Glass-morphism cards with `backdrop-filter: blur(20px)`

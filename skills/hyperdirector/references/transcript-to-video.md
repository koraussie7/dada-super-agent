# Transcript → Short Video Pipeline

Combine `youtube-content` (transcript fetch) + `hyperdirector` (video generation) to create short-form videos from YouTube transcripts.

## Workflow

### Step 1: Fetch Transcript
```bash
# Using youtube-content skill script
python3 ~/.hermes/skills/media/youtube-content/scripts/fetch_transcript.py "URL" --text-only --timestamps
# Or for summary:
python3 ~/.hermes/skills/media/youtube-content/scripts/fetch_transcript.py "URL"
```

### Step 2: Create brief.json
- Extract key points from transcript
- Set `language` to match source (e.g. "ko-KR" for Korean)
- Choose template: `tiktok-vertical-kit` for shorts (9:16), `saas-demo-kit` for product (16:9)
- Duration: 30s (5 scenes) or 60s for more detail

### Step 3: Create storyboard.json + script.md
- 5 scenes: hook → point1 → point2 → point3 → cta
- For 30s: 4s + 8s + 7s + 7s + 4s = 30s
- For 60s: add context scene or split points into sub-scenes
- Script.md should contain full Korean narration per scene

### Step 4: Create DESIGN.md
- Base on template (e.g. `tiktok-vertical-kit/DESIGN.md`)
- Customize colors, font sizes for brand
- Document per-scene visual intent

### Step 5: Create index.html (HyperFrames composition)
Structure requirements:
```html
<div id="root" data-composition-id="<slug>" data-start="0" data-width="1080" data-height="1920">
  <div class="scene clip" id="scene_01" data-start="0" data-duration="4" data-track-index="0">
    <!-- content -->
  </div>
  <!-- more scenes -->
</div>
```

**CRITICAL RULES (lint will enforce these):**
1. Every scene div MUST have `class="scene clip"` — the `clip` class is required for the framework to manage visibility.
2. GSAP must NOT set `opacity` or `visibility` on clip elements directly — the framework manages these. Only animate child elements.
3. GSAP timeline must be `{ paused: true }` and registered on `window.__timelines`.
4. No `Math.random()`, `repeat: -1`, or `async` in timeline construction.
5. Timeline should extend to full duration: `tl.set({}, {}, TOTAL_DURATION)`.

### Step 6: QA Fix Loop
```bash
cd <project-dir>
npx hyperframes lint              # Fix errors: missing clip, visibility on clips
npx hyperframes validate          # Runtime check in headless Chrome
npx hyperframes inspect           # Layout audit (optional)
```

**Common lint errors and fixes:**
| Error | Fix |
|-------|-----|
| `timed_element_missing_clip_class` | Add `class="clip"` to scene div |
| `gsap_animates_clip_element` | Remove `tl.set()` calls for visibility/opacity on the clip div itself |
| No timestamps registered | Ensure `window.__timelines["<id>"] = tl` matches `data-composition-id` |

### Step 7: Render
```bash
# Draft for quick iteration
npx hyperframes render --quality draft --output output/<slug>/draft.mp4

# Final quality
npx hyperframes render --quality high --output output/<slug>/final.mp4
```

## Korean Short-Specific Tips
- Use `-apple-system`, `'Noto Sans KR'` font stack for Korean text
- Set `brief.language: "ko-KR"` 
- Korean caption font-size: 32px works well for 1080×1920
- Dark theme (`--color-primary: #0F172A`) with accent colors looks modern
- GSAP `power3.out` easing gives smooth professional feel
- Keep text short and punchy — max 2 lines per subtitle

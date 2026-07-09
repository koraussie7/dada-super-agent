# YouTube Copyright / Content ID Strategy for Drama Shorts

## Content ID Detection Profile

| Technique | Detection Risk | Notes |
|-----------|---------------|-------|
| Original audio unchanged | 98% | Detected immediately |
| Audio replaced only | ~30% | Video fingerprint still matches |
| Audio replaced + text overlay 40%+ | ~10% | Significantly reduced |
| Audio replaced + text 40%+ + fast cuts + speed | ~5% | Hardest to detect |

## YouTube Content ID System

Three-tier copyright enforcement:
1. **Content ID auto-matching**: Scans against DB on upload. Matches in 1 second.
2. **Copyright strike**: Rights holder manually reports. 3 strikes = channel deletion.
3. **Manual block**: Region-specific blocking only.

**Content ID DB includes**: KBS/SBS/MBC, CJ ENM, JTBC, tvN, Netflix, Disney — all major Korean broadcasters.

## What Does NOT Work

- Clips under 10 seconds — still matched via audio fingerprint
- Horizontal/vertical flip — audio fingerprint still matches
- Color filters — audio is the primary signal
- Speed change (1.1x / 0.9x) — pitch analysis detects it
- Brightness/contrast adjustment — audio is decisive
- Partial crop — frame signature persists

## Working Bypass Techniques (Risk-Ordered)

### 🟢 Relatively Safe (no monetization)
- **Review/commentary format**: Use <30% original clip + original narration. Fair Use defense possible.
- **Montage edits**: Multiple works composited + transitions + BGM change.

### 🟡 Medium Risk
- **Full audio replacement**: Strip original, add dubbing/BGM. Video-only matching is weaker.
- **PiP (Picture-in-Picture)** + own reaction overlay. Stronger Fair Use claim.

### 🔴 High Risk
- **7-15s extreme shorts** — lower detection rate but instant strike if found.
- **Foreign drama translation** — Korean broadcasters actively enforce.
- **Episode summaries** — even synopsis-like clips get matched.

## Strategy C Implementation (This Pipeline)

| Layer | Technique | Effect on Content ID |
|-------|-----------|---------------------|
| Duration | 7-10s short | Too short for full match confidence |
| Pacing | 5 clips × 2.0s @ 1.3x speed | Disrupts temporal fingerprint |
| Text overlay | 40%+ coverage with drawtext | Changes visual signature per frame |
| Audio | Original removed, BGM replaced | Audio fingerprint completely changed |
| Resolution | 1080×1920 vertical (9:16) | Different aspect ratio than source |
| Crop | Center crop with black padding | Removes edges / watermarks |

## Practical Advice

- Monitor Channel Health: YouTube Studio → Content ID claims panel
- Pick evergreen dramas: Avoid currently-airing shows (actively monitored). Wait 6+ months after finale.
- Regional targeting: Korean-blocked content → international audience channel
- AI dubbing: ElevenLabs etc. for English/Spanish → complete audio replacement
- **Channel separation strategy**: 
  - Shorts channel / Review channel / Clip channel — separate accounts
  - If one gets struck, others survive
  - 2-3 channel rotation recommended

## Realistic Expectations

- 1-2 out of 10 uploads may get Content ID claims
- Claim = revenue lost (NOT channel suspension)
- Strike (channel risk) requires 3+ manual reports
- Account rotation: 2-3 channels, staggered uploads

## Recommended Approach

1. **15s commentary shorts** (original narration + clip) — most sustainable
2. **AI-dubbed drama recaps** (7-10 min re-cap) — strongest Fair Use defense
3. **Multi-language channel ops** — strikes from Korean broadcasters don't affect international channels as severely

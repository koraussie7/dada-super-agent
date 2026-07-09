# Ranking Countdown Videos (Top N Lists)

Create animated ranking countdown videos showing items from #10 down to #1, each with an animated counter and progress bar. Common for "Top N Most Viewed", "Best of", "Most Popular" type content.

## Pattern Overview

A ranking countdown video typically has three acts:
1. **Intro** — Title card with glow/pulse animation
2. **Countdown** — Each rank shown sequentially (10 → 1), with code, title, animated view counter, and progress bar
3. **Outro** — Champion reveal with #1 and final stats

## Scene Structure

### Intro Scene
```python
class Intro(Scene):
    def construct(self):
        self.camera.background_color = BG
        
        # Glow pulse for visual interest
        glow = Circle(radius=2.5, color=PRIMARY, fill_opacity=0.08, stroke_width=0)
        self.add(glow)
        self.play(glow.animate.scale(1.8).set_opacity(0.02), run_time=2, rate_func=there_and_back)
        self.play(glow.animate.scale(1.3).set_opacity(0.06), run_time=1)
        
        # Title + subtitle
        t1 = Text("TOP 10", font_size=64, color=PRIMARY, weight=BOLD, font=MONO)
        t2 = Text("MOST VIEWED", font_size=36, color=SECONDARY, weight=BOLD, font=MONO)
        t2.next_to(t1, DOWN, buff=0.3)
        
        self.play(Write(t1), run_time=1.2)
        self.wait(0.2)
        self.play(Write(t2), run_time=0.8)
        self.wait(1.5)
        
        # Exit
        self.play(FadeOut(VGroup(t1, t2, glow), shift=UP), run_time=0.6)
```

### Countdown Scene (Single Rank Item)

Each rank item follows this layout:
```
┌──────┐  [CODE]             ← Rank badge (color by position)
│  #1  │  [Title...]         ← Title text (truncated at ~45 chars)
└──────┘  XX.X M Views      ← Animated counter (Decimal or ValueTracker)
          ████████▓░░░░░░    ← Progress bar (relative to max value)
```

```python
def show_rank(self, rank, rank_str, code, title, views_val):
    color = RANK_COLORS[rank - 1]
    
    # Rank badge (#1, #2, #3 = gold/silver/bronze, rest = theme color)
    rank_t = Text(f"  {rank_str}  ", font_size=36, weight=BOLD, font=MONO, color=BG)
    bg = Rectangle(width=rank_t.width + 0.3, height=rank_t.height + 0.2,
                   fill_color=color, fill_opacity=1, stroke_width=0)
    rank_t.move_to(bg.get_center())
    badge = VGroup(bg, rank_t).to_edge(LEFT, buff=0.3).shift(UP * 0.3)
    
    # Code text
    code_t = Text(code, font_size=22, weight=BOLD, font=MONO, color=color)
    code_t.next_to(badge, RIGHT, buff=0.4).shift(UP * 0.3)
    
    # Title (truncated to fit)
    t = title if len(title) <= 45 else title[:42] + "..."
    title_t = Text(t, font_size=16, font=MONO, color=LIGHT_GRAY)
    title_t.next_to(code_t, DOWN, buff=0.12, aligned_edge=LEFT)
    
    # Animated view counter (use ValueTracker + updater)
    counter_val = ValueTracker(0)
    counter_t = Text(f"{0:.1f}", font_size=26, weight=BOLD, font=MONO, color=ACCENT)
    counter_t.add_updater(lambda m: m.set_text(f"{counter_val.get_value():.1f}"))
    label_v = Text("M Views", font_size=18, font=MONO, color=ACCENT)
    view_group = VGroup(counter_t, label_v).arrange(RIGHT, buff=0.08)
    view_group.next_to(title_t, DOWN, buff=0.25, aligned_edge=LEFT)
    
    # Progress bar (relative to max value in dataset)
    bar = Rectangle(width=0, height=0.35,
                    fill_color=color, fill_opacity=0.6, stroke_width=0)
    bar.next_to(view_group, DOWN, buff=0.15, aligned_edge=LEFT)
    max_w = 7.5  # full bar width
    
    # Animate entry
    self.play(FadeIn(badge, scale=0.5, run_time=0.2), Write(code_t, run_time=0.3))
    self.wait(0.1)
    self.play(Write(title_t, run_time=0.3))
    self.wait(0.1)
    self.play(
        Write(label_v),
        counter_val.animate.set_value(views_val),       # animate counter
        bar.animate.set_width(max_w * views_val / MAX),  # animate bar
        run_time=1.2,
        rate_func=rate_functions.ease_out_cubic
    )
    self.wait(1.0)
    
    # Exit
    all_items = VGroup(badge, code_t, title_t, view_group, bar)
    self.play(FadeOut(all_items, shift=DOWN * 0.5), run_time=0.3)
```

### Outro Scene
```python
class Outro(Scene):
    def construct(self):
        self.camera.background_color = BG
        
        crown = Text("👑", font_size=72)
        crown.to_edge(UP, buff=0.8)
        
        t = Text("#1 MOST VIEWED", font_size=40, color=GOLD, weight=BOLD, font=MONO)
        t.next_to(crown, DOWN, buff=0.3)
        
        code = Text("FC2PPV-3175924", font_size=34, weight=BOLD, font=MONO, color=PRIMARY)
        code.next_to(t, DOWN, buff=0.4)
        
        views = Text("22.9 Million Views", font_size=28, color=ACCENT, font=MONO)
        views.next_to(code, DOWN, buff=0.3)
        
        sub = Text("The Second Gonzo In My Life", font_size=18, color=LIGHT_GRAY, font=MONO)
        sub.next_to(views, DOWN, buff=0.2)
        
        src = Text("data from javtiful.com", font_size=14, color=GRAY, font=MONO)
        src.to_edge(DOWN, buff=0.3)
        
        self.play(FadeIn(crown, scale=0.3), run_time=0.5)
        self.play(Write(t), run_time=0.8)
        self.play(Write(code), run_time=0.5)
        self.wait(0.2)
        self.play(Write(views), Write(sub), run_time=0.6)
        self.wait(1.0)
        self.play(FadeIn(src), run_time=0.5)
        self.wait(2.0)
        
        # Fade to black
        fade = Rectangle(width=16, height=9, fill_color=BG, fill_opacity=0, stroke_width=0)
        fade.set_z_index(100)
        self.add(fade)
        self.play(fade.animate.set_fill(opacity=1), run_time=1.5)
```

## Color Palette (Dark Theme)

```python
BG = "#0a0a1a"        # Very dark blue-black background
PINK = "#ff6b9d"      # Primary — hot pink for titles/code
PURPLE = "#c084fc"    # Secondary — purple for subtitles
CYAN = "#00f5d4"      # Accent — for animated counters
GOLD = "#ffd700"      # #1 rank
SILVER = "#c0c0c0"    # #2 rank
BRONZE = "#cd7f32"    # #3 rank
GRAY = "#666666"      # Source/footer text
LIGHT = "#aaaaaa"     # Title text
MONO = "Menlo"        # Monospace font for all text
```

Rank colors for positions 4-10 can cycle through the palette colors.

## Data Format

```python
# Each entry: (rank_badge, code, display_title, views_value)
TOP10 = [
    ("#1",  "fc2ppv-3175924", "FC2PPV-3175924 The Second Gonzo In My Life", 22.9),
    ("#2",  "mdsr-0006-2",    "MDSR-0006-2 Xiaofeng becomes a sex slave",   17.4),
    ...
]
MAX_VALUE = 22.9  # For bar scaling
```

## Rendering

```bash
# Single pass renders all scenes sequentially
manim -ql script.py Intro Countdown Outro   # Draft (480p, faster)
manim -qh script.py Intro Countdown Outro   # Production (1080p, slower)

# Stitch scenes
ffmpeg -y -f concat -safe 0 -i concat.txt -c copy final.mp4
# concat.txt:
#   file 'media/videos/script/480p15/Intro.mp4'
#   file 'media/videos/script/480p15/Countdown.mp4'
#   file 'media/videos/script/480p15/Outro.mp4'
```

## Performance

- Draft (`-ql`): ~30-60s per scene, good for iteration
- Production (`-qh`): ~2-5 min per scene, ~50s final video for Top 10
- 10-rank countdown + intro + outro ≈ 50-55 seconds final video

## Design Tips

1. **Animate items from last to first** (10 → 1) for the countdown feel
2. **Rank 1-3 use special colors** (gold, silver, bronze) — humans associate color with position
3. **Progress bars should be relative to MAX** value (not independent) — viewers compare visually
4. **Counter animation** uses `ease_out_cubic` — slows down near target, feels satisfying
5. **Each entry needs 1.5-2s dwell time** for the viewer to read before transitioning out
6. **Truncate titles at ~45 chars** — longer titles overflow the screen at 16px font
7. **Monospace font** (e.g., Menlo) for all text — avoids Pango kerning bugs at small sizes

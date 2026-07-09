# Data Ranking / Countdown Video Pattern

A reusable pattern for "Top N" ranking countdown videos with animated bars and counters.

## Scene Structure

```
[Intro] → [Countdown (items N → 1)] → [Outro]
```

## Key Techniques

### 1. Animated Counter with ValueTracker + Text

```python
counter = ValueTracker(0)
counter_text = Text("0.0", font_size=26, weight=BOLD, font=MONO, color=CYAN)
counter_text.add_updater(lambda m: m.set_text(f"{counter.get_value():.1f}"))

# Animate to target
self.play(counter.animate.set_value(22.9), run_time=1.5)
```

### 2. Animated Bar (Rectangle width animation)

```python
bar = Rectangle(width=0, height=0.35, fill_color=color, fill_opacity=0.6, stroke_width=0)
max_bar_width = 7.5  # max width on screen
max_value = 22.9     # the data's max for scaling

self.play(
    bar.animate.set_width(max_bar_width * item_value / max_value),
    run_time=1.2
)
```

### 3. Rank Badge (colored rect behind text)

```python
rank_text = Text("  #1  ", font_size=36, weight=BOLD, font=MONO, color=BG)
bg_rect = Rectangle(
    width=rank_text.width + 0.3,
    height=rank_text.height + 0.2,
    fill_color=GOLD, fill_opacity=1, stroke_width=0
)
rank_text.move_to(bg_rect.get_center())
rank_group = VGroup(bg_rect, rank_text)
```

### 4. Color per rank

```python
RANK_COLORS = [
    "#ffd700",  # #1 Gold
    "#c0c0c0",  # #2 Silver
    "#cd7f32",  # #3 Bronze
    "#ff6b9d",  # #4+ Pink
    "#c084fc",  # Purple
    "#00f5d4",  # Cyan
    "#ff6b9d",  # repeat...
]
color = RANK_COLORS[rank_index]
```

## Full Scene Template

```python
class CountdownScene(Scene):
    def construct(self):
        self.camera.background_color = "#0a0a1a"
        
        # Header
        hdr = Text("TOP 10 COUNTDOWN", font_size=32, color="#ff6b9d", 
                   weight=BOLD, font="Menlo")
        hdr.to_edge(UP, buff=0.3)
        self.play(Write(hdr), run_time=0.5)
        
        # Show items from last to first (countdown)
        data = [
            ("#1", "CODE-001", "Title", 22.9),
            ("#2", "CODE-002", "Title", 17.4),
            # ...
        ]
        for rank_str, code, title, views in reversed(data):
            self.show_item(rank_str, code, title, views)
        
        self.play(FadeOut(hdr), run_time=0.3)
    
    def show_item(self, rank_str, code, title, views_val):
        # ... item animation ...
        pass
```

## Stitching

```bash
ffmpeg -y -f concat -safe 0 -i /dev/stdin -c copy final.mp4 << 'EOF'
file 'media/videos/script/480p15/Intro.mp4'
file 'media/videos/script/480p15/Countdown.mp4'
file 'media/videos/script/480p15/Outro.mp4'
EOF
```

## Dark Neon Palette

| Role | Color | Hex |
|------|-------|-----|
| Background | Deep navy | `#0a0a1a` |
| Primary | Hot pink | `#ff6b9d` |
| Secondary | Purple | `#c084fc` |
| Accent | Cyan | `#00f5d4` |
| Gold | Gold | `#ffd700` |
| Text light | Light gray | `#aaaaaa` |
| Text muted | Gray | `#666666` |

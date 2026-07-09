# Embedded TikTok-Style Card Feed Pattern

## Implementation (DADA-AI Flutter App)

The `LoopsScreen` (`lib/screens/loops_screen.dart`) uses a **card-based ListView** with the full player UI **embedded inline** — no navigation to a separate screen. This is the user's preferred approach after rejecting both full-screen PageView and separate player navigation.

## Core Widget

| Widget | Role | Key Props |
|--------|------|-----------|
| `TikTokVideoPlayer` | Full player card inline in ListView | `videoUrl`, `title`, `uploader`, `loopVideo` |

## State Management Per Card

Each `TikTokVideoPlayer` is an independent `StatefulWidget`:

```dart
class _TikTokVideoPlayerState extends State<TikTokVideoPlayer> {
  VideoPlayerController? _videoController;
  ChewieController? _chewieController;
  bool _isLoading = true;
  bool _hasError = false;
  bool _isLiked = false;
  int _likeCount = 0;
  bool _isAnalyzing = false;
  final HybridAIService _ai = HybridAIService();
}
```

## Aspect Ratio

```dart
final cardHeight = screenWidth * 16 / 9;  // TikTok 9:16
```

## Layout Stack (bottom to top)

| Layer | Position | Content |
|-------|----------|---------|
| Video/Chewie | `Stack` base | `FittedBox(fit: BoxFit.cover)` + `GestureDetector` for play/pause |
| Bottom gradient | `Positioned(bottom:0, left:0, right:0)` | 200px fade to black |
| Right action buttons | `Positioned(right:12, bottom:height*0.28)` | Column: Like, Comment, AI, Share |
| Bottom info strip | `Positioned(left:16, right:80, bottom:16)` | Creator avatar+name, Title, Description, DADA Points, Views |

## Action Buttons

Each action button uses the `_ActionBtn` widget:

```dart
class _ActionBtn extends StatelessWidget {
  final IconData icon;
  final Color color;
  final String label;
  final VoidCallback? onTap;
  // Circular translucent bg (Colors.white.withValues(alpha: 0.15)) 
  // + text label below
}
```

## Inline Controls

| Button | Action | Behavior |
|--------|--------|----------|
| ❤️ Like | Toggle `_isLiked` | Updates count, red when liked |
| 💬 Comment | Placeholder | Opens comments (TBD) |
| 🤖 AI | `_analyzeWithAI()` | Calls `HybridAIService.process()`, shows result in BottomSheet |
| 📤 Share | Placeholder | Share action (TBD) |
| Tap video | `GestureDetector.onTap` | `play()` / `pause()` toggle |

## No Navigation

Key architectural difference from the old approach: **the card does NOT push a new route**. All controls are embedded. The `/loops/player` named route and `_onGenerateRoute` in `main.dart` have been removed.

```dart
// ❌ OLD: navigated to separate screen
Navigator.push(context, MaterialPageRoute(builder: (_) => LoopsPlayerScreen(...)));

// ✅ NEW: stay in place, play/pause on tap
GestureDetector(
  onTap: () {
    if (_videoController!.value.isPlaying) _videoController!.pause();
    else _videoController!.play();
  },
)
```

## LoopsPreviewBar Behavior

The `loops_preview_bar.dart` now also navigates directly to `LoopsScreen()` (the feed) instead of `/loops/player` route.

## Error State

When a video fails to load, show:
- `Icons.videocam_off` (size 48) in grey
- Title in bold white text
- No retry button (simpler than the full-screen player)

## Pitfalls

- ❌ Do NOT add `Navigator.push` to TikTokVideoPlayer — the user explicitly rejected separate screen navigation
- ❌ Do NOT revert to full-screen PageView — was explicitly rejected earlier
- ✅ `static const` vs `static final` — fallback data that uses constructors with runtime values needs `static final`, not `static const`
- ✅ Play/pause on tap, no showControls — keep Chewie `showControls: false`

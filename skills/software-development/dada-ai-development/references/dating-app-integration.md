# Dating App Integration (SparkMatch)

## Entry Point

**Home screen card** (NOT a bottom nav tab). A pink/purple gradient card with:
- Heart icon
- "SparkMatch" title
- Dynamic subtitle: "Find your perfect match ❤️" or "X matches · Y profiles left"
- Right-arrow chevron

See the "Feature Integration Principles" section in the main SKILL.md — this rule applies to ALL new features.

## Screen Architecture

```
HomeScreen card (tap)
  └── DiscoverScreen (Consumer<DatingService>)
       ├── isProfileSet=false → AuthScreen (name, photo, age)
       │    └── "Start Swiping" → setProfile() + Navigator.pop()
       └── isProfileSet=true → Swipe UI (PageView + ActionButtons)
            ├── AppBar toolbar: ❤️ → MatchesScreen (pushed)
            └── AppBar toolbar: 🔍 → ExploreScreen (pushed)
```

## Mock Data

DatingService auto-generates 10 mock users on construction:
- Names: Emma, Olivia, Ava, Sophia, Liam, Noah, Oliver, Elijah
- Photos: Unsplash placeholder URLs
- Interests: Art, Travel, Music, Tech, Nature, Cooking, Fitness, etc.
- Like → moves user to `_matches` list
- Dislike → removes user
- SuperLike → same as Like

## Key Files

| File | Location | Purpose |
|------|----------|---------|
| dating_service.dart | lib/services/ | UserProfile model + DatingService (ChangeNotifier) |
| discover_screen.dart | lib/screens/ | Auth gate + card swipe UI |
| matches_screen.dart | lib/screens/ | 2-column matched users grid |
| auth_screen.dart | lib/screens/ | Onboarding (photo, name, age) |
| explore_screen.dart | lib/screens/ | Full grid with distance/age/interest filters |
| bottom_nav.dart | lib/widgets/ | NOT modified — original 6 tabs preserved |

## Dependencies

- `font_awesome_flutter: ^10.7.0` — X, star, heart icons for action buttons
- `provider` — Already present, used for DatingService state

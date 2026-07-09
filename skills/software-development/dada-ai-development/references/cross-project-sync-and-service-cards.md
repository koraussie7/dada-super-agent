# Cross-Project Sync & Liberty Market Service Cards (2026-05-17)

## Twin Flutter Projects

| Directory | Role | Git? |
|-----------|------|------|
| `/root/DADA-AI/flutter_app/` | **Canonical source** — all .dart files live here, committed to git | ✅ `git@github.com:koraussie7/DADA-AI.git` |
| `/root/liberty-reach/flutter_app/` | **Build target** — extracted from `flutter_web_design.tar.gz`, built, deployed | ❌ No repo, ephemeral |

**Workflow:** Edit in DADA-AI → copy to liberty-reach → build → deploy.

## Liberty Market — 4 Service Cards on HomeScreen

Added 2026-05-17. Each is a gradient card (140px height, 24px radius) on the HomeScreen, below the SparkMatch dating card and above the Trending Loops section.

| Service | Route | Gradient | Tagline |
|---------|-------|----------|---------|
| Food Delivery 🍔 | `/food/request` | #6366F1 → #A855F7 | Name your price · Restaurants bid · Save money! |
| Taxi 🚗 | `/taxi/request` | #22C55E → #06B6D4 | Name your fare · Drivers bid · Save money! |
| Massage 💆 | `/massage/request` | #A855F7 → #EC4899 | Name your price · Therapists bid · Relax! |
| Hotel 🏨 | `/hotel/request` | #F59E0B → #EF4444 | Name your price · Hotels bid · Save big! |

### Files added/wired in main.dart
- Provider: `FoodDeliveryService` (with `loadMenu()`) + `TaxiService` + `MassageService`
- Named routes for `/food/request`, `/taxi/request`, `/massage/request`, `/hotel/request`
- Internal screens (`FoodBidScreen`, `FoodConfirmScreen`, etc.) use `Navigator.push()` with constructor params, NOT named routes

### Pitfall — AppColors.scaffoldBg
DADA-AI screen files reference `AppColors.scaffoldBg` but liberty-reach's `app_colors.dart` doesn't define it. If build fails with `Member not found: 'scaffoldBg'`, add:
```dart
static const Color scaffoldBg = Color(0xFF0F172A);
```
to `lib/core/design_system/app_colors.dart`.

### Pitfall — geolocator package
The `location_search_widget.dart` depends on `geolocator`. If liberty-reach's `pubspec.yaml` lacks it, add:
```yaml
geolocator: ^11.0.0
```

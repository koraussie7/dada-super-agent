# Adding a New Service Category to DADA App

The DADA Flutter app (`/root/DADA-AI/flutter_app/`) uses a consistent 7-file pattern when adding a new service category (e.g. OnlyFans, Food Delivery, Taxi, Massage, Hotel, SparkMatch).

## Pattern — 7 Files to Touch

```mermaid
flowchart LR
    A[services/xxx_service.dart] --> B[screens/xxx_screen.dart]
    C[main.dart Provider] --- A
    C[main.dart Route] --- B
    D[home_screen.dart Card] --> B
    E[animated_drawer.dart Item] --> B
```

### Step-by-Step

1. **Create service** `lib/services/xxx_service.dart`
   - Extends `ChangeNotifier`
   - Add to `MultiProvider` in `main.dart`:
     ```dart
     ChangeNotifierProvider(create: (_) => XxxService()),
     ```

2. **Create screen** `lib/screens/xxx_screen.dart`
   - Add route in `main.dart`:
     ```dart
     '/xxx': (_) => const XxxScreen(),
     ```

3. **Add home card** in `lib/screens/home_screen.dart`
   - Place between existing cards (after HotelCard, etc.)
   - Follow the exact `_ServiceCard` gradient pattern:
     ```dart
     // Gradient card template
     Container(
       height: 140,
       decoration: BoxDecoration(
         borderRadius: BorderRadius.circular(24),
         gradient: LinearGradient(
           colors: [Color(X), Color(Y)],  // brand colors
           begin: Alignment.topLeft,
           end: Alignment.bottomRight,
         ),
       ),
       child: Stack(children: [
         // Decorative circles
         Positioned(right: -20, top: -20, child: Container(width: 100, height: 100, ...)),
         Positioned(left: -10, bottom: -10, child: Container(width: 60, height: 60, ...)),
         // Content row: CircleAvatar icon + Text + Subtitle + Arrow
         Padding(padding: const EdgeInsets.all(20), child: Row(children: [
           Container(width: 56, height: 56, decoration: BoxDecoration(shape: BoxShape.circle, ...), child: Icon),
           SizedBox(width: 16),
           Expanded(child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
             Text('Service Name', style: TextStyle(fontSize: 22, fontWeight: FontWeight.bold, color: Colors.white)),
             Text('Subtitle...', style: TextStyle(fontSize: 14, color: Colors.white.withValues(alpha: 0.85))),
           ])),
           Icon(Icons.arrow_forward_ios, color: Colors.white.withValues(alpha: 0.7), size: 18),
         ])),
       ]),
     )
     ```
   - Add import and widget class at bottom of file

4. **Add drawer item** in `lib/widgets/animated_drawer.dart`
   - Add to `_DrawerItem` list in the appropriate category (services/hyperspace/more):
     ```dart
     _DrawerItem(
       label: 'Service Name',
       icon: Icons.xxx,
       routeName: '/xxx',
       category: DrawerCategory.services,
       accentColor: Color(0xFFXXXXXX),
     ),
     ```

5. **Register Provider** in `lib/main.dart` `MultiProvider` list

6. **Add Route** in `lib/main.dart` `routes:` map

7. **Import** all new files in `lib/main.dart`

## Existing Service Categories (reference)

| Card | Route | Colors | Icon |
|------|-------|--------|------|
| SparkMatch | `/discover` | `#D6336C` → `#6C63FF` | `favorite` |
| Food Delivery | `/food/request` | `#6366F1` → `#A855F7` | `delivery_dining` |
| Taxi | `/taxi/request` | `#22C55E` → `#06B6D4` | `directions_car` |
| Massage | `/massage/request` | `#A855F7` → `#EC4899` | `spa` |
| Hotel | `/hotel/request` | `#F59E0B` → `#EF4444` | `hotel` |
| OnlyFans | `/onlyfans` | `#8B5CF6` → `#F02C56` | `favorite` |

## Getters Convention

Home card widgets use `context.watch<XxxService>()` to reactively update subtitle text (e.g. showing logged-in state, match count, creator count). The `Provider` import at the top of `home_screen.dart` is already present.

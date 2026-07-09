# Guest Browsing + Modal Auth (Laravel + Vue SPA)

Enables guest (unauthenticated) browsing for most content, showing a login modal only when the user triggers an auth-required action (upload, dashboard, etc.). Pattern used by Loops to behave like "universe.privseai.com".

## Architecture

```
Guest visits /feed/for-you
  → Vue router: requiresAuth=false → component loads
  → Component calls GET /api/v1/feed/for-you
  → Laravel route: no auth middleware → FeedController::getForYouFeed()
  → Controller: $request->user() is null → returns public feed

Guest clicks "Upload" (or visits /studio/upload)
  → Vue router: requiresAuth=true, user not authenticated
  → authMiddleware() calls authStore.openAuthModal('login', '/studio/upload')
  → AuthModal.vue opens as overlay on current page
  → User logs in → authStore.authRedirect → window.location.href = '/studio/upload'
```

## Changes Required

### 1. Vue Router — Make Routes Public

In `resources/js/routes/index.js`, set `meta: { requiresAuth: false }` on routes that should be accessible without login:

```js
// Browsing routes — public
{ path: '/feed/for-you', ... meta: { requiresAuth: false } }
{ path: '/feed/following', ... meta: { requiresAuth: false } }
{ path: '/search', ... meta: { requiresAuth: false } }
{ path: '/sounds/:id', ... meta: { requiresAuth: false } }

// Upload/settings — still protected (will trigger modal)
{ path: '/studio/upload', ... meta: { requiresAuth: true } }
{ path: '/dashboard', ... meta: { requiresAuth: true } }
```

### 2. Auth Middleware — Show Modal Instead of Redirect

In `resources/js/middleware/auth.js`:

```js
import { useAuthStore } from '~/stores/auth'

export function authMiddleware(to, from, next) {
    const authStore = useAuthStore()
    if (to.meta.requiresAuth && !authStore.isAuthenticated) {
        // Open auth modal instead of redirecting to /login page
        authStore.openAuthModal('login', to.fullPath)
        next(false) // stay on current page
    } else if (to.meta.guestOnly && authStore.isAuthenticated) {
        next({ name: 'dashboard' })
    } else {
        next()
    }
}
```

### 3. Backend API Routes — Remove Auth Middleware

In `routes/api.php`, change middleware from `auth:web,api` to `throttle:api` (or remove entirely):

```php
// Before
Route::get('/v1/feed/for-you', [FeedController::class, 'getForYouFeed'])
    ->middleware('auth:web,api');

// After
Route::get('/v1/feed/for-you', [FeedController::class, 'getForYouFeed'])
    ->middleware('throttle:api');
```

### 4. Controllers — Handle Null $request->user()

Replace `$request->user()` calls with null-safe patterns:

```php
// Before (crashes for guests — null->cannot())
$user = $request->user();
if ($user->cannot('viewAny', [Video::class])) { ... }
$feed = FeedService::getVideoFeed($user->profile_id, ...);

// After (handles guests gracefully)
$user = $request->user();
if ($user) {
    // Authenticated user: personalized feed
    if ($user->cannot('viewAny', [Video::class])) { ... }
    $feed = FeedService::getVideoFeed($user->profile_id, ...);
} else {
    // Guest: public trending/recent feed
    $feed = Video::published()
        ->where('videos.visibility', 1)
        ->orderBy('videos.created_at', 'desc')
        ->cursorPaginate(5);
}
```

### 5. AuthModal Redirect After Login

The AuthModal component must handle `authStore.authRedirect` after successful login:

```js
// In AuthModal.vue (already exists in Clappr-based Laravel apps)
if (authStore.authRedirect) {
    window.location.href = authStore.authRedirect
}
```

The auth store must expose `openAuthModal(mode, authRedirect)`:

```js
openAuthModal(mode = 'login', authRedirect = null) {
    this.authModalMode = mode
    this.authModalOpen = true
    this.authRedirect = authRedirect
}
```

## Verification

```bash
# Test guest access to public routes
curl -s http://localhost:225/feed/for-you | grep -o 'app.url.*com'
curl -s http://localhost:225/api/v1/feed/for-you | head -1
# Should 200, not 401/403

# Test that protected routes trigger modal (not redirect)
curl -s -o /dev/null -w "%{http_code}" http://localhost:225/studio/upload
# Should 200 (SPA serves index.html, modal is triggered client-side)
```

## Routes That Stay Auth-Protected

Keep these as `requiresAuth: true`:
- `/studio/*` (upload, posts, playlists) — content creation
- `/dashboard/*` — user settings
- `/admin/*` — admin panel
- `/notifications` — personal data
- `/starter-kits/create`, `/my-kits`, `/joined-kits` — personal data

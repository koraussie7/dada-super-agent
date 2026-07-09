# React Native Web / Expo App Detection

## Use Case

When analyzing `app.{domain}` subdomains or any site that claims iOS + Android apps, detect whether they use React Native Web (Expo) — indicating a single codebase compiled to iOS, Android, and Web.

## Detection Pattern

Visit `app.{domain}` and check these DOM signals from browser_console:

```javascript
// Signal 1: React Native stylesheet system
const hasRNWStylesheet = !!document.querySelector('#react-native-stylesheet');

// Signal 2: Expo reset styles
const hasExpoReset = !!document.querySelector('#expo-reset');

// Signal 3: Auto-generated CSS classes (css-xxxxxxxx pattern)
const cssClasses = document.querySelectorAll('[class*="css-"]');
const rnwClassPattern = Array.from(cssClasses)
  .filter(el => /css-[a-z0-9]+/.test(el.className)).length;

// Signal 4: React Native stylesheet-group comments in style tags
const styles = Array.from(document.querySelectorAll('style'));
const hasRNStyleGroups = styles.some(s => 
  s.textContent?.includes('[stylesheet-group]'));

// Signal 5: Sonner toast notifications library
const hasSonner = !!document.querySelector('[data-sonner-toaster]');

// Signal 6: Custom font families (e.g., Assistant, custom loaded fonts)
const hasCustomFont = Array.from(document.styleSheets)
  .flatMap(s => Array.from(s.rules || s.cssRules || []))
  .some(r => r.cssText?.includes('@font-face'));
```

## Signal Table

| Signal | DOM Source | Indicates |
|--------|-----------|-----------|
| `#react-native-stylesheet` | Style tag | React Native Web CSS reset |
| `#expo-reset` | Style tag | Expo framework |
| `css-xxxxxx` classes | Style attributes | React Native Web auto-generated |
| `[stylesheet-group="N"]` | Style comments | RNW CSS grouping |
| `data-sonner-toaster` | DOM attribute | Sonner toast library (React) |
| `r-xxxxx` classes | Style attributes | React Native Web spacing/layout |

## Additional Probes

```javascript
// Check for React runtime
const hasReactRoot = !!document.getElementById('root');
const hasReact = !!window.__REACT_DEVTOOLS_GLOBAL_HOOK__;

// Check for Redux/state management
const hasRedux = !!window.__REDUX_DEVTOOLS_EXTENSION_COMPOSE__;

// Extract app version from meta/build tags
const manifest = document.querySelector('link[rel="manifest"]');
const manifestUrl = manifest?.href;

// Check for SPA routing
const routerData = document.querySelector('[data-rh="true"]');
```

## Example: springdevelopmentbank.com app subdomain

```
app.springdevelopmentbank.com
├── Framework: React Native Web (Expo)
├── Toast: Sonner (custom dark theme with #EC2C3C red)
├── Font: Assistant (custom @font-face)
├── Layout: Scrollbar-hidden, cursor-move, focus-visible:none
├── Favicons: SVG + PNG + ICO + Apple Touch
├── Manifest: /site.webmanifest
├── Build: Expo-managed (not bare React Native)
└── Origin trial: Google ThirdPartyStoragePartitioning
```

## When to Use

Apply when:
- User asks about a site that claims mobile apps
- The subdomain `app.{domain}` exists
- A SPA-like minimal DOM is found on the subdomain
- The homepage mentions "iOS App Store" + "Google Play"

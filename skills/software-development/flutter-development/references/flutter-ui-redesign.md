# Flutter UI Redesign — Reference

## Target Design Analysis Commands

### Extract CSS design tokens

```bash
# Download CSS files
curl -sL -A "Mozilla/5.0" "https://target-site.com/main.css" -o /tmp/design.css

# Extract non-Bootstrap custom class names
grep -oP '\\.[a-zA-Z][a-zA-Z0-9_-]*' /tmp/design.css | sort -u | head -200

# Extract hex color values
grep -oP '#[0-9a-fA-F]{6}' /tmp/design.css | sort -u | head -30

# Extract border-radius values
grep -oP 'border-radius[^;]+' /tmp/design.css | sort -u | head -20

# Extract font-family declarations
grep -oP 'font-family[^;]+' /tmp/design.css | sort -u
```

### Analyze SPA structure (React webpack)

```bash
# Download the webpack bootstrap JS
curl -sL "https://target-site.com/main-1.0.0.js" -o /tmp/main.js

# Extract chunk/page names from i.e(function) call in webpack
grep -oP '\\{[^}]+\\}' /tmp/main.js | grep -oP '"[a-zA-Z]+"' | sort -u

# Extract component/page CSS references
grep -oP '"Name"' /tmp/main.js | sort -u
```

### Get page screenshots for visual reference

If the site is an SPA (React/Vue/Angular) and browser_navigate times out:

1. Use curl with mobile user agent to download just the HTML shell
2. Download the JS chunks and extract page component list
3. Search for static images, favicon, logos at common paths
4. Google Image search for app screenshots by searching `site:target-site.com` or `targetsite app UI`

## Design Token Mapping Table

| CSS Concept | Flutter Equivalent |
|---|---|
| `#5D30A5` (hex) | `const Color(0xFF5D30A5)` |
| `box-shadow` | `BoxShadow(color: ..., blurRadius: ..., offset: ...)` |
| `border-radius: 12px` | `BorderRadius.circular(12)` |
| `.btn` with `background` | `ElevatedButton` with `style` |
| `font-family: Inter` | `fontFamily: 'Inter'` in ThemeData |
| `opacity: 0.5` | `withValues(alpha: 0.5)` |
| CSS Grid | `GridView` / `Wrap` / `Row` with `Expanded` |
| Media Queries | `LayoutBuilder` / `MediaQuery` |

## Common SPA Page Structures (Korean Fintech Apps)

Korean remittance/fintech apps (utransfer.com, etc.) commonly have these modules:

| Page/Chunk | Purpose |
|---|---|
| Login | Email/password auth |
| SignUp | Registration form |
| MainPage | Dashboard with balance |
| MobileVerification | SMS OTP verification |
| Exchange | Currency exchange rate & transaction |
| Account | Multi-currency account list |
| History | Transaction history |
| Notice | System notifications |
| Policy | Terms and conditions |
| About | App information |
| AlipayLandingPage | Alipay-specific transfer |

## Theme Migration Quick Reference

### Before → After color mapping (example: dark mint → purple light)

| Original | Replacement |
|---|---|
| `primaryAppColor = Color(0xFFB3E0B8)` | `Color(0xFF5D30A5)` |
| `scaffoldBackgroundColor = Color(0xFF141318)` | `Color(0xFFF5F6F9)` |
| `secondaryAppColor = Color(0xFF141318)` | `primaryAppColor` |
| `tertiaryAppColor = Color(0xFF8100D4)` | `tertiaryColor = Color(0xFF306393)` |
| `greyScale900 = Color(0xFF010E0E)` | `Color(0xFF141414)` |

### Widget restyling patterns

```dart
// Before (dark theme):
Container(
  decoration: BoxDecoration(
    borderRadius: BorderRadius.circular(heightValue20),
    color: primaryAppColor,
  ),
  child: Text("충전", style: TextStyle(color: secondaryAppColor, ...)),
)

// After (light theme):
Container(
  padding: EdgeInsets.all(value12),
  decoration: BoxDecoration(
    color: whiteColor,
    borderRadius: BorderRadius.circular(12),
    border: Border.all(color: dividerColor),
  ),
  child: Row(
    children: [
      Container(
        width: 40, height: 40,
        decoration: BoxDecoration(
          color: primaryAppColor.withValues(alpha: 0.1),
          borderRadius: BorderRadius.circular(12),
        ),
        child: Icon(iconData, color: primaryAppColor, size: 20),
      ),
      SizedBox(width: value12),
      Text("Label", style: TextStyle(fontWeight: FontWeight.w600, ...)),
    ],
  ),
)
```

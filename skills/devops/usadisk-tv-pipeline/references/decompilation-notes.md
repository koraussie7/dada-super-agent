# usadiskDownloaderV2.2.0.jar Decompilation Notes

Extracted 2026-05-26 from the JAR file uploaded by user.

## JAR Structure

- **Main Class**: `org.dmel01.VideoDownloaderWithGUI` (Java Swing GUI)
- **API Provider**: `org.dmel01.ApiUsaDiskContentProvider` — GraphQL API
- **Browser Fallback**: `org.dmel01.BrowserUsaDiskContentProvider` — Playwright + old.usadisk.com
- **Auth**: `org.dmel01.DailyMotionAuth`, `org.dmel01.PeerTubeAuth`

## Key Discovery: Browser Automation URLs

The JAR's browser fallback uses old.usadisk.com with Playwright:

| Purpose | URL Pattern |
|---------|-------------|
| Search | `https://old.usadisk.com/t_search.php?file_only=1&adult=1&s_mode=1&s_type=title&s_val={keyword}&s_select=fileshare&list_scale=200` |
| View | `https://old.usadisk.com/webDown/index.php?pg_mode=view&code={code}&idx={idx}` |
| File DL | `https://old.usadisk.com/webDown/file.php` |
| CDN DL | `https://{host}/file2.php?fileidx={idx}&code={code}&link_idx={link}&size={sz}&title={title}&clubid={clubid}` |
| Login | `https://tv.usadisk.com/` (form POST from old.usadisk.com sends to tv.usadisk.com) |

## Login Flow (old → new)

```
old.usadisk.com login form → loginSendit(f) → POST to https://tv.usadisk.com/
                                                       ↓
                                           Next.js app sets JWT cookie
                                                       ↓
                                     GraphQL API uses Authorization: Bearer {JWT}
```

## Browser Automation Login Steps (from BrowserAutomation.class)

1. Launch Chromium with Playwright
2. Navigate to old.usadisk.com
3. Check for `//a[contains(@href,'login/index.php?pg_mode=out')]` — already logged in?
4. If not: `fill()` user_id + password → `click()` `//a[contains(@href,'loginSendit')]`
5. `waitForTimeout()` → verify login success

## playwright imports (class file references)

- `com.microsoft.playwright.BrowserType$LaunchOptions`
- `com.microsoft.playwright.Browser`
- `com.microsoft.playwright.Page`
- `com.microsoft.playwright.BrowserContext`
- `com.microsoft.playwright.Locator`

## ConfigManager Categories

From `org.dmel01.ConfigManager`:
```java
"News 뉴스" -> "US_NS"  [360p, 450p, 720p, 1080p]
"Drama 드라마" -> "US_DR"  [360p, 450p, 720p, 1080p]
"Entertainment 예능" -> "US_SH"  [360p, 450p, 720p, 1080p]
"Current Events 시사 교양" -> "US_SI"  [360p, 450p, 720p, 1080p]
```

## Old API Token Format

```json
{
  "token": "5422e1012fc6be2570640a79e252841e",
  "memberId": "kooz"
}
```

## New API Token Format (JWT)

Base64-decoded JWT payload:
```json
{
  "id": "kooz",
  "email": "buldak747@gmail.com",
  "name": "Byan E",
  "nickname": "kooz1",
  "level": 19,
  "isAdult": 1,
  "provider": "local",
  "token": "428726da52f197e504ea6dd35efdfb22",
  "resolution": 720
}
```

## Custom Protocol

```
usadiskdown://?files[]={fileId}&type=download&from=new&title={title}
```

This is a custom URI scheme handled by the desktop client for deep-linking downloads.

## Key Build Details

- Compiled with Java 23 (class version 67.0)
- Uses OkHttp3, Gson, Playwright
- Electron desktop client (Chrome 108-based)
- Requires `DISPLAY` for GUI mode (headless will crash with HeadlessException)

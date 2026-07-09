# Dashboard Account Picker UI

The DM upload dashboard at `muhantube.com/upload` has a visual account picker that was refined through user feedback.

## Layout

Two-tier grid: available accounts (clickable, green progress bars) above a dashed divider, exhausted accounts (red, `⛔`, not clickable) below.

```
┌────────────────────────────────────────────────┐
│  📅 오늘의 업로드 계정 선택                      │
├────────────────────────────────────────────────┤
│  ┌─────────┐  ┌─────────┐  ┌─────────┐        │
│  │ ✅dm399 │  │ ✅dm082 │  │ ✅dm401 │        │
│  │ ████░░  │  │ ██░░░░  │  │ ░░░░░░  │        │
│  │ 3/35    │  │ 2/35    │  │ 0/35    │        │
│  └─────────┘  └─────────┘  └─────────┘        │
│  ─ ─ ─ ⛔ 한도 소진 계정 ─ ─ ─ ─ ─ ─ ─ ─ ─ ─  │
│  ┌─────────┐  ┌─────────┐                     │
│  │ ⛔dm450 │  │ ⛔dm449 │                     │
│  │ ██████  │  │ ██████  │                     │
│  │ 35/35   │  │ 35/35   │                     │
│  └─────────┘  └─────────┘                     │
└────────────────────────────────────────────────┘
```

## CSS Classes

- `.account-picker` — CSS Grid container (`grid-template-columns: repeat(auto-fill, minmax(180px, 1fr))`)
- `.account-pick` — Individual account card (dark bg, 2px border, 10px radius)
- `.account-pick.selected` — Green highlight border + glow when chosen
- `.account-pick.exhausted` — 50% opacity, red border, no cursor pointer
- `.pick-progress` — 4px height progress bar with colored fill (green/orange/red)

## JavaScript Functions

- `renderAccountPicker(accounts)` — Filters `accounts` into `avail` and `exhaust` arrays, renders each group separately
- `selectAccount(el, username)` — Removes `.selected` from all cards, adds it to clicked one, updates hidden `<select>` and header text
- Available accounts sort by first-available-first; first one auto-selected on page load
- Exhausted separator: `grid-column: 1/-1` full-width `<div>` with `border-top: 1px dashed #ff174444`

## Hidden Form Integration

The selected account syncs to a hidden `<select id="account">` that the upload form submits as `FormData('account')`. This maintains backward compatibility with the original dropdown-based upload flow.

## Key Detail from User Feedback

User explicitly requested available vs exhausted separation. Initial version showed all accounts mixed in a single grid. Splitting into two groups with visual separator was the fix.

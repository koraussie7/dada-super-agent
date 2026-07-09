# DM Batch Account Configuration & Management

When operating at scale (50+ DM accounts), config management across multiple scripts becomes critical. This reference documents the project structure and patterns used at `/root/ott-project/`.

## Project Structure

```
/root/ott-project/
├── app/
│   ├── config.py              # Central config: DM_CLIENT_ID/SECRET, DM_ACCOUNTS list
│   └── dailymotion.py         # Async httpx client with auto-account rotation
├── dm_autobot.py              # Re-upload bot: checks DM videos, re-uploads deleted ones
├── dm_auto_retry.py           # Rate-limit retry queue: polls until limit resets
├── data/
│   ├── dm_uploaded.json       # Track uploaded filenames + daily count
│   ├── dm_tracking.json       # Per-file DM_ID + account tracking
│   ├── dm_queue_state.json    # Auto-retry queue state
│   ├── pipeline225_state.json # USADISK download tracking (~479 files)
│   └── dm_signup_list.txt     # Generated signup guide for phone
├── pipeline225.py             # USADISK → download pipeline
└── venv/                      # Python virtualenv
```

## Account Config Storage — Three Files To Sync

### 1. `app/config.py` — `DM_ACCOUNTS` list (used by `app/dailymotion.py`)
```python
DM_ACCOUNTS = [
    {"username": "dm399@kbizhub.com", "password": "eric@0519", "channel_id": "x54xeas"},
    {"username": "dm082@kbizhub.com", "password": "eric@0519", "channel_id": "x54x790"},
    # new accounts...
]
```

### 2. `dm_autobot.py` — `DM_ACCOUNTS` dict list (legacy format with name + client_id/secret)
```python
DM_ACCOUNTS = [
    {"name": "dm399", "username": "dm399@kbizhub.com", "password": "eric@0519",
     "client_id": "b130f5908701ed71bf96", "client_secret": "a2dc857a67aa8e6c11cf1df2f013e55ade29bbf3", "channel_id": "x54xeas"},
    # ...
]
```
Same data, extra fields: `name` (short label), `client_id`, `client_secret` (duplicated per entry).

### 3. `dm_auto_retry.py` — `DM_CONFIG["accounts"]` list
```python
accounts = [
    {"username": "dm399@kbizhub.com", "password": "eric@0519", "channel": "tv"},
] + [{"username": f"dm{i}@ontvkorea.com", "password": "eric@0519", "channel": "tv"} for i in range(401, 451)]
```

## Batch Generation

Use Python one-liners/comprehensions instead of hand-writing 50 entries:

```python
# config.py format
for i in range(401, 451):
    print(f'    {{"username": "dm{i}@ontvkorea.com", "password": "eric@0519", "channel_id": ""}},')

# dm_autobot.py (compact one-liner)
for i in range(401, 451):
    print(f'    {{"name": "dm{i}", "username": "dm{i}@ontvkorea.com", ...}},')

# dm_auto_retry.py (list comprehension)
# accounts = [{"username": f"dm{i}@ontvkorea.com", ...} for i in range(401, 451)]
```

## Naming Convention

- **dm399, dm082** — original kbizhub.com accounts
- **dm401–dm450** — ontvkorea.com accounts (3-digit sequential)
- **Password**: `eric@0519` (uniform across all)
- **Domain**: `@ontvkorea.com` → Postfix virtual alias → `koraussie@gmail.com`

## Phone Signup (Turnstile Bypass)

Dailymotion uses Cloudflare Turnstile — automated signup via Playwright is blocked. Reliable approach:

1. Generate email list (e.g. `dm401–dm450@ontvkorea.com`)
2. User opens `https://www.dailymotion.com/signup` on phone
3. Enter: email, password, name, DOB
4. Submit → DM sends verification email to `@ontvkorea.com`
5. Postfix forwards to `koraussie@gmail.com`
6. User clicks verification link in Gmail
7. Wait 5–10 min → next account

## Upload Estimates

| Accounts | Daily uploads | 479 videos |
|:--------:|:-------------:|:----------:|
| 2 | 2–6 | 80–240 days |
| 10 | 10–30 | 16–48 days |
| 52 | 52–156 | 3–10 days |

## Rotation Logic (`app/dailymotion.py`)

- Account pool: `self.accounts` with `token`, `used_today`, `daily_limit=35`
- On `upload_video()` → uses `_current_account`
- On 403/`upload_limit_exceeded` → marks account exhausted, calls `switch_account()`
- `switch_account()` cycles through accounts with `used_today < daily_limit`
- All exhausted → `RuntimeError("All accounts exhausted")`

## Retry Queue (`dm_auto_retry.py`)

When ALL accounts are rate-limited:
- Polls every 10 min (exponential backoff 600s → 7200s max)
- First successful upload → queue cleared
- Single-threaded asyncio loop

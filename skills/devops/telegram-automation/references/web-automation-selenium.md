# Web Automation (Selenium + Telegram Web)

Selenium automation of Telegram Web A/K for upload, messaging, and channel management.

## Version Comparison: K vs A
| Aspect | Web K | Web A |
|--------|-------|-------|
| QR rendering | `<canvas>` element | `<svg>` with path elements |
| Phone form | Has explicit "Next" button | No Next button — submission via JS on blur |
| Phone input | Custom contenteditable | `#sign-in-phone-number` |
| Recommendation | Fallback if A blocked | Try A first |

## Login Flow (Phone Number)
1. Navigate to `https://web.telegram.org/a/`
2. Click "LOG IN BY PHONE NUMBER"
3. Set country code via `#sign-in-phone-code` input
4. Set phone via `#sign-in-phone-number` (use JS)
5. Submit phone — no "Next" button; JS triggers on blur/Enter

## Code Verification
```python
hidden_input = driver.find_element(By.CSS_SELECTOR, "input[autocomplete='one-time-code']")
driver.execute_script("arguments[0].focus(); arguments[0].click();", hidden_input)
hidden_input.send_keys(code)  # 5 digits as one string
```

## Upload Flow
1. Navigate to `https://web.telegram.org/k/#@channelname`
2. Wait for React rendering (8-10s)
3. Click compose area / attach button
4. `input[type='file']` → `send_keys(VIDEO_PATH)`
5. Wait for upload progress, click send button

## tdata Session Transfer (Fallback)
When phone is flood-blocked, transfer Telegram Desktop tdata folder from user's device.

## Pitfalls
- **Anti-phishing**: Telegram detects code shared via Telegram chat and blocks login
- **QR login preferred** — no code sharing, no anti-phishing block
- **Chrome profile staleness**: Always use fresh `--user-data-dir`
- **Session invalidation**: `.session` file may be 28KB yet invalid
- **SendCodeUnavailableError**: phone temporarily blocked; use QR/tdata method

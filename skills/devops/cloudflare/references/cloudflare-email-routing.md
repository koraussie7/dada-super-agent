# Cloudflare Email Routing Reference

## API Endpoints

| Operation | Method | URL | Notes |
|-----------|--------|-----|-------|
| Enable routing | POST | `/zones/{zone_id}/email/routing/enable` | Also configures MX records |
| Disable routing | POST | `/zones/{zone_id}/email/routing/disable` | Removes MX records |
| Get settings | GET | `/zones/{zone_id}/email/routing` | Check if enabled |
| List destinations | GET | `/accounts/{account_id}/email/routing/addresses` | Verified recipient addresses |
| Add destination | POST | `/accounts/{account_id}/email/routing/addresses` | Body: `{"email":"user@example.com"}` — sends verification |
| List rules | GET | `/zones/{zone_id}/email/routing/rules` | Forwarding rules |
| Create rule | POST | `/zones/{zone_id}/email/routing/rules` | See example below |

## Workflow Order (Critical — destination must be verified FIRST)

```
1. ENABLE routing
   ↓
2. ADD destination email → Cloudflare sends verification
   ↓
3. ⚠️ USER MUST CLICK verification link in inbox (Gmail/spam folder)
   ↓
4. LIST existing rules → find the auto-created disabled "drop" catch-all
   ↓
5. CREATE new catch-all forward rule (priority 1)
```

## ⚠️ Critical Pitfalls

### Wrong matcher type
The correct type for catch-all is `{"type": "all"}` — NOT `{"type": "email", "field": "to", ...}`. The latter returns: `"must be a supported matcher type"` (code 2007).

### Destination must be verified BEFORE rules can be created
Trying to create a forwarding rule before the destination is verified returns: `"Destination address is not verified"` (code 2054). The user MUST click the Cloudflare verification link sent to their inbox first.

### Verification email not received
**Symptom**: Email Routing is enabled, destination address added, but the verification email never arrives in the destination inbox.

**Troubleshooting steps**:
1. **Check spam/promotions folders** — Cloudflare verification emails often land in Gmail's Spam or Promotions tab. Search for `"Cloudflare"` and `"verify"` in Gmail.
2. **Resend from dashboard** — Cloudflare Dashboard → Email → Email Routing → click "Resend verification" on the destination address entry.
3. **Check destination email is correct** — A typo in the address (e.g., `@gmial.com` instead of `@gmail.com`) means the email was sent but to the wrong place. The API/Dashboard does NOT validate that the email domain exists.
4. **Wait up to 5 minutes** — Cloudflare Email Routing verification emails can be delayed by Gmail's filtering pipeline. If it doesn't arrive within 5 minutes, resend.
5. **Use a different destination** — As a fallback, add a different email address (e.g., a second Gmail account) and see if that one receives the verification email. This isolates whether the issue is with the specific destination or with Cloudflare's sending infrastructure.

**Persistence**: Users frequently report "No receive confirmation mail" even after following the standard workflow. If resending and spam-checking fails, the most reliable path is to guide the user step-by-step through the Dashboard (not API), watching screen feedback for errors.

### Default "drop" rule cannot be deleted or modified
After enabling routing, there's always an auto-created disabled catch-all rule with `action: "drop"`. Attempts to DELETE or PUT (update) it return: `"Invalid rule operation"` (code 2020). You must create a NEW rule alongside it (give it `priority: 1` to take precedence).

### Token permissions needed
The token must have at least `#zone:edit` and `#worker:edit` — Email Routing falls under Workers infrastructure. The default "Edit Cloudflare Workers" template suffices if "Email Routing:Edit" is not available separately.

## Complete API Example

```bash
# Variables
ZONE_ID="your-zone-id"
TOKEN="cfut_..."
ACCOUNT_ID=$(curl -s -H "Authorization: Bearer $TOKEN" \
  "https://api.cloudflare.com/client/v4/accounts" | \
  python3 -c "import sys,json; print(json.load(sys.stdin)['result'][0]['id'])")

# 1. Enable routing (auto-creates MX records + SPF + DKIM TXT)
curl -s -X POST \
  "https://api.cloudflare.com/client/v4/zones/$ZONE_ID/email/routing/enable" \
  -H "Authorization: Bearer $TOKEN"

# 2. Add destination address → user MUST verify via email link
curl -s -X POST \
  "https://api.cloudflare.com/client/v4/accounts/$ACCOUNT_ID/email/routing/addresses" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"email":"user@gmail.com"}'
# → status: "unverified". Verification email sent.

# 3. ⏳ User checks inbox → clicks verification link → status becomes "verified"
#    Can check status with: GET .../accounts/$ACCOUNT_ID/email/routing/addresses

# 4. Check existing rules (there's always a default disabled "drop" catch-all)
curl -s -X GET \
  "https://api.cloudflare.com/client/v4/zones/$ZONE_ID/email/routing/rules" \
  -H "Authorization: Bearer $TOKEN"

# 5. Create catch-all forward rule (use type: "all" — NOT "email"/"literal")
curl -s -X POST \
  "https://api.cloudflare.com/client/v4/zones/$ZONE_ID/email/routing/rules" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "enabled": true,
    "name": "catch-all to inbox",
    "matchers": [
      {"type": "all"}
    ],
    "actions": [
      {"type": "forward", "value": ["user@gmail.com"]]
    ],
    "priority": 1
  }'

# ⚠️ WRONG — these matcher types will FAIL with code 2007:
#   {"type": "email", "field": "to", "values": ["*@domain.com"]}
#   {"type": "literal", "field": "to", "values": ["user@domain.com"]}
# Cloudflare Email Routing only supports {"type": "all"} matchers via API.
# For per-address routing, configure in the Cloudflare Dashboard instead.
```

## DNS Records Added Automatically

When Email Routing is enabled, Cloudflare adds these MX records:

| Type | Name | Value | Priority |
|------|------|-------|----------|
| MX | `@` | `route1.mx.cloudflare.net` | 10 |
| MX | `@` | `route2.mx.cloudflare.net` | 20 |
| MX | `@` | `route3.mx.cloudflare.net` | 30 |

These are managed automatically — do not manually edit them.

## Token Permissions Required

For API-based setup, the token needs:

- `com.cloudflare.api.account.email.routing:edit` (Account scope)
- `com.cloudflare.api.account.zone:edit` (Zone scope)

In the dashboard token creator: select the **"Edit Cloudflare Workers"** template and add **Email Routing:Edit** permission.

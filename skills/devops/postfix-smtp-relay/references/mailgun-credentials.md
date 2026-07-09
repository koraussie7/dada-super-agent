# Mailgun Credentials Reference

## Three Types of Credentials

### 1. API Key (REST API)
- **Purpose**: HTTP API calls (`POST https://api.mailgun.net/v3/...`)
- **Format**: Hex string or `key-xxxxxxxxxxxx` prefix
- **Where to find**: Settings → API Keys
- **Can be used for**: REST API operations, NOT SMTP
- **Auth header**: `-u "api:YOUR_API_KEY"` or `Authorization: Bearer YOUR_API_KEY`

### 2. SMTP Login
- **Purpose**: SMTP AUTH for sending email via `smtp.mailgun.org:587`
- **Format**: MUST be an email address like `postmaster@mg.yourdomain.com`
- **Where to find**: Sending → Domains → [domain] → SMTP Credentials
- **Common mistake**: Using the hex string from SMTP credentials section as the login. The login is an email, not a hex string.

### 3. SMTP Password
- **Purpose**: Password paired with SMTP Login for SMTP AUTH
- **Format**: Any string, usually hex or generated
- **Where to find**: Sending → Domains → [domain] → SMTP Credentials → Default Password (click to reveal)
- **Reset**: If lost, click "Reset Password" in the Mailgun dashboard

## Verification

```bash
# Test SMTP credentials directly (without Postfix)
curl -s --connect-timeout 10 \
  --user "postmaster@mg.yourdomain.com:YOUR_SMTP_PASSWORD" \
  "smtp://smtp.mailgun.org:587" \
  2>&1 || echo "SMTP auth test needs netcat:"

# Alternative: netcat + manual EHLO
echo -e "EHLO test\nAUTH LOGIN\n$(echo -n 'SMTP_LOGIN' | base64)\n$(echo -n 'SMTP_PASSWORD' | base64)" | \
  nc -w 5 smtp.mailgun.org 587
```

## Common Errors

| Error | Cause | Fix |
|-------|-------|-----|
| `535 Authentication failed` | Wrong SMTP password | Reset SMTP password in dashboard |
| `501 Username not valid email` | SMTP login is not an email format | Use `postmaster@domain` format |
| `401 Unauthorized` (API) | Wrong API key | Regenerate API key |
| `Invalid private key` (API) | Wrong auth format | Try `-u "api:KEY"` instead of Bearer header |
| Sandbox rejected recipient | Recipient not authorized | Add to Authorized Recipients in dashboard |

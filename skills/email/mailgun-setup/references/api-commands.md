# Mailgun API Commands Reference

## Authentication

```bash
# Modern key format (no "key-" prefix)
curl -s -u "api:abec71d6c4d0992d6a57bee70fd49b8e-80ae0276-dd178b80" https://api.mailgun.net/v3/domains

# Old key format (with "key-" prefix)
curl -s -u "api:key-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx" https://api.mailgun.net/v3/domains
```

## Domain Management

```bash
# List all domains
curl -s -u "api:$API_KEY" https://api.mailgun.net/v3/domains

# Get domain details
curl -s -u "api:$API_KEY" https://api.mailgun.net/v3/domains/$DOMAIN_NAME

# Verify domain DNS (after adding records to DNS provider)
curl -s -X PUT -u "api:$API_KEY" https://api.mailgun.net/v3/domains/$DOMAIN_NAME/verify

# Add custom domain — returns DNS records to configure
curl -s -X POST -u "api:$API_KEY" \
  "https://api.mailgun.net/v3/domains" \
  -d "name=$DOMAIN_NAME" \
  -d "smtp_password=YourPasswordHere" \
  -d "wildcard=true" \
  -d "spam_action=tag"
```

## SMTP Credentials

```bash
# List SMTP credentials
curl -s -u "api:$API_KEY" https://api.mailgun.net/v3/domains/$DOMAIN_NAME/credentials

# Create SMTP credentials
curl -s -X POST -u "api:$API_KEY" \
  "https://api.mailgun.net/v3/domains/$DOMAIN_NAME/credentials" \
  -d "login=postmaster@$DOMAIN_NAME" \
  -d "password=YourGeneratedPassword"

# Delete SMTP credentials
curl -s -X DELETE -u "api:$API_KEY" \
  "https://api.mailgun.net/v3/domains/$DOMAIN_NAME/credentials/postmaster@$DOMAIN_NAME"
```

## Sending Email (API)

```bash
# Send via API
curl -s -X POST -u "api:$API_KEY" \
  "https://api.mailgun.net/v3/$DOMAIN_NAME/messages" \
  -d from="Sender <postmaster@$DOMAIN_NAME>" \
  -d to="Recipient <recipient@example.com>" \
  -d subject="Hello" \
  -d text="Testing Mailgun API"
```

## Stats & Monitoring

```bash
# Last 30 days stats
curl -s -u "api:$API_KEY" \
  "https://api.mailgun.net/v3/$DOMAIN_NAME/stats/total?event=accepted&event=delivered&event=failed&duration=30d"

# Events log
curl -s -u "api:$API_KEY" \
  "https://api.mailgun.net/v3/$DOMAIN_NAME/events?limit=10"
```

## Account Info

```bash
# Account limits — note: /account/limits may 404 for some plans
curl -s -u "api:$API_KEY" https://api.mailgun.net/v3/account/limits

# IP pools
curl -s -u "api:$API_KEY" https://api.mailgun.net/v3/ip_pools
```

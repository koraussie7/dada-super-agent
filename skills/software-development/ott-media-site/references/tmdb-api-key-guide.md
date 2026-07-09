# TMDB API Key Acquisition Guide

Step-by-step instructions for obtaining a TMDB API key for the OTT media site.

## Prerequisites

- A valid email address
- No-cost TMDB account (free tier includes all API features for personal/development use)

## Steps

### 1. Create a TMDB Account

- Visit **https://www.themoviedb.org/signup**
- Fill in: email, username, password
- Complete the captcha and submit
- Check your email inbox for the verification link and click it

### 2. Request an API Key

- Log in to your TMDB account
- Navigate to **https://www.themoviedb.org/settings/api**
- Or: Profile (top-right) → Settings → API section
- Click **"Request an API Key"** button
- Select **"Developer"** (free, for personal/non-commercial use)

### 3. Fill in the Application Form

| Field | Example Value |
|-------|--------------|
| Application Name | `MOVIE OTT` (or any project name) |
| Application URL | `http://localhost:8070` (or your deployed domain) |
| Summary | `Personal movie catalog website for browsing TMDB content` |

- Accept the Terms of Use
- Click **Submit**

### 4. Copy the API Key

- After submission, you'll see your **API Key (v3 auth)** displayed
- It's a 32-character hexadecimal string (e.g., `a1b2c3d4e5f6a7b8c9d0e1f2a3b4c5d6`)
- Copy it immediately

### 5. Configure the Project

```bash
nano ~/ott-project/.env
```

Set the key:
```
TMDB_API_KEY=a1b2c3d4e5f6a7b8c9d0e1f2a3b4c5d6
```

### 6. Restart the Server

```bash
cd ~/ott-project && python3 main.py
```

## Verify the Key Works

```bash
curl -s "https://api.themoviedb.org/3/movie/popular?api_key=YOUR_KEY&language=ko-KR" | head -c 200
```

If you see JSON with "results", the key works. If you see `{"status_code":7,"status_message":"Invalid API key"}`, check the key.

## Notes

- API key is for **v3 auth** (not v4 bearer token unless you need v4 endpoints)
- TMDB's free tier: 50 requests/sec — plenty for a personal site
- Korean metadata (`language=ko-KR`) works well for most popular content but some niche titles may lack Korean descriptions
- Rate limiting: if you exceed 50 req/s, you'll get 429 responses; add a small delay or cache aggressively

## Troubleshooting: Cloudflare Blocks Server-Side Browser

TMDB uses Cloudflare + AWS WAF, which **blocks browser sessions running from a server IP** (non-residential proxy). If you try to sign up via the Hermes browser tool, you'll get a **403 ERROR: "The request could not be satisfied. Request blocked."**

**Do NOT waste time retrying the browser tool.** The fix is simple:
- **Ask the user to sign up from their own device** (phone, laptop, etc.)
- Provide them with the exact credentials you prepared (username, email, password) and the URL https://www.themoviedb.org/signup
- They just need to fill in the captcha and click submit — the form fields can be pre-decided for them
- Once they verify their email, ask them to copy the API key from https://www.themoviedb.org/settings/api and send it to you

This is a 2-minute user task, not something the agent can automate.

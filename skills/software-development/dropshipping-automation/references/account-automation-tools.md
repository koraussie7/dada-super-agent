# Account Automation Tools

User-provided tools for automated account creation on dropshipping/social platforms.

## 1. One CLI (@withone/cli)

AI agent access to 400+ platforms (Gmail, Slack, Shopify, Stripe, HubSpot, Notion) through a single interface. No API keys, no OAuth flows.

**Install:**
```bash
npm install -g @withone/cli
one init   # browser auth or API key
```

**Quick start:**
```bash
one add gmail          # connect platform
one list               # see connections
one actions search gmail "send email" -t execute
one actions execute gmail <actionId> <connectionKey> -d '{"to":"jane@example.com","subject":"Hello"}'
```

**Use for:**
- Connecting supplier platforms (Gmail, Shopify, Stripe)
- Automating order fulfillment
- Cross-platform workflow creation

**URL:** https://github.com/withoneai/cli | https://withone.ai

---

## 2. Auto-Gmail-Creator

Selenium-based Gmail account creator with random names, proxies, and user agents.

**Install:**
```bash
pip install selenium requests unidecode fp
git clone https://github.com/Edd13Mora/Auto-Gmail-Creator.git
cd Auto-Gmail-Creator
python3 auto_gmail_creator.py
```

**Features:**
- Random Arabic names (prevents pattern detection)
- FreeProxy integration for IP rotation
- Random user agents per session
- Chrome automation via Selenium

**Pitfalls:**
- Google may require phone verification on new accounts
- Proxy reliability varies (FreeProxy free tier)
- User agents list may need updating for Chrome 149+

**URL:** https://github.com/Edd13Mora/Auto-Gmail-Creator

---

## 3. Account-maker-instagram

Instagram account creator via API (no browser needed). Uses `requests` + `user_agent` library.

**Install:**
```bash
pip install requests user_agent
```

**Usage:**
- Input: Telegram ID + Bot Token (for delivery), Phone Number
- Output: Instagram username + password sent via Telegram
- No Selenium/Playwright needed — pure HTTP

**Key pattern:**
```python
# API-based Instagram signup (not browser automation)
url1 = 'https://www.instagram.com/accounts/web_create_ajax/attempt/'
url2 = 'https://www.instagram.com/accounts/send_signup_sms_code_ajax/'
url3 = 'https://www.instagram.com/accounts/web_create_ajax/'
```

**Requirements:**
- Working phone number for SMS verification
- Telegram bot for credential delivery
- Instagram's CSRF/header requirements may change

**URL:** https://github.com/hokse/Account-maker-instagram

---

## Selenium Preference

The user explicitly prefers **Selenium** over Playwright for automation tasks on this server (said "셀레니엄으로 잘해봐" — "try well with Selenium"). When both are available:

1. **Try Selenium first** — use `webdriver-manager` + plain Selenium (proven working)
2. **Fall back to Playwright** — only if Selenium fails (Cloudflare, SPA issues)
3. **undetected-chromedriver 3.5.5** crashes on this server with Chrome 149 (`cannot connect to chrome at 127.0.0.1:xxxxx`). **Do NOT use** — always fall back to plain Selenium.
4. **✅ Working combination for Chrome 149:**
```python
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
opts = webdriver.ChromeOptions()
opts.add_argument('--no-sandbox')
opts.add_argument('--headless=new')
opts.binary_location = '/usr/bin/google-chrome'
service = Service(ChromeDriverManager().install())
driver = webdriver.Chrome(service=service, options=opts)
```

## Account Creation Order

When user asks "K drop 쇼핑 미국 서플라이어 가입":

1. **Zendrop** — ✅ **Automated signup succeeded** (2026-06-13) via Playwright (Vue.js form at account.zendrop.com/register). Use `page.fill()` for fields, click `<label>` elements for hidden checkboxes. Post-signup URL: `zendrop.com/up/` (upsell — click "Decline One-Time Offer" for free plan). Account: koreadrama999@gmail.com / KdropShipping2026!.
2. **Spocket** — ⚠️ hCaptcha blocks automated submission. Must use "Continue with Google" button on real MacBook browser.
3. **Printful** — ⚠️ Unknown if automatable. Likely hCaptcha too.
4. **Zendrop Playwright pattern**: `account.zendrop.com/register` → fill first_name/last_name/email/password → click labels for checkbox consent → click "Create an account" button → lands on `zendrop.com/up/` (success). Need email verification on first login.

**Reddit Auto Promoter** — ✅ **Installed** at `/root/reddit-auto-promoter/`. Ollama llama3 model pulled. Ready to configure with kstore info in .env file. Run: `cd /root/reddit-auto-promoter && python3 bot.py`.

**Flux AI Image Gen** — ✅ **Script ready** at `/root/scripts/kstore_flux_gen.py`. Needs REPLICATE_API_TOKEN env var. Output: `/root/kstore-product-images/`. Also simplified version at `/root/scripts/kstore_image_gen.py`.

**Auto-Gmail-Creator Linux adaptation** — ✅ Modified script at `/root/Auto-Gmail-Creator/auto_gmail_creator_linux.py`. Uses `undetected_chromedriver` (`uc.Chrome()`). Since uc crashes with Chrome 149, fall back to plain Selenium + webdriver-manager (proven working combo above).

---

## Related Tools (Saved in Memory)

These were saved from user-provided GitHub links during the 2026-06-13 session. All are listed in persistent memory under "GitHub 툴들":

| Tool | Stars | Purpose |
|------|-------|---------|
| **Reddit Auto Promoter** | ★15 | AI Reddit marketing (Ollama/Llama3), undetected-chromedriver. ✅ **Installed** at `/root/reddit-auto-promoter/` |
| **World-Class Carousel** | ★2 | AI Instagram carousel generator (LaTeX/TikZ, Gemini 3, 1080×1350, 7-10 slides) |
| **Social-Media-AI-Agent** | ★24 | Instagram auto-posting/liking/commenting (Node.js, AI captions, cookies) |
| **InstaQuoteBot** | ★2 | AI Instagram posts with generated text + images |
| **Flux AI Image Gen** | ★83 | Flux-1 Schnell on Cloudflare Workers. Script at `/root/scripts/kstore_flux_gen.py` |
| **ShortForge** | ★1 | Offline desktop AI studio for YouTube Shorts generation. Viral vertical video |
| **WeChat AI Publisher** | ★38 | WeChat OA auto-publishing skill |
| **WeFlow** | ★9 | WeChat OA content SDK (trends→AI→image→publish, PostgreSQL) |
| **Pydantic-AI-Gmail-Agent** | ★12 | Gmail AI management (starred/reply/spam, Pydantic AI + OpenRouter) |
| **Discord-Self-AI-Chatbot** | ★7 | Discord account→AI chatbot |
| **X-Monitor** | ★1 | X.com (Twitter) account monitoring + LLM daily summaries, email alerts |
| **HackerRank Automated** | ★2 | AI HackerRank solver + account creation |
| **PersonalAccountant** | ★5 | Receipt tracking, email forwarding automation |
| **EarnShare** | ★5 | AI affiliate marketing platform |
| **ParcelOptimization** | ★4 | AI delivery optimization (OR-Tools) |
| **VaultVisio** | ★3 | Web-based banking system |
| **Aora** | ★2 | AI video-sharing platform |
| **VA** | ★9 | Virtual Assistant (natural language app) |
| **GPT3-Headlines** | ★7 | Google Sheets → AI-powered copy generation |
| **Starsky-bot** | ★6 | Discord bot for Starsky API document gen |
| **Leonardo.ai-Bot** | ★1 | Leonardo.ai account creation + image scraper — **PATCHED by Leonardo, no longer works** |
| **HackerRank Automated** | ★2 | AI HackerRank solver + auto account registration |

See latest memory dump (entry 4) for full tool list with descriptions. To install any: `cd /root && git clone https://github.com/{owner}/{repo}.git`

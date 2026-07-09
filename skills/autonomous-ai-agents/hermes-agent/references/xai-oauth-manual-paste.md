# xAI OAuth Manual Paste for Hermes Proxy

## When to Use This

When running `hermes proxy start --provider xai` from a **remote machine** (SSH, GitHub Codespaces, GCP Cloud Shell, EC2 Instance Connect, etc.) where `127.0.0.1` on the remote host is not reachable from your laptop browser. The browser callback to `http://127.0.0.1:56121/callback` fails because that address points to the remote server, not your local machine.

## Complete Step-by-Step

### Step 1: Start the Auth Command with `--manual-paste`

```bash
hermes auth add xai-oauth --type oauth --manual-paste
```

Output example:
```
Open this URL to authorize Hermes with xAI:
https://auth.x.ai/oauth2/authorize?response_type=code&client_id=...&redirect_uri=http%3A%2F%2F127.0.0.1%3A56121%2Fcallback&scope=openid+profile+email+offline_access+grok-cli%3Aaccess+api%3Aaccess&code_challenge=...&code_challenge_method=S256&state=...&nonce=...&plan=generic&referrer=hermes-agent

─── Manual callback paste ─────────────────────────────────────
After approving in your browser, your browser will try to load
  http://127.0.0.1:56121/callback
which fails (the loopback listener is on this remote machine,
not on your laptop) — that is expected.  Copy the FULL URL
from your browser's address bar of that failed page and paste
it below.  A bare '?code=...&state=...' fragment also works.
───────────────────────────────────────────────────────────────
Callback URL:
```

The command now **waits** for you to paste the callback URL.

### Step 2: Open the URL in Your Browser

Open the `https://auth.x.ai/oauth2/authorize?...` URL from the output above.

### Step 3: Authorize

- Log in to xAI if prompted
- Click **Authorize** (or "승인" if in Korean UI)

### Step 4: Capture the Failed Redirect URL

After authorizing, the browser tries to redirect to:
```
http://127.0.0.1:56121/callback?code=...&state=...
```

This fails (page shows "Could not establish connection" or "127.0.0.1 refused to connect").

**Copy the FULL address bar URL** — the entire thing starting with `http://127.0.0.1:56121/callback?code=...`

### Step 5: Paste Back

Paste the URL at the `Callback URL:` prompt. The command will exchange the code for tokens and save them.

### Step 6: Start the Proxy

```bash
hermes proxy start --provider xai
```

## Common Mistakes

### ❌ Pasting the consent page URL

```
https://accounts.x.ai/oauth2/consent?response_type=code&...
```

This is the page **before** clicking Authorize. You need the URL **after** authorizing.

### ❌ Pasting only the code from the error page body

The "Could not establish connection" error page shows a code in a text input field. That code is meant for "Grok Build" — BUT it IS the same OAuth authorization code. Use the address bar URL if possible; if the user can only see the page body code, the agent can construct the callback URL manually using the state from the original OAuth URL:

```
?code=<code_from_page>&state=<state_from_original_oauth_url>
```

The original state is the `state=` parameter from the OAuth URL the user opened. Both code and state must match the current OAuth session.

### ❌ Truncating the URL / address bar not showing the callback URL

After clicking Authorize, the browser may NOT display the `127.0.0.1:56121/callback?code=...` URL in the address bar — some browsers redirect to an error page and show that error page's URL instead (e.g. `accounts.x.ai/oauth2/consent?...` or `chrome-error://...`). In this case:

**Option A:** Check browser DevTools → Network tab → find the request to `127.0.0.1:56121/callback` and copy the full request URL.

**Option B:** Read the code from the error page body (displayed in a text input field), then construct `?code=<code>&state=<state>` manually — see the section above.

**Option C:** Open the OAuth URL in a **new private/incognito window** — some browsers show the failed redirect URL only when there's no previous history for that tab.

The full callback URL looks like:
```
http://127.0.0.1:56121/callback?code=xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx&state=yyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyy
```

Make sure you capture the entire URL, not just a portion.

## Agent-to-User Handoff Pattern

When the user is communicating through a messaging platform (Telegram, Discord, etc.) and cannot directly paste into the CLI:

1. Start the auth command in **background + PTY mode**:
   ```json
   {
     "command": "hermes auth add xai-oauth --type oauth --manual-paste",
     "background": true,
     "pty": true,
     "timeout": 120
   }
   ```

2. Poll the process for the OAuth URL → send it to the user

3. User opens URL in browser → authorizes → sends back the failed callback URL

4. Use `process(action='submit', session_id='...', data='<callback-url>')` to paste it into the waiting prompt

5. Poll the process to confirm success

## Verification

After successful auth:
```bash
hermes auth list | grep xai
# Should show xAI credential with token type
```
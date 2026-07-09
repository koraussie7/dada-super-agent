---
name: github-auth
description: "GitHub auth setup: HTTPS tokens, SSH keys, gh CLI login."
version: 1.2.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [GitHub, Authentication, Git, gh-cli, SSH, Setup]
    related_skills: [github-pr-workflow, github-code-review, github-issues, github-repo-management]
---

# GitHub Authentication Setup

This skill sets up authentication so the agent can work with GitHub repositories, PRs, issues, and CI. It covers two paths:

- **`git` (always available)** — uses HTTPS personal access tokens or SSH keys
- **`gh` CLI (if installed)** — richer GitHub API access with a simpler auth flow

## Detection Flow

When a user asks you to work with GitHub, run this check first:

```bash
# Check what's available
git --version
gh --version 2>/dev/null || echo "gh not installed"

# Check if already authenticated
gh auth status 2>/dev/null || echo "gh not authenticated"
git config --global credential.helper 2>/dev/null || echo "no git credential helper"
```

**Decision tree:**
1. If `gh auth status` shows authenticated → you're good, use `gh` for everything
2. If `gh` is installed but not authenticated → use "gh auth" method below
3. If `gh` is not installed → use "git-only" method below (no sudo needed)

---

## Method 1: Git-Only Authentication (No gh, No sudo)

This works on any machine with `git` installed. No root access needed.

### Option A: HTTPS with Personal Access Token (Recommended)

This is the most portable method — works everywhere, no SSH config needed.

**Step 1: Create a personal access token**

Tell the user to go to: **https://github.com/settings/tokens**

- Click "Generate new token (classic)"
- Give it a name like "hermes-agent"
- Select scopes:
  - `repo` (full repository access — read, write, push, PRs)
  - `workflow` (trigger and manage GitHub Actions)
  - `read:org` (if working with organization repos)
- Set expiration (90 days is a good default)
- Copy the token — it won't be shown again

**Step 2: Configure git to store the token**

```bash
# Set up the credential helper to cache credentials
# "store" saves to ~/.git-credentials in plaintext (simple, persistent)
git config --global credential.helper store

# Now do a test operation that triggers auth — git will prompt for credentials
# Username: <their-github-username>
# Password: <paste the personal access token, NOT their GitHub password>
git ls-remote https://github.com/<their-username>/<any-repo>.git
```

After entering credentials once, they're saved and reused for all future operations.

**Alternative: cache helper (credentials expire from memory)**

```bash
# Cache in memory for 8 hours (28800 seconds) instead of saving to disk
git config --global credential.helper 'cache --timeout=28800'
```

**Alternative: set the token directly in the remote URL (per-repo)**

```bash
# Embed token in the remote URL (avoids credential prompts entirely)
git remote set-url origin https://<username>:<token>@github.com/<owner>/<repo>.git
```

**Step 3: Configure git identity**

```bash
# Required for commits — set name and email
git config --global user.name "Their Name"
git config --global user.email "their-email@example.com"
```

**Step 4: Verify**

```bash
# Test push access (this should work without any prompts now)
git ls-remote https://github.com/<their-username>/<any-repo>.git

# Verify identity
git config --global user.name
git config --global user.email
```

### Option B: SSH Key Authentication

Good for users who prefer SSH or already have keys set up.

**Step 1: Check for existing SSH keys**

```bash
ls -la ~/.ssh/id_*.pub 2>/dev/null || echo "No SSH keys found"
```

**Step 2: Generate a key if needed**

```bash
# Generate an ed25519 key (modern, secure, fast)
ssh-keygen -t ed25519 -C "their-email@example.com" -f ~/.ssh/id_ed25519 -N ""

# Display the public key for them to add to GitHub
cat ~/.ssh/id_ed25519.pub
```

Tell the user to add the public key at: **https://github.com/settings/keys**
- Click "New SSH key"
- Paste the public key content
- Give it a title like "hermes-agent-<machine-name>"

**Step 3: Test the connection**

```bash
ssh -T git@github.com
# Expected: "Hi <username>! You've successfully authenticated..."
```

**Step 4: Configure git to use SSH for GitHub**

```bash
# Rewrite HTTPS GitHub URLs to SSH automatically
git config --global url."git@github.com:".insteadOf "https://github.com/"
```

**Step 5: Configure git identity**

```bash
git config --global user.name "Their Name"
git config --global user.email "their-email@example.com"
```

---

## Method 2: gh CLI Authentication

If `gh` is installed, it handles both API access and git credentials in one step.

### Interactive Browser Login (Desktop)

```bash
gh auth login
# Select: GitHub.com
# Select: HTTPS
# Authenticate via browser
```

### Token-Based Login (Headless / SSH Servers)

```bash
echo "<THEIR_TOKEN>" | gh auth login --with-token

# Set up git credentials through gh
gh auth setup-git
```

### Device Code Flow (Headless, No Token Available)

When you have SSH key access to GitHub (git operations work) but no PAT token for the API, use the device code flow. The user visits a URL once to authorize `gh`:

```bash
# If gh is not installed, download the prebuilt binary (no sudo needed)
curl -sL 'https://github.com/cli/cli/releases/download/v2.67.0/gh_2.67.0_linux_amd64.tar.gz' -o /tmp/gh.tar.gz
tar -xzf /tmp/gh.tar.gz -C /tmp/
GH_PATH=/tmp/gh_2.67.0_linux_amd64/bin/gh

# Run the device login flow (BLOCKS until user authorizes or times out)
$GH_PATH auth login --hostname github.com --git-protocol ssh --skip-ssh-key
```

**Output the user sees:**
```
! First copy your one-time code: A644-91D4
Open this URL to continue in your web browser: https://github.com/login/device
```

**Flow:**
1. Run `gh auth login` on the headless server — it prints a one-time code
2. Tell the user to visit `https://github.com/login/device` on their desktop/mobile browser
3. User enters the code and authorizes `gh` CLI
4. Server detects the authorization and completes the login
5. After success, `~/.config/gh/hosts.yml` stores the session

**Pitfalls:**
- The command **blocks** until user authorizes (default timeout ~5 min). Run it as a foreground SSH command and wait for the user to confirm completion. If the timeout expires before the user authorizes, the token grant is LOST — the user must start over with a new code.
- **Recommended pattern for slow/async users:** Run `gh auth login` in the background, then poll `gh auth status` to detect completion. Kill the background process if auth already exists to avoid hanging on a stale prompt.
- `--git-protocol ssh` tells gh to use existing SSH keys for git operations. Use `--git-protocol https` if you want token-based git auth instead.
- `--skip-ssh-key` prevents gh from trying to upload a new SSH key (useful when SSH is already configured).
- Even after successful `gh auth login --with-token` with a fine-grained PAT (`github_pat_...`), `git push` over HTTPS will still fail with 403. See "PAT Type: Classic vs Fine-Grained" in Troubleshooting.
- If the download URL is outdated, check [cli/cli releases](https://github.com/cli/cli/releases) for the latest version.
- **Alternative: Pass token directly** — if the user provides a PAT, use `echo "$TOKEN" | gh auth login --hostname github.com --with-token` instead of the device flow. This is instant and non-blocking.

### Verify

```bash
gh auth status
```

---

## Using the GitHub API Without gh

When `gh` is not available, you can still access the full GitHub API using `curl` with a personal access token. This is how the other GitHub skills implement their fallbacks.

### Setting the Token for API Calls

```bash
# Option 1: Export as env var (preferred — keeps it out of commands)
export GITHUB_TOKEN="<token>"

# Then use in curl calls:
curl -s -H "Authorization: token $GITHUB_TOKEN" \
  https://api.github.com/user
```

### Extracting the Token from Git Credentials

If git credentials are already configured (via credential.helper store), the token can be extracted:

```bash
# Read from git credential store
grep "github.com" ~/.git-credentials 2>/dev/null | head -1 | sed 's|https://[^:]*:\([^@]*\)@.*|\1|'
```

### Helper: Detect Auth Method

Use this pattern at the start of any GitHub workflow:

```bash
# Try gh first, fall back to git + curl
if command -v gh &>/dev/null && gh auth status &>/dev/null; then
  echo "AUTH_METHOD=gh"
elif [ -n "$GITHUB_TOKEN" ]; then
  echo "AUTH_METHOD=curl"
elif [ -f ~/.hermes/.env ] && grep -q "^GITHUB_TOKEN=" ~/.hermes/.env; then
  export GITHUB_TOKEN=$(grep "^GITHUB_TOKEN=" ~/.hermes/.env | head -1 | cut -d= -f2 | tr -d '\n\r')
  echo "AUTH_METHOD=curl"
elif grep -q "github.com" ~/.git-credentials 2>/dev/null; then
  export GITHUB_TOKEN=$(grep "github.com" ~/.git-credentials | head -1 | sed 's|https://[^:]*:\([^@]*\)@.*|\1|')
  echo "AUTH_METHOD=curl"
else
  echo "AUTH_METHOD=none"
  echo "Need to set up authentication first"
fi
```

---

## Troubleshooting

| Problem | Solution |
|---------|----------|
| `git push` asks for password | GitHub disabled password auth. Use a personal access token as the password, or switch to SSH |
| `remote: Permission to X denied` | Token may lack `repo` scope — regenerate with correct scopes |
| `fatal: Authentication failed` | Cached credentials may be stale — run `git credential reject` then re-authenticate |
| `ssh: connect to host github.com port 22: Connection refused` | Try SSH over HTTPS port: add `Host github.com` with `Port 443` and `Hostname ssh.github.com` to `~/.ssh/config` |
| Credentials not persisting | Check `git config --global credential.helper` — must be `store` or `cache` |
| Multiple GitHub accounts | Use SSH with different keys per host alias in `~/.ssh/config`, or per-repo credential URLs |
| `gh: command not found` + no sudo | Use git-only Method 1 above — no installation needed. Or download the gh binary tarball from [cli/cli releases](https://github.com/cli/cli/releases) directly |
| No PAT token (only SSH keys) | Use device code flow: `gh auth login` prints a code, user visits https://github.com/login/device to authorize |

### PAT Type: Classic vs Fine-Grained

GitHub has two token types with very different behavior for Git operations:

| Feature | Classic PAT (`ghp_...`) | Fine-Grained PAT (`github_pat_...`) |
|---------|------------------------|--------------------------------------|
| **Git operations** | ✅ Works for `git push/clone/fetch` over HTTPS | ❌ **Does NOT work** for Git operations over HTTPS (returns 403 "Permission denied") |
| **API calls** | ✅ Works | ✅ Works |
| **Scope model** | Broad scopes (e.g. `repo`, `workflow`) | Per-repo, per-permission (fine-grained) |
| **Expiration** | Optional | Required |

**Critical limitation:** Fine-grained PATs (`github_pat_...`) **cannot be used for git push/clone over HTTPS**, even when the API reports they have `push: True` permission on the repo. Attempting to use one for `git push` produces:
```
remote: Permission to owner/repo.git denied to username.
fatal: unable to access 'https://github.com/...': The requested URL returned error: 403
```

**To use a fine-grained PAT, you MUST either:**
- Add the server's SSH public key to the GitHub account or repo (as a deploy key with write access) and use SSH remotes (`git@github.com:owner/repo.git`)
- Generate a **classic** PAT (`ghp_...`) with `repo` scope for Git operations

**How to detect the token type from the prefix:**
- `ghp_...` = **Classic** PAT (works for Git + API)
- `github_pat_...` = **Fine-grained** PAT (API only, not for Git)

**How to check token type via API:**

```bash
# Check what account owns the token
curl -s -H "Authorization: Bearer $TOKEN" https://api.github.com/user | python3 -c "import json,sys; d=json.load(sys.stdin); print('Login:', d.get('login')); print('Token type determined from prefix:', 'classic' if d.get('login') else 'check prefix')"

# Check token scopes (fine-grained PATs return NO x-oauth-scopes header)
curl -s -I -H "Authorization: Bearer $TOKEN" https://api.github.com/user 2>&1 | grep -i x-oauth-scopes
# If no x-oauth-scopes header → fine-grained PAT
# If header present with values like 'repo, workflow' → classic PAT
```

**When the user gives you a fine-grained PAT and you need Git operations:**
1. Inform them that fine-grained PATs can't push Git directly
2. Ask them to either:
   - Generate a **classic PAT** (`ghp_...`) with `repo` scope at https://github.com/settings/tokens
   - Or add an SSH key (deploy key) to the repo with write access
   - Or authorize the `gh` CLI via device code flow (which can then act as a credential intermediary using the token for API-mediated operations)

### Device Code Flow: Running in Background

When running `gh auth login` on a headless server, the command **blocks** until the user authorizes or the timeout expires. If the user is slow to authorize, the process times out and the auth is lost.

**Recommended pattern: Run in background and poll:**

```bash
# Step 1: Start gh auth login in background with long timeout
gh auth login --hostname github.com --git-protocol https --skip-ssh-key &
AUTH_PID=$!

# Step 2: Wait a moment then show the code from the output
sleep 3

# Step 3: Tell the user to visit https://github.com/login/device and enter the code
# The user must authorize QUICKLY before the default ~5min timeout

# Step 4: Wait for completion
wait $AUTH_PID

# Step 5: Verify
gh auth status
```

**Alternative: Use `--with-token` from an already-known token:**

```bash
echo "$TOKEN" | gh auth login --hostname github.com --with-token
gh auth setup-git  # Configures git credential helper to use gh's token
```

**Pitfall:** Even after successful `gh auth login --with-token` with a fine-grained PAT, `gh auth setup-git` configures git to use the fine-grained PAT — which still won't work for direct Git push. In this case, `gh` API operations work but `git push` fails. The solution is SSH or a classic PAT.

### Reference Files

- `references/ssh-fingerprint-communication.md` — When the user sends an SSH fingerprint instead of a public key, or when `git push` fails with an auth error. Step-by-step flow for handling the communication gap and registering the server's key on GitHub.

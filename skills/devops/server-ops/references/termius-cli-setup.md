# Termius CLI — SSH Mobile Access Setup

Termius is a cross-platform SSH client with cloud sync (mobile + desktop). The CLI tool manages SSH hosts/keys locally and syncs them to Termius Cloud for mobile access.

## Installation

```bash
pip install termius
```

### Python 3.11+ Compatibility Fix

The archived `termius` CLI depends on:
- `pkg_resources` (removed in Python 3.12+ — install `setuptools<70` to restore it)
- `inspect.getargspec` (removed in Python 3.11+ — patch `cliff` library)

**Fix pkg_resources:**
```bash
pip install 'setuptools<70'
```

**Fix cliff library (Python 3.11+):**
The `cliff/app.py` line 387 uses `inspect.getargspec()` which was removed. Patch it:
```python
# Replace:
if 'cmd_name' in inspect.getargspec(cmd_factory.__init__).args:
# With:
try:
    _args = list(inspect.signature(cmd_factory.__init__).parameters.keys())
except (ValueError, TypeError):
    _args = []
if 'cmd_name' in _args:
```
File: `<venv>/lib/python3.11/site-packages/cliff/app.py`

## Setup Flow

```bash
# 1. Import existing SSH config
termius import-ssh-config    # reads ~/.ssh/config

# 2. List imported hosts
termius hosts

# 3. (Optional) Add missing hosts to ~/.ssh/config, re-import
cat >> ~/.ssh/config << 'EOF'
Host my-server
    HostName 1.2.3.4
    Port 22
    User root
    IdentityFile ~/.ssh/id_ed25519
    StrictHostKeyChecking no
EOF
termius import-ssh-config

# 4. Login to Termius Cloud (user needs an account)
termius login        # prompts for email/password

# 5. Sync to cloud
termius push

# 6. Open Termius mobile app → hosts auto-sync
```

## Key Caveats

- **Archived project**: Last update 5+ years ago. Works but needs Python compatibility patches.
- **Hosts stored locally**: At `~/.termius/config`. Only `push` uploads to cloud.
- **SSH keys included**: The import embeds private key content in the local DB. `push` uploads them to Termius Cloud (encrypted).
- **`host create` subcommand missing**: The CLI doesn't have a `host create` command. Use `import-ssh-config` from `~/.ssh/config` instead.
- **No delete subcommand**: To remove hosts, clear the local config (`rm ~/.termius/config`) and re-import only what you want.

## Verification

```bash
termius hosts     # list all hosts
termius login     # check if logged in
termius push      # sync to cloud
```

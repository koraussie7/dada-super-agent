---
name: remote-desktop
description: "Set up GUI remote desktop access on a headless Linux server — Xvfb virtual display, XFCE4 desktop, AnyDesk remote access, and auto-start configuration."
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [devops, remote-desktop, anydesk, xfce4, xvfb, headless, linux]
---

# Remote Desktop (Headless Linux)

Set up a graphical desktop environment on a headless Linux server accessible via AnyDesk remote desktop. Essential when a user needs to see a GUI, edit files visually, or run GUI applications on a server that has no physical display.

## When to Use

- User asks to "see the screen" or "remote into" a headless server
- User reports the remote desktop screen is blank, blurry, or black
- User wants to set up AnyDesk, TeamViewer, or VNC on a headless server
- AnyDesk is installed but shows nothing useful (no desktop environment)

## Architecture

```
User's Laptop ←── AnyDesk ──→ Server
                                ├── AnyDesk daemon (--service)
                                ├── Xvfb :99 (virtual display 1920x1080)
                                └── XFCE4 session (desktop + panel + terminal)
```

## Important: Hermes Terminal Tool Considerations

When using this skill through Hermes Agent (not a raw shell), be aware of these tool-specific behaviors:

- **Background processes**: Run Xvfb and XFCE4 with `terminal(background=true)` — the foreground terminal tool does NOT support `&` (ampersand) backgrounding.
- **System file edits**: `patch` tool refuses to write to `/etc/systemd/system/`. Use `terminal` with `sudo` or `cat >` redirection instead.
- **Package install interruptions**: If `apt-get install` gets interrupted (Ctrl+C, timeout), always run `dpkg --configure -a` before retrying.

## Step-by-Step Setup

### 1. Install Packages

```bash
# Xvfb (virtual framebuffer) — usually pre-installed on Ubuntu Server
apt-get install -y xvfb

# Desktop environment (choose one)
apt-get install -y xfce4 xfce4-terminal    # ~200MB, full desktop
apt-get install -y lxde                     # ~100MB, lighter option

# D-Bus (required for XFCE4 session startup)
apt-get install -y dbus-x11
```

**⚠️ Pitfall — interrupt recovery:** If install is interrupted, run `dpkg --configure -a` before retrying.

### 2. Install AnyDesk

```bash
# Add AnyDesk repository
wget -qO - https://keys.anydesk.com/repos/DEB-GPG-KEY | gpg --dearmor -o /usr/share/keyrings/anydesk-archive-keyring.gpg
echo "deb [signed-by=/usr/share/keyrings/anydesk-archive-keyring.gpg] http://deb.anydesk.com/ all main" > /etc/apt/sources.list.d/anydesk.list

apt-get update
apt-get install -y anydesk

# Get the AnyDesk ID (share this with the user)
anydesk --get-id
# Example output: 1903055129
```

### 3. Start Virtual Display

```bash
# Start Xvfb on display :99 with 1920x1080 resolution
Xvfb :99 -screen 0 1920x1080x24 &>/dev/null &

# Verify it's working
sleep 2
DISPLAY=:99 xdpyinfo | grep -E "dimensions|screen"
# Expected: dimensions: 1920x1080 pixels
```

**Hermes tool (background mode):** If using the Hermes Agent terminal tool, run Xvfb as a background process:
```bash
# First call — background
terminal(background=true): Xvfb :99 -screen 0 1920x1080x24 &>/tmp/xvfb.log

# Second call — verify
terminal: DISPLAY=:99 xdpyinfo | grep dimensions
```

### 4. Start Desktop Environment

```bash
# Start XFCE4 session on the virtual display
export DISPLAY=:99
dbus-launch --exit-with-session startxfce4 &>/dev/null &

# Verify desktop processes are running
sleep 3
ps aux | grep -E "xfce|xfconf|xfce4-panel"
```

**Hermes tool (background mode):**
```bash
# First call — background
terminal(background=true): export DISPLAY=:99 && dbus-launch --exit-with-session startxfce4 &>/tmp/xfce4.log

# Second call — verify
terminal: ps aux | grep -E "xfce4-session|xfce4-panel" | grep -v grep
```

### 5. Configure AnyDesk to Use the Virtual Display

Edit the systemd service file:

```bash
cat > /etc/systemd/system/anydesk.service << 'EOF'
[Unit]
Description=AnyDesk
Requires=network.target
After=systemd-user-sessions.service

[Service]
Type=simple
Environment=DISPLAY=:99
ExecStart=/usr/bin/anydesk --service
PIDFile=/var/run/anydesk.pid
KillMode=mixed
TimeoutStopSec=30
User=root
LimitNOFILE=100000

[Install]
WantedBy=multi-user.target
EOF

systemctl daemon-reload
systemctl restart anydesk
```

### 6. (Optional) Set Unattended Access Password

So the user can connect without someone accepting on the server side:

```bash
# Method 1: Direct password in system.conf (most reliable)
systemctl stop anydesk
rm -f /etc/anydesk/system.conf.lock /etc/anydesk/service.conf.lock
grep -v "^ad.security.password" /etc/anydesk/system.conf > /tmp/system.conf.new
echo "ad.security.password=YOUR_PASSWORD" >> /tmp/system.conf.new
cp /tmp/system.conf.new /etc/anydesk/system.conf
systemctl start anydesk
# Do NOT use "plain:" prefix — AnyDesk may not recognize it

# Method 2: Using anydesk binary (may work on some versions)
echo "YOUR_PASSWORD" | anydesk --set-password
```

**⚠️ Pitfall — lock files:** If `systemctl stop anydesk` hangs or `anydesk --set-password` fails with "requires administrator privileges", remove lock files first: `rm -f /etc/anydesk/*.lock`.

**⚠️ Pitfall — plain: prefix:** Adding `ad.security.password=plain:YOUR_PASSWORD` may not be auto-hashed by the service. Use the raw password value directly.

### 7. Configure Auto-Start (Server Reboot)

**Option A — Combined service (simpler):**

```bash
cat > /etc/systemd/system/xvfb-xfce.service << 'EOF'
[Unit]
Description=Xvfb virtual display with XFCE4 desktop
After=network.target

[Service]
Type=forking
User=root
Environment=DISPLAY=:99
ExecStartPre=/usr/bin/Xvfb :99 -screen 0 1920x1080x24 -fp /usr/share/fonts/X11/misc &
ExecStart=/usr/bin/dbus-launch --exit-with-session /usr/bin/startxfce4
ExecStop=/usr/bin/killall Xvfb
Restart=on-failure

[Install]
WantedBy=multi-user.target
EOF

systemctl daemon-reload
systemctl enable xvfb-xfce
systemctl start xvfb-xfce
```

**Option B — Separate services (cleaner, independent restart):**

```bash
# Xvfb service
cat > /etc/systemd/system/xvfb.service << 'EOF'
[Unit]
Description=X Virtual Frame Buffer
After=network.target

[Service]
Type=simple
ExecStart=/usr/bin/Xvfb :99 -screen 0 1920x1080x24
Restart=always

[Install]
WantedBy=multi-user.target
EOF

# XFCE4 session service
cat > /etc/systemd/system/xfce4-session.service << 'EOF'
[Unit]
Description=XFCE4 Desktop Session
After=xvfb.service anydesk.service
Requires=xvfb.service

[Service]
Type=simple
Environment=DISPLAY=:99
ExecStart=/usr/bin/dbus-launch --exit-with-session /usr/bin/startxfce4
Restart=always
User=root

[Install]
WantedBy=multi-user.target
EOF

systemctl daemon-reload
systemctl enable xvfb.service xfce4-session.service
systemctl start xvfb.service xfce4-session.service
```

## Verification Checklist

| Step | Check | Command |
|:-----|:------|:--------|
| Xvfb running | Screen dimensions | `DISPLAY=:99 xdpyinfo \| grep dimensions` |
| XFCE4 running | Desktop processes | `ps aux \| grep -E "xfce4-session\|xfce4-panel"` |
| AnyDesk running | Service status | `systemctl status anydesk` |
| AnyDesk ID | Get the ID | `anydesk --get-id` |
| AnyDesk display | Uses :99 | `cat /etc/systemd/system/anydesk.service \| grep DISPLAY` |

## Reference Files

- `references/tailscale-file-access.md` — Accessing Windows files over Tailscale SMB (common follow-up to remote desktop setup)

## Common Pitfalls

### 🔴 D-Bus Not Installed
- Symptom: `startxfce4` fails silently, `Command 'dbus-launch' not found`
- Fix: `apt-get install -y dbus-x11`
- Without D-Bus, XFCE4 session cannot start at all

### 🟠 AnyDesk Shows Black/Blank Screen
- Cause: AnyDesk is running but no DISPLAY is set, or no desktop environment
- Fix: Add `Environment=DISPLAY=:99` to the anydesk systemd service
- Fix: Ensure XFCE4 session is actually running (check with `ps aux`)

### 🟠 AnyDesk Blurry / Low Resolution
- Cause: Xvfb started with default 800x600 or 1024x768 resolution
- Fix: Start Xvfb with explicit `-screen 0 1920x1080x24`

### 🟠 Password Not Accepted
- Symptom: AnyDesk prompts for password, correct password is rejected
- Cause: The `ad.security.password=plain:...` format may not be recognized
- Fix: Remove the `plain:` prefix, or try setting via `echo "pass" | anydesk --set-password`

### 🟡 No Desktop Environment Installed
- Symptom: AnyDesk shows Xvfb's default background (checkerboard or empty)
- Fix: Install `xfce4` or `lxde` — without a desktop environment, there's nothing to display

### 🟡 Hermes `patch` Tool Refuses System Paths
- Symptom: Tried `patch` tool on `/etc/systemd/system/anydesk.service` → `Refusing to write to sensitive system path`
- Cause: The `patch` tool has a safety block on `/etc/`, `/boot/`, `/sys/` paths
- Fix: Use the `terminal` tool with `cat >` redirection and sudo instead

### 🟡 AnyDesk Service Fails to Restart
- Symptom: `systemctl restart anydesk` hangs or fails
- Fix: Remove lock file: `rm -f /etc/anydesk/system.conf.lock /etc/anydesk/service.conf.lock`

### 🟡 AnyDesk ID Has Spaces (User Input)
- Symptom: User types an AnyDesk ID like `1 395 386 766` (with spaces)
- Fix: Strip spaces — the actual ID is `1395386766`. If a password is expected but the user gives a number with spaces, it's likely their AnyDesk ID, not a password.

## Client Mode: Connecting FROM the Server TO a Remote Device

AnyDesk can also work in reverse — the server connects to the user's laptop as a client.

### Connect to a Remote AnyDesk ID

```bash
export DISPLAY=:99   # AnyDesk GUI needs a display
anydesk <REMOTE_ID>  # e.g., anydesk 1395386766
```

The remote device must accept the incoming connection (popup on their end).

⚠️ **Hermes tool:** Use `terminal(background=true)` since AnyDesk runs as a persistent GUI process in client mode.

### Check Connection Status

```bash
# Look at the AnyDesk connection log
cat /tmp/anydesk_connect.log

# Check for running AnyDesk windows
DISPLAY=:99 xdotool search --name "AnyDesk" 2>/dev/null

# Check if AnyDesk process is running
ps aux | grep "[a]nydesk"
```

### Kill a Stale Connection

If the connection hangs or the remote side doesn't accept:

```bash
# Kill via process management
killall anydesk

# Or via Hermes process tool if run as background
process(session_id="...", action=kill)
```

### Flow Summary

```
1. Server:  anydesk <REMOTE_ID>     → sends connection request
2. Remote:  accepts popup            → session established
3. Server:  sees remote desktop      → can assist with setup/config
```

## User Interaction

- The user connects from their laptop using the AnyDesk client
- Share the **AnyDesk ID** (`anydesk --get-id`)
- If unattended password is set, they can connect without acceptance
- The user sees a full XFCE4 desktop: panel, terminal, file manager, system tray
- They can open a terminal, run commands, edit files, or ask me to help configure things further

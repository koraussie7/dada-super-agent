# Accessing Windows Files Over Tailscale (SMB)

A common follow-up to setting up remote desktop is moving files between the Windows laptop and the Linux server. This reference documents the approach using Tailscale + SMB (Windows File Sharing).

## Prerequisites

- Both devices on the same Tailscale network
- Tailscale status shows the Windows device (`tailscale status`)
- SMB port 445 is open on Windows (check with `nc -zv -w 3 <IP> 445`)

## Step-by-Step

### 1. Verify Connectivity

```bash
# Ping the Windows device over Tailscale
ping -c 2 -W 3 <TAILSCALE_IP>

# Check SMB port
nc -zv -w 3 <TAILSCALE_IP> 445
```

### 2. List Available SMB Shares (Anonymous)

```bash
smbclient -L //<TAILSCALE_IP> -N -W WORKGROUP
```

**Note:** Modern Windows typically denies anonymous access (`NT_STATUS_ACCESS_DENIED`). You need credentials.

### 3. Mount SMB Share (With Credentials)

```bash
# Install cifs-utils if not present
apt-get install -y cifs-utils

# Create mount point
mkdir -p /mnt/windows-obsidian

# Mount with credentials
mount -t cifs //<TAILSCALE_IP>/<SHARE_NAME> /mnt/windows-obsidian \
  -o username=<WINDOWS_USER>,password=<PASSWORD>,vers=3.0,uid=$(id -u)

# Or using a credentials file for security
echo -e "username=<USER>\npassword=<PASS>\ndomain=WORKGROUP" > /tmp/smb.creds
mount -t cifs //<TAILSCALE_IP>/<SHARE_NAME> /mnt/windows-obsidian \
  -o credentials=/tmp/smb.creds,vers=3.0,uid=$(id -u)
```

### 4. Find the Obsidian Vault Path

Common Obsidian vault locations on Windows:
- `C:\Users\<USER>\Documents\Obsidian Vault\`
- `C:\Users\<USER>\OneDrive\Documents\Obsidian Vault\`
- `C:\Users\<USER>\Obsidian\`
- `D:\Obsidian Vault\`

The SMB share name (`<SHARE_NAME>`) is typically:
- `C$` — entire C: drive (requires admin)
- `Users` — Users folder
- Or a custom share

## Fallback Methods When SMB Fails

| Method | How | Pros | Cons |
|--------|-----|------|------|
| **Git** | Push Obsidian to GitHub, clone on server | No ongoing connection needed | Manual sync, requires git |
| **Syncthing** | Install on both devices | Automatic, bidirectional | Needs port forwarding or relay |
| **AnyDesk File Transfer** | Use AnyDesk built-in file transfer | Zero config if AnyDesk is set up | Session must be active |
| **Telegram/Zip** | Zip vault, send via Telegram | Works anywhere | Manual, large vaults hard |
| **SSH (Windows OpenSSH Server)** | Enable in Windows Settings → Optional Features | Direct SCP/rsync | Requires config on Windows |

## Common Issues

### 🔴 Anonymous SMB Access Denied
- **Symptom:** `NT_STATUS_ACCESS_DENIED` when listing shares
- **Solution:** Need Windows username + password. Use credentials mount.
- **Note:** Windows 10/11 Home edition has SMB but may need extra config.

### 🟠 Windows Device Offline on Tailscale
- **Symptom:** `tailscale status` shows `offline, last seen X ago`
- **Solution:** Ask user to connect their laptop to Tailscale
- **Tip:** The Windows Tailscale client can auto-connect at boot

### 🟡 Obsidian Vault on OneDrive/Dropbox
- **Symptom:** Obsidian files are in a cloud-synced folder, not directly on disk
- **Solution:** Access via the local OneDrive/Dropbox folder on Windows
- **Note:** Cloud files marked "online-only" may not be available offline via SMB

---
name: windows-remote-access
title: Windows Remote Access
description: Discover and access Windows machines over Tailscale/LAN from a Kali/Hermes environment — port discovery, SMB share enumeration, authentication troubleshooting, credential format detective work.
when:
  - The user asks to access a remote Windows machine (desktop, server, VM)
  - You need to check what shares or services are available on a Windows host
  - SMB authentication fails with an unclear error
  - You're on a Tailscale network and need to reach a Windows peer
triggers:
  - 'access this Windows machine'
  - 'connect to 100.x.x.x'
  - 'SMB login failed'
  - 'check shares on'
---

# Windows Remote Access

## Triggers
1. User provides a Tailscale/LAN IP and wants to access a Windows machine.
2. You need to probe what services are available.
3. SMB authentication produces an unexpected error.

## Tooling
- `nc -zv` — fast port check (135/139/445/3389/5985/5986)
- `smbclient` — SMB share listing and file ops (Ubuntu host: pre-installed)
- `nmblookup -A <IP>` — NetBIOS name and workgroup discovery
- `tailscale ping` / `tailscale status` — verify peer presence and route

## Workflow

### 1. Peer discovery
```bash
tailscale status | grep <machine-name-or-IP>
```
If the target is on Tailscale but the Kali VM isn't authenticated yet, run from the host.

### 2. Fast port scan
```bash
for port in 22 135 139 445 3389 5985 5986 80 443; do
  nc -zv -w 2 <IP> $port 2>&1 | grep -E 'succeeded|open' || true
done
```

### 3. NetBIOS name
```bash
nmblookup -A <IP>
```
Reveals the NetBIOS hostname and workgroup/domain.

### 4. SMB share enumeration
```bash
# Anonymous (guest) — usually blocked on Windows 10/11+
smbclient -L //<IP> -N

# With credentials
smbclient -L //<IP> -U <username>%<password>
```

### 5. Authentication format detective work
Credentials that **LOOK like** an email (e.g. `user@domain.com`) can be hard to get right. Try these formats in order:

| Format | Example | When it works |
|--------|---------|---------------|
| `username%password` | `koraussie%mypass` | Local Windows account |
| `DOMAIN\\username` | `KOMMAU\\koraussie` | Local account with explicit domain |
| `MicrosoftAccount\\email` | `MicrosoftAccount\\koraussie@outlook.kr` | Microsoft account (needs internet) |
| `email%password` | `koraussie@outlook.kr%mypass` | Sometimes works as-is |
| `WORKGROUP\\username` | `WORKGROUP\\koraussie` | Fallback when domain unknown |

### 6. Admin share access
```bash
smbclient //<IP>/C$ -U <username>%<password> -c "ls"
smbclient //<IP>/ADMIN$ -U <username>%<password> -c "ls"
```
These require **Administrator** privileges (even if the account is admin, UAC on modern Windows may block remote admin shares unless the account is the built-in Administrator or has the appropriate token).

### 7. If all SMB auth fails
Possible causes:
- **Microsoft account requires internet** — the Windows machine must be online for the auth server to validate the Microsoft account password. Offline → fall back to cached local credentials only.
- **No SMB over QUIC** — Windows 11/Server 2022 can use port 443 with SMB over QUIC, but it's uncommon.
- **Local account vs Microsoft account mismatch** — the user may have given you the Microsoft account password but the machine only has a local profile. Ask for the local username.
- **Account doesn't exist on this machine** — the user may be thinking of another machine.
- **Default deny / firewall** — Windows Firewall may block SMB from non-domain IPs even when the port is open (rare).

## Pitfalls
- **Microsoft account SMB auth is unreliable** on isolated networks. Prefer a local Windows account for SMB.
- **`NT_STATUS_LOGON_FAILURE`** is unambiguous: wrong password, wrong username, or account doesn't exist on this machine. Don't retry the same credential in different formats more than a few times — ask the user.
- **SMBv1 disabled by default** on modern Windows. Use `-m SMB3` or `-m SMB2` (smbclient defaults negotiate, which usually works, but fall back to explicit if needed).
- **RDP (3389)** is usually disabled on Windows client SKUs unless explicitly enabled. WinRM (5985/5986) is off by default too.
- **Port is open but service refuses** — Windows Firewall can respond to TCP SYN (so nc says "succeeded!") but drop the application-layer handshake (SMB, WinRM). Treat open-port as "maybe Windows, maybe not" until NetBIOS or SMB negotiates.

## Verification
```bash
# Quick connectivity
tailscale ping <IP> --c 2
nc -zv -w 2 <IP> 445

# Full share list (requires authentication)
smbclient -L //<IP> -U <user>%<pass>
```

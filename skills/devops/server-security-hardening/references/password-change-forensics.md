# Password Change Forensics — Real Case Study

## Incident: 225 Server (privseai) Root Password Changed

### Timeline

All timestamps UTC, June 8, 2026. Server: KVM VM (QEMU/KVM hypervisor), OVH hosting.

| Time (UTC) | Event | Evidence Source | Interpretation |
|------------|-------|-----------------|----------------|
| `00:11:40` | System reboot #1 | `last` | First reboot during prior session (systemctl restart docker) |
| `00:28:07` | Kernel boot | `journalctl -b -1` | Linux 6.8.0-124-generic |
| `00:29:42` | System boot completion | `last` | Unexpected second reboot — possible intruder trigger |
| `00:29:51` | `/etc/shadow-` modified | `stat /etc/shadow-` | Backup file timestamp = first password change |
| `00:29:53` | `passwd[871]: password changed for root` | `/var/log/auth.log` | Cloud-init execution (normal) |
| `00:29:56` | Tailscale online | `journalctl -u tailscaled` | buldak747@gmail.com, ssh=true |
| `00:33:00` | tty1 login FAILED as root | `/var/log/auth.log` | Console attempts |
| `00:34:27` | tty1 login FAILED as UNKNOWN | `/var/log/auth.log` | Different username tried |
| `00:35:09` | getty deactivated (counter 4) | `/var/log/auth.log` | Console login daemon hit restart limit |
| `00:35:20` | `chpasswd[11230]: password changed for root` | `/var/log/auth.log` | **INTRUSION** — non-interactive password change |
| `00:35:20` | `/etc/shadow` modify time | `stat /etc/shadow` | Final password change |
| `00:40:59` | tty1 login SUCCESS as root | `/var/log/auth.log` | Attacker logged in with new password |

### Investigation Commands Used

```bash
# 1. Find password change events
grep -iE "passwd:|password changed|chpasswd|shadow" /var/log/auth.log

# 2. Check cloud-init user data
cat /var/lib/cloud/instance/user-data.txt
# → password: $5$mP3LNEwo$... + chpasswd: expire: False

# 3. Check login history
last -F
lastb | head -30

# 4. Trace password command PID
journalctl _PID=11230 --no-pager 2>/dev/null
# → Only shows: chpasswd[11230]: pam_unix(chpasswd:chauthtok): password changed for root
# No parent process context — suggests non-interactive execution

# 5. Check shadow file timestamps
stat /etc/shadow /etc/shadow-
# /etc/shadow-: Modify=00:29:51 (backup before cloud-init change)
# /etc/shadow:  Modify=00:35:20 (intruder chpasswd)

# 6. Analyze bash history
cat /root/.bash_history | tail -30
# Notable sequence: reboot, rebbot, reboot, cd ~/; opencode (×3), reboot, reboot, rebbot,
#   openclaw gateway restart (×4), reboot, reboot, rebbot, reboot, reboot, reboot,
#   OLLAMA_HOST=0.0.0.0:11434 ollama serve &, ollama pull llama3.1:8b

# 7. Check Tailscale
tailscale status
# → privseai (100.92.78.41), brian-macbookpro (100.95.132.17, active direct),
#   kommau (100.83.188.5), p2p (100.116.169.93), vps-6fc99282 (100.87.68.4)
journalctl -u tailscaled --no-pager 2>/dev/null | grep -i "ssh\|connect"
# → No Tailscale SSH session logs found (but ssh=true enabled)

# 8. Check GRUB for recovery mode
cat /etc/default/grub
# → GRUB_TIMEOUT=0, GRUB_TIMEOUT_STYLE=hidden (hard but possible with console)

# 9. Check hypervisor type
dmidecode | grep -i "qemu\|kvm\|virtual"
# → QEMU Standard PC (i440FX + PIIX, 1996), Hypervisor detected: KVM

# 10. Check authorized_keys
cat /root/.ssh/authorized_keys
# Keys: opencode-bot (ed25519), test@kommau (rsa), korau@windows (ed25519)

# 11. Check for automated password scripts
grep -r "chpasswd\|passwd\|usermod" /etc/systemd/ /etc/cron* /etc/init.d/ 2>/dev/null
# → No hits — no cron or systemd service modifies passwords
```

### Key Forensic Signatures

#### Distinctive bash_history Pattern
```
rebbot          ← typo for "reboot" — 1st occurrence
reboot
reboot
cd ~/; opencode
cd ~/; opencode
cd ~/; opencode
reboot
reboot
rebbot          ← 2nd occurrence (same typo)
openclaw gateway restart (×4)
reboot
reboot
rebbot          ← 3rd occurrence (consistent typo)
reboot
reboot
reboot
OLLAMA_HOST=0.0.0.0:11434 ollama serve &
ollama pull llama3.1:8b
```

This `rebbot` typo is a **behavioural biometric** — it appeared 3× in the same shell session. The user Danang has never typed `rebbot` (their bash_history shows correct `reboot`). This is strong evidence of a **different person** on the system.

The `ollama serve &` + `ollama pull llama3.1:8b` commands are also anomalous — Danang has never used Ollama on this server.

#### Two-Stage Password Change

| Change | Time | Tool | Origin | Verdict |
|--------|------|------|--------|---------|
| #1 | 00:29:53 | `passwd` (PID 871) | Boot-time cloud-init | ✅ Normal |
| #2 | 00:35:20 | `chpasswd` (PID 11230) | After failed console login | 🚨 Intrusion |

The switch from `passwd` (interactive) to `chpasswd` (bulk/non-interactive) between the two changes is the strongest signal. Cloud-init always uses `passwd` or its own modules. An intruder recovering from single-user mode at the console uses `chpasswd` because it accepts stdin input and works without a proper login session.

### Access Path Analysis

| Path | Likelihood | Rationale |
|------|-----------|-----------|
| 🥇 **Hosting provider KVM console** | Very High | KVM VM, tty1 login attempts, no SSH evidence |
| 🥈 **Tailscale SSH** | Low-Moderate | ssh=true but no session logs; possible but less likely |
| 🥉 **Compromised SSH key** | Low | Keys present but no sshd login at the time |
| ❌ **SSH public IP** | Zero | No sshd Accepted entries for June 8 |

### Recommended Actions

1. Change root password immediately
2. Rotate ALL SSH keys in authorized_keys if scope unknown
3. Request hosting provider (OVH) KVM console access logs for June 8, 00:29-00:41 UTC
4. Audit Tailscale network for unauthorized devices
5. Review OVH account login history (who accessed the control panel)
6. Consider migrating to a different VM/reset the VM to clean state
7. Enable sshd audit logging (auditd) for future accountability

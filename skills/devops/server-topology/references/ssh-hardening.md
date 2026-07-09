# SSH Hardening Checklist

Commands and config for hardening SSH on Ubuntu/Debian servers. Used during 110 server security fix.

## Quick Hardening

```bash
cp /etc/ssh/sshd_config /etc/ssh/sshd_config.bak.$(date +%s)

sed -i "s/^#\?PasswordAuthentication.*/PasswordAuthentication no/" /etc/ssh/sshd_config
sed -i "s/^#\?PermitRootLogin.*/PermitRootLogin prohibit-password/" /etc/ssh/sshd_config
sed -i "s/^#\?X11Forwarding.*/X11Forwarding no/" /etc/ssh/sshd_config
sed -i "s/^#\?MaxAuthTries.*/MaxAuthTries 3/" /etc/ssh/sshd_config
sed -i "s/^#\?UsePAM.*/UsePAM yes/" /etc/ssh/sshd_config
grep -q "AuthenticationMethods" /etc/ssh/sshd_config || echo "AuthenticationMethods publickey" >> /etc/ssh/sshd_config

systemctl restart sshd
```

## Verify

```bash
echo "Password: $(grep ^PasswordAuthentication /etc/ssh/sshd_config)"
echo "Root: $(grep ^PermitRootLogin /etc/ssh/sshd_config)"
echo "X11: $(grep ^X11Forwarding /etc/ssh/sshd_config)"
echo "MaxTries: $(grep ^MaxAuthTries /etc/ssh/sshd_config)"
echo "Methods: $(grep ^AuthenticationMethods /etc/ssh/sshd_config)"
echo "PAM: $(grep ^UsePAM /etc/ssh/sshd_config)"
systemctl is-active sshd
```

Expected output:
```
Password: PasswordAuthentication no
Root: PermitRootLogin prohibit-password
X11: X11Forwarding no
MaxTries: MaxAuthTries 3
Methods: AuthenticationMethods publickey
PAM: UsePAM yes
active
```

## UFW IP Restriction

If SSH should only be accessible from specific IPs:

```bash
ufw default deny incoming
ufw allow from <trusted-ip> to any port 22
ufw --force enable
```

## Fail2ban SSH Jail

Verify or add to `/etc/fail2ban/jail.local`:
```ini
[sshd]
enabled = true
port = ssh,2222
maxretry = 3
bantime = 72h
findtime = 10m
```

## Key Changes Explanation

| Setting | Old Value | New Value | Reason |
|---------|-----------|-----------|--------|
| PasswordAuthentication | yes | **no** | Prevent brute force |
| PermitRootLogin | yes | **prohibit-password** | Allow key-only root access |
| X11Forwarding | yes | **no** | Reduce attack surface |
| MaxAuthTries | 6 (default) | **3** | Limit auth attempts |
| AuthenticationMethods | (unset) | **publickey** | Explicitly require keys |
| UsePAM | no | **yes** | Enable session accounting |

## Common Pitfalls

- Always test SSH config BEFORE closing current session: `ssh -t <server> 'sshd -t'`
- Keep a backup of original config: `cp /etc/ssh/sshd_config{,.bak}`
- If locked out, use KVM/VNC console or provider rescue mode to revert
- Verify from ANOTHER source IP after hardening to confirm you weren't locked out

---
name: server-maintenance
title: Server Maintenance — Disk, Storage, Background Jobs, Web Deploy
description: Disk space diagnostics, S3/FUSE storage migration, background job management via screen, KVM guest inspection, Hugo/TailwindCSS builds, Caddy subdomain config, and web menu modifications for Linux servers.
when:
  - The user reports "disk full" or "out of space"
  - You need to move large data from local disk to S3 (rclone/rustfs FUSE)
  - The user asks to check what's taking up space on a server
  - You need to run a long file transfer without blocking the conversation
  - You need to inspect or access a KVM guest VM from the host
  - A web page is missing/404 but the config still exists
  - You need to add a link/icon to a JS-rendered web menu
  - You need to find an old version of a hosted website
triggers:
  - 'disk space'
  - 'S3 로 이동'
  - 's3 storage migration'
  - 'check disk usage'
  - 'df -h shows full'
  - 'move to s3'
  - 'kvm vm'
  - 'virsh'
  - 'qemu-agent'
  - '404 recovery'
  - 'web content restore'
  - 'site 백업'
  - 'add icon to menu'
  - 'hugo build'
  - 'tailwindcss'
  - 'caddy subdomain'
  - 'payment.kbizlink'
related_skills:
  - hermes-agent (for free-model configuration via `references/free-models.md`)
---

# Server Maintenance

## Triggers
1. User says "서버 공간 체크", "disk full", "move to S3".
2. You need to identify what's consuming disk space on a Linux server.
3. You need to offload large files to S3 storage (rclone/rustfs FUSE mount).
4. You need to run a long task without blocking (screen).
5. You need to inspect a KVM guest VM from the host.

## Tooling
- `df -h` — instant space check
- `find / -type f -size +500M -exec ls -lh {} \; 2>/dev/null` — find largest files when `du` is too slow
- `docker system df` — Docker disk usage
- `rsync -avh` — copy to S3 FUSE mounts
- `screen -dmS <name> <command>` — background long-running tasks
- `screen -ls` / `screen -S <name> -X hardcopy /tmp/out` — check progress
- `virsh list`, `virsh dominfo`, `virsh domiflist`, `virsh domifaddr`, `virsh qemu-agent-command` — KVM guest inspection

## Workflow

### 1. Quick disk assessment (when `du` would time out)

When the filesystem has too many files for `du -sh /` (hundreds of thousands of files), skip recursive `du` and use targeted commands instead:

```bash
# First: instant overview
df -h

# Largest files (faster than du because find has no aggregation overhead)
find / -not -path "/proc/*" -not -path "/sys/*" -type f -size +500M 2>/dev/null -exec ls -lh {} \; | sort -k5,5 -rh | head -20

# Docker's own accounting
docker system df

# Targeted size checks on known-big directories (ls count as proxy)
for d in /var/log /var/www /root /opt /home; do
  echo "$d: $(find $d -type f 2>/dev/null | wc -l) files"
done
```

### 2. S3/FUSE storage migration

S3 mounts via **rclone** or **rustfs** FUSE (e.g. `/mnt/usadisk-s3`, `/mnt/kali-s3`) are common for offloading data. They appear as local directories but upload asynchronously.

**Safe 2-phase approach:**

```bash
# Phase 1: rsync (copy only — preserves originals)
rsync -avh /source/dir/ /mnt/s3-bucket/

# Phase 2: verify + delete originals in batches
# First, confirm files arrived on S3
diff <(ls /source/dir/) <(ls /mnt/s3-bucket/)

# Then delete confirmed originals
for f in /source/dir/*.mp4; do
  base=$(basename "$f")
  [ -f "/mnt/s3-bucket/$base" ] && rm "$f" && echo "deleted $base"
done
```

**Important:** Never `mv` directly to a FUSE mount — if the move fails mid-way, the original is lost and the upload is incomplete. Always rsync → verify → delete originals.

### 3. Background jobs with screen (when Hermes background process is unreliable)

If `terminal(background=true)` returns `pid: null` or the process is not tracked, use `screen` instead:

```bash
# Start a detached screen session
screen -dmS job-name rsync -avh /source/ /destination/

# Check it's running
screen -ls

# Check progress
screen -S job-name -X hardcopy /tmp/status.txt
cat /tmp/status.txt

# Re-attach (interactive)
screen -r job-name

# Kill when done
screen -S job-name -X quit
```

### 4. KVM guest VM inspection

```bash
# List running VMs
virsh list --all

# Check domain info
virsh dominfo <vm-name>

# Network interfaces
virsh domiflist <vm-name>

# Get IP address
virsh domifaddr <vm-name>

# qemu-guest-agent commands (if agent is installed on guest)
virsh qemu-agent-command <vm-name> '{"execute":"guest-ping"}'
virsh qemu-agent-command <vm-name> '{"execute":"guest-network-get-interfaces"}'
virsh qemu-agent-command <vm-name> '{"execute":"guest-info"}'

# SSH access (if pre-configured)
ssh -o StrictHostKeyChecking=no root@<guest-ip>
```

The `qemu-agent-command` path works **without SSH credentials** — it communicates through the hypervisor's virtio-serial channel. Use this when SSH is blocked or credentials are unknown.

### 5. Cache cleanup (rclone/rustfs especially)

The `rclone`/`rustfs` FUSE driver caches data aggressively in `~/.cache/rclone/`. On a busy server with large transfers, this cache can grow to **30-40 GB** and consume all remaining disk space.

```bash
# Check cache size
du -sh ~/.cache/rclone/
du -sh ~/.cache/rclone/vfs/ ~/.cache/rclone/tmp/ 2>/dev/null

# Safe to clear anytime (rclone recreates it on next access)
rm -rf ~/.cache/rclone/
```

Other caches worth clearing:
```bash
npm cache clean --force   # node.js cache
pip cache purge           # Python cache
uv cache clean            # uv (Rust Python manager)
journalctl --vacuum-time=7d  # system logs, keep 7 days
apt-get clean             # APT package cache
```

**Important:** If rclone/rustfs has active file handles to the cache (e.g., an upload is in progress), clearing the cache may only free a portion of the space — the rest is freed when the process completes.

### 6. Web content recovery — finding & restoring lost pages

Web content served by Caddy or nginx can go missing when directories are deleted but configs still point to them. The content often still exists in backup storage paths.

**Workflow:**

```bash
# Step 1: Check which server is active on port 80/443
ss -tlnp | grep -E ":80\s|:443\s"
# → caddy or nginx

# Step 2: Find the configured web root for the missing path
grep -A3 "vision\|pathname" /etc/caddy/Caddyfile
# or
grep -A3 "location /path" /etc/nginx/sites-enabled/*

# Step 3: Check if the directory exists
test -d /var/www/privseai/vision && echo "EXISTS" || echo "MISSING"

# Step 4: Search backup storage for the same relative path
find /mnt/storage -type d -name "vision" 2>/dev/null
# → /mnt/storage/privseai/vision/  ← found it!

# Step 5: Restore
cp -a /mnt/storage/privseai/vision /var/www/privseai/vision/

# Step 6: Verify
curl -s -o /dev/null -w "HTTP %{http_code}" https://privseai.com/vision/
```

**Common backup paths:** `/mnt/storage/privseai/`, `/mnt/storage/var/www/`, `/mnt/usadisk-s3/`, `/mnt/kali-s3/`.

### 7. Modifying JS-rendered web menus (Caddy/static sites)

Some web portals (e.g., the privseai.com menu system) render their navigation from JavaScript arrays. Adding a link follows this pattern:

1. **Find the menu data file** — typically `menu-data.js` or inline JS arrays in `menu.js`
2. **Look for `SECTIONS`, `DOCK`, `MENU_DATA` arrays** — these hold the items
3. **Create any required SVG icon** — match existing style (48x48 viewBox, white stroke, `#fill="none"`)
4. **Add the entry to the correct section array**
5. **Fix permissions** — `write_file` creates files as `600`; web servers need `644`:
   ```bash
   chmod 644 /var/www/privseai/menu/_shared/icons/new-icon.svg
   ```
6. **Verify** — curl the SVG and the page

```javascript
// Typical entry structure:
{ icon: img("service-name"), label: "Service", href: "https://example.com/path", color: "i-category" }
```

### 8. Finding old/previously hosted website versions

When a site has been replaced by a newer version, look in these locations:

- **Hugo/Jekyll projects** — `find /mnt/storage -name "hugo.toml" -o -name "_config.yml"`
- **Build outputs** — look for `public/`, `_site/`, `dist/` directories alongside the source
- **Docker volumes** — `docker volume ls` then inspect
- **Git repos** — `find /root -name ".git" -type d` then search commit history
- **Wayback Machine** — `https://web.archive.org/web/*/https://example.com/*`
- **S3 storage** — check if old builds were backed up to FUSE mounts

### 10. Hugo + TailwindCSS v4 site build and deploy

For Hugo sites using TailwindCSS v4 (Hugo v0.145+), the build requires the TailwindCSS CLI to be installed:

```bash
# Navigate to Hugo project
cd /path/to/hugo-site

# Install TailwindCSS v4 + plugins (required for Hugo integration)
npm init -y
npm install tailwindcss @tailwindcss/cli @tailwindcss/typography @tailwindcss/forms

# Build with Hugo (TailwindCSS is auto-detected via npx)
hugo --cleanDestinationDir

# Deploy to web root
cp -r public/ /var/www/your-site/
```

**Note:** TailwindCSS v4 uses `@import "tailwindcss"` syntax in `assets/css/style.css`. Hugo v0.145+ integrates via the `css/tailwindcss` function which calls `npx tailwindcss`.

**Common error:** `ERROR TAILWINDCSS: failed to transform "/css/style.css" — binary with name "tailwindcss" not found using npx`

**Fix:** Install `@tailwindcss/cli` package:
```bash
npm install @tailwindcss/cli
```

### 11. Caddy subdomain configuration with auto-SSL

Adding a subdomain to Caddy is straightforward — Caddy handles SSL automatically:

```bash
# Add to /etc/caddy/Caddyfile or an imported file (e.g., /etc/caddy/Caddyfile.kbizhub)
payment.kbizlink.com {
    encode zstd gzip
    root * /var/www/your-site/public
    file_server
}

# Validate config
caddy validate --config /etc/caddy/Caddyfile

# Reload Caddy
systemctl reload caddy
# Or: caddy reload --config /etc/caddy/Caddyfile
```

**What Caddy does automatically:**
- Obtains SSL certificate from Let's Encrypt
- Handles HTTP → HTTPS 308 redirect
- Renews certificates before expiration
- Serves ACME challenge for domain validation

**Verify:**
```bash
# Test HTTPS
curl -s -o /dev/null -w "HTTP %{http_code}\n" https://payment.kbizlink.com/

# Check certificate status
journalctl -u caddy -n 20 | grep -i "certificate\|acme"
```

### 12. SVG icon creation for web menus

When adding icons to JavaScript-rendered menus (like privseai.com's menu system):

```bash
# Create SVG icon (48x48 viewBox, white stroke, no fill)
cat > /var/www/privseai/menu/_shared/icons/payment.svg << 'EOF'
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 48 48" width="48" height="48">
  <rect x="8" y="12" width="32" height="24" rx="3" stroke="white" stroke-width="2.5" fill="none"/>
  <path d="M8 20 L40 20" stroke="white" stroke-width="2.5"/>
  <circle cx="24" cy="28" r="4" stroke="white" stroke-width="2" fill="none"/>
</svg>
EOF

# Fix permissions (write_file creates 600, web needs 644)
chmod 644 /var/www/privseai/menu/_shared/icons/payment.svg

# Add to menu.js SECTIONS array
# Pattern: { icon: img("icon-name"), label: "Label", href: "https://...", color: "i-category" }
```

**Verify:**
```bash
curl -s -o /dev/null -w "HTTP %{http_code} | %{size_download}B\n" https://privseai.com/menu/_shared/icons/payment.svg
```

When a root partition is at **99%** and you need to move everything movable to S3:

1. **Assess** — `df -h /`, `find / -size +500M` (avoid `du` on huge filesystems)
2. **Find big wins** — Docker, videos, `~/.cache/rclone/`, node_modules, logs
3. **Move to S3** — `rsync -avh /source/ /mnt/s3-bucket/` → verify → delete originals
4. **Clear caches** — rclone cache (30GB+ is common), npm, pip
5. **Rotate logs** — journalctl vacuum, apt-get clean
6. **Verify** — `df -h` shows reclaimed space

Typical result: **99% → 79%** (frees 40-50 GB) on a 232G root partition.

## Pitfalls
- **Do NOT use `mv` to move files to a FUSE mount.** If the FUSE process crashes mid-transfer, the file disappears from the source without reaching the destination. Always rsync + verify + delete.
- **`du -sh /` will timeout** on servers with millions of files (containers, node_modules, APT caches, logs). Use `find` with `-size +500M` and `docker system df` instead.
- **S3 FUSE mounts report 0 used** even after uploading terabytes — the FUSE driver only shows local caching metadata. Use `rclone size` or the cloud provider's dashboard for real usage.
- **`virsh console` requires a TTY** — it fails with "Cannot run interactive console without a controlling TTY" in non-interactive SSH/terminal sessions. Use SSH or qemu-agent-command instead.
- **`ls` on a FUSE mount may hang or time out** during active rsync writes. The FUSE driver locks the directory listing while processing large file transfers. Check progress by file-count comparison instead.
- **Background process tracking** in Hermes via `terminal(background=true)` may not work reliably over SSH backends (returns `pid: null`). Fall back to `screen` for critical long-running jobs.
- **Active FUSE handles limit cache cleanup.** When rclone/rustfs has active file handles, `rm -rf ~/.cache/rclone/` only frees a portion of the cache — the rest is released when handles close. Check before/after with `df -h /`.
- **`write_file` creates web assets with 600 permissions** — web servers need world-read (644). Always run `chmod 644 <path>` after creating SVGs, JS, or HTML files under `/var/www/`.
- **TailwindCSS v4 requires `@tailwindcss/cli`** — Hugo v0.145+ calls `npx tailwindcss` to process CSS. If you only install `tailwindcss` without the CLI package, Hugo build fails with "binary with name 'tailwindcss' not found using npx".
- **Caddy subdomain SSL is automatic** — just add the subdomain block to Caddyfile and reload. Caddy handles Let's Encrypt validation, certificate issuance, and renewal without any manual intervention.

## References

- `references/fuse-mount-recovery.md` — FUSE mount transport endpoint recovery ([Errno 107]) and cascading daemon failure loop diagnosis

## Verification
```bash
# Disk space after cleanup
df -h /

# S3 files transferred
ls /mnt/s3-bucket/*.mp4 | wc -l

# Screen sessions still running
screen -ls

# KVM guest alive
virsh domifaddr <vm-name>
```

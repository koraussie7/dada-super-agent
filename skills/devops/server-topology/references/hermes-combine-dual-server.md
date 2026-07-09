# Hermes Combine: Dual-Server Synchronization

After migrating Hermes data from one server to another (see `references/hermes-migration-225-to-110.md`), run this combine procedure to make both Hermes instances fully interchangeable.

## Prerequisites

- Skills, config, memory, profiles already migrated (via rsync from source → target)
- Both servers have Hermes gateway running (terminal.backend: local on both)
- Bidirectional SSH connectivity established (see below)

## Step 1: Establish Bidirectional SSH

### Direction A: Sandbox/Hermes-A → Target/Hermes-B

```bash
# On Hermes-A, add its public key to Hermes-B's authorized_keys
# First check what keys exist on Hermes-A:
ls -la /root/.ssh/id_*.pub

# Usually: id_ed25519.pub or a specific key like id_225to110.pub
# Add to target:
ssh root@<target-ip> -p <port> "echo '$(cat /root/.ssh/id_ed25519.pub)' >> /root/.ssh/authorized_keys"

# Verify:
ssh -o StrictHostKeyChecking=no root@<target-ip> -p <port> "hostname"
```

### Direction B: Target/Hermes-B → Sandbox/Hermes-A

```bash
# On Hermes-A, get Hermes-B's public key and add it:
key=$(ssh root@<target-ip> -p <port> "cat /root/.ssh/id_ed25519.pub")
echo "$key" >> /root/.ssh/authorized_keys

# If target has a non-standard key name:
key=$(ssh root@<target-ip> -p <port> "cat /root/.ssh/<specific-key>.pub")

# Verify from target back to sandbox:
ssh root@<target-ip> -p <port> \
  "ssh -i /root/.ssh/<specific-key> -o StrictHostKeyChecking=no root@<sandbox-ip> -p <sandbox-port> 'hostname'"
```

### SSH Config on Target

Add a config alias on the target so it can easily reach back:

```bash
cat >> /root/.ssh/config << 'EOF'

Host primary
    HostName <sandbox-ip>
    Port <sandbox-port>
    User root
    IdentityFile /root/.ssh/<specific-key>
    StrictHostKeyChecking accept-new
EOF
```

## Step 2: Sync Memory

After migration, the memory files on both servers may have diverged. Sync them to contain identical, consolidated information:

```bash
# Option A: Overwrite target with sandbox's version (if sandbox is primary)
rsync -avz -e "ssh -i <key>" /root/.hermes/memories/MEMORY.md root@<target>:/root/.hermes/memories/
rsync -avz -e "ssh -i <key>" /root/.hermes/memories/USER.md root@<target>:/root/.hermes/memories/

# Option B: Merge both into a consolidated version (recommended after combine)
# Create a single MEMORY.md that references both servers explicitly
# Write the consolidated version to BOTH locations
```

### Consolidated Memory Template

The memory should cover:
- Both servers' specs (OS, kernel, disk, memory, services)
- SSH connectivity details (ports, keys, directions)
- Skills count and profiles on each
- User profile (name, preferences, projects, domains)
- Key project locations

## Step 3: Verify Profiles Match

Both servers should have the same profiles:

```bash
# Compare profiles on each
ls /root/.hermes/profiles/    # Should be identical (e.g. agent-1~4)
```

If they differ, rsync the missing ones:
```bash
rsync -avz -e "ssh -i <key>" /root/.hermes/profiles/ root@<target>:/root/.hermes/profiles/
```

## Step 4: Verify Terminal Backend

Both servers should ideally use `terminal.backend: local` so commands run locally:

```bash
grep -A3 "^terminal:" /root/.hermes/config.yaml
# Expected:
# terminal:
#   backend: local
```

## Step 5: Final Verification

```bash
# From sandbox → target
ssh root@<target> "hostname && whoami && echo 'Skills: $(ls /root/.hermes/skills/ | wc -l)'"

# From target → sandbox (using SSH back)
ssh root@<target> \
  "ssh root@<sandbox> 'hostname && whoami && echo Skills: $(ls /root/.hermes/skills/ | wc -l)'"

# Memory size comparison
echo "Sandbox: $(wc -l < /root/.hermes/memories/MEMORY.md) lines"
ssh root@<target> "wc -l < /root/.hermes/memories/MEMORY.md | awk '{print \"Target: \"\$1\" lines\"}'"
```

## Outcome

After combine:
- Either Hermes instance can be the primary — they share the same skills, memory, profiles, and config
- Bidirectional SSH is established for future maintenance
- Either server can reach the other for diagnostics or data transfer
- If one Hermes goes down, the other can take over with full context

## Pitfalls

- SSH key names may differ between servers — always check `ls /root/.ssh/id_*.pub` before assuming
- If `authorized_keys` already has entries, append don't overwrite: `>>` not `>`
- After adding keys, test BOTH directions before relying on the connection
- Memory files will diverge over time if only one server is actively used — plan periodic syncs
- Changing a profile's config on one server doesn't auto-sync to the other

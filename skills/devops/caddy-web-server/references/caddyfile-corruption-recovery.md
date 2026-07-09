# Caddyfile Corruption Recovery (from sed damage)

When `sed` corrupts the Caddyfile by nesting or duplicating site blocks, recover by reconstructing the file in sections.

## Diagnosis

```bash
# Count occurrences of the corrupted domain — should be 1
grep -c "mydomain.com" /etc/caddy/Caddyfile

# Check for nested blocks (site block inside site block)
sed -n '/^mydomain.com {/,/^}/p' /etc/caddy/Caddyfile
```

## Recovery Steps

1. Identify the line numbers of the uncorrupted sections:
```bash
# Find exact line numbers
grep -n "corrupted-block" /etc/caddy/Caddyfile
grep -n "next-uncorrupted-block" /etc/caddy/Caddyfile

# Extract good sections + reconstruct
head -n <LAST_GOOD_LINE> /etc/caddy/Caddyfile > /tmp/caddy-new

# Insert clean block
cat >> /tmp/caddy-new << 'EOF'
uncorrupted-domain.com {
    tls admin@example.com
    reverse_proxy localhost:225
    encode gzip zstd
}
EOF

# Append everything from the next good block onward
tail -n +<NEXT_GOOD_LINE> /etc/caddy/Caddyfile >> /tmp/caddy-new
```

2. Validate before replacing:
```bash
caddy validate --config /tmp/caddy-new --adapter caddyfile
```

3. Replace and reload:
```bash
cp /tmp/caddy-new /etc/caddy/Caddyfile
caddy fmt --overwrite /etc/caddy/Caddyfile
caddy reload --config /etc/caddy/Caddyfile
```

4. Verify ALL domains:
```bash
for domain in $(grep -E "^[a-z].*\.privseai\.com {" /etc/caddy/Caddyfile | awk '{print $1}'); do
    code=$(curl -sI -o /dev/null -w "%{http_code}" "https://$domain/" 2>/dev/null)
    echo "$domain: $code"
done
```

## Prevention

- **Do NOT use `sed -i` for multi-line Caddyfile edits** — it corrupts the file
- Use separate import files: `echo 'import /etc/caddy/Caddyfile.newdomain' >> /etc/caddy/Caddyfile`
- Or use Python for full-file read/write
- Always `caddy validate --config <file> --adapter caddyfile` before replacing the live config

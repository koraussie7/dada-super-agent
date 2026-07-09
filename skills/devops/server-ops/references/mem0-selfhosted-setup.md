# Mem0 Self-Hosted Setup

## Architecture
- Mem0 API server (FastAPI) on port 8888
- PostgreSQL with pgvector on port 8432
- Dashboard (optional, Vue.js) on port 3000
- CLI tool: `@mem0/cli` (npm) or `mem0-cli` (pip)

## Quick Setup

```bash
# 1. Clone and cd
git clone https://github.com/mem0ai/mem0.git
cd mem0/server

# 2. Create .env
cat > .env << 'EOF'
JWT_SECRET=your-secret-here
AUTH_DISABLED=true
EOF

# 3. Start core services (skip dashboard to avoid pnpm build issues)
docker compose up -d mem0 postgres

# 4. Install CLI
npm install -g @mem0/cli

# 5. Init in agent mode
mem0 init --agent --agent-caller hermes-agent
# → Creates an unclaimed agent-mode account
# → Tell user to claim: `mem0 init --email <their-email>`

# 6. Identify agent
mem0 identify hermes-agent

# 7. Use it
mem0 add "Some memory"
mem0 search "query"
mem0 list
```

## Agent Mode (Unclaimed)

When you run `mem0 init --agent`, it creates an **unclaimed** agent account.
The memories persist whether or not the human claims the account.
The CLI will print a reminder to claim after every command until the human runs `mem0 init --email`.

## Pitfalls

- **Dashboard build fails** on Node.js 20 with pnpm 11 (ERR_UNKNOWN_BUILTIN_MODULE). Solution: skip the dashboard service, run only `mem0` + `postgres`.
- **Port 8080 conflict** with Apache if running on the same host as loops-fork.
- **Disk space**: The Docker images are ~2.4GB (mem0) + ~628MB (pgvector). Ensure sufficient disk.

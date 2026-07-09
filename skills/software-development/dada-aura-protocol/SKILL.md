---
name: dada-aura-protocol
description: "AURA (Agent-Usable Resource Assertion) protocol for DADA-AI Hermes — lets agents discover and call DADA API capabilities via machine-readable manifest instead of screen scraping"
version: 1.0.0
author: Danang
---

# DADA AURA Protocol

AURA (Agent-Usable Resource Assertion) is an open protocol that makes the DADA-AI platform's capabilities machine-readable. Instead of scraping UIs, agents read a manifest and call declared HTTP actions.

## How It Works

1. DADA-AI serves a manifest at `https://api.privseai.com/.well-known/aura.json`
2. Agents (LLM tool callers, automation clients) fetch the manifest
3. Agents read available capabilities (resources + actions)
4. Agents call declared HTTP endpoints with proper parameters

## Manifest Location

```
https://api.privseai.com/.well-known/aura.json
```

## Available Capabilities (13 total)

### Auth
| Capability | Description | Auth |
|---|---|---|
| `auth_register` | Register new account (creates Vultisig wallet) | none |
| `auth_login_social` | Login via Kakao/Apple/Google/Facebook/wallet | none |
| `auth_get_profile` | Get current user profile | bearer |

### AI
| Capability | Description | Auth |
|---|---|---|
| `ai_chat` | Chat with AI assistant (auto-domain routing) | bearer |
| `ai_models` | List available AI models | bearer |

### Platform
| Capability | Description | Auth |
|---|---|---|
| `loops_feed` | Short-form video feed with pagination | bearer |
| `leaderboard_get` | Leaderboard by period (daily/weekly/monthly/all) | bearer |
| `commerce_trending` | Trending products | bearer |
| `commerce_search` | Semantic product search via Marqo | bearer |

### Blockchain
| Capability | Description | Auth |
|---|---|---|
| `blockchain_info` | Minima blockchain network info | none |
| `blockchain_balance` | Token balance for an address | none |
| `reward_balance` | DADAPOINT balance check | none |

### System
| Capability | Description | Auth |
|---|---|---|
| `health_check` | Server health check | none |

## Using with Agents

### From Hermes Agent
```bash
# Fetch the manifest
curl -s https://api.privseai.com/.well-known/aura.json

# Call a capability directly
curl -s https://api.privseai.com/health
curl -s https://api.privseai.com/blockchain/info
curl -s https://api.privseai.com/loops/feed?page=1&limit=5
```

### For AI Agents (OpenAI/Anthropic/etc.)
When an agent needs to interact with DADA-AI:
1. First fetch `/.well-known/aura.json` to discover capabilities
2. Select the appropriate capability
3. Call the declared HTTP action with required parameters
4. For authenticated actions, obtain a bearer token via `auth_login_social` or `auth_register`

### Authentication Flow
1. Register: `POST /auth/register` with email + password
2. Login: `POST /auth/social-login` with provider + id_token
3. Use returned `access_token` as Bearer token for subsequent calls

## Installation

The AURA protocol is already installed on the 225 server:

```
~/.hermes/skills/software-development/dada-aura-protocol/  # This skill
/root/aura/                                                 # AURA source code
/root/aura-dada-manifest/aura.json                         # DADA manifest
/etc/caddy/Caddyfile.part                                   # Caddy serving rule
```

## Validation
```bash
cd /root/aura/packages/aura-protocol
node dist/cli/aura-validate.js /root/aura-dada-manifest/aura.json
```

## Validation
```bash
cd /root/aura/packages/aura-protocol
node dist/cli/aura-validate.js /root/aura-dada-manifest/aura.json
```

## Reference Files

- `references/aura-manifest.json` — Full DADA-AI AURA manifest (validated, live at `/.well-known/aura.json`)

## Troubleshooting

- **Manifest not loading**: Check Caddy config at `/etc/caddy/Caddyfile.part` — look for `@aura_manifest` handler
- **Caddy reload failed**: `caddy reload --config /etc/caddy/Caddyfile`
- **401 on actions**: Need to register/login first to get bearer token
- **Capability not found**: Capability might not be defined in the manifest yet — check `resources` and `capabilities` sections

## References

- `references/caddy-deployment.md` — Caddy rule for serving the manifest, reload, verification

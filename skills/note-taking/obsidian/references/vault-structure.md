# Recommended Vault Structure for Hermes Agent Memory

When using Obsidian as Hermes' primary knowledge source, organize the vault with these conventions.

## Directory Layout

```
📁 obsidian-vault/
├── 📁 Hermes Memory/           ← Agent's durable knowledge base
│   ├── 📄 메모리 (Memory).md        System config, sync, tokens
│   ├── 📄 사용자 프로필 (User Profile).md  User preferences, API keys
│   ├── 📄 프로젝트 (Projects).md     All projects with [[wikilinks]]
│   └── 📄 서버 인프라 (Server Infra).md  IPs, ports, services
│
├── 📁 DADA-AI/                 ← Project-specific notes
│   ├── 📄 Plan.md
│   ├── 📄 Changelog.md
│   └── 📄 Obsidian Vault - App 연동 계획.md
│
├── 📁 TeamChat/
│   └── ...
│
└── 📄 README.md                ← Vault intro + sync info
```

## Naming Conventions

- **Filenames**: Korean (main) + English (parenthetical) — e.g. `메모리 (Memory).md`
- **Cross-references**: Use `[[wikilinks]]` to connect related notes
- **Date format**: `YYYY-MM-DD` in content (ISO 8601)
- **Headers**: `# Title` for main, `## Section` for subsections

## Content Standards

| Note | Content | Style |
|------|---------|-------|
| Memory.md | Environment facts, sync config, tokens, Caddy rules, cross-agent workspace | Bullet lists, code blocks for config |
| User Profile.md | Danang's name, language, preferences, API keys, project list | Short sections, `✅`/`❌` for preferences |
| Projects.md | All projects with status, ports, links | Per-project `##` section with tables |
| Server Infra.md | IPs, ports, PM2 IDs, Caddy routes, filesystem paths | Tables, code blocks |

## Maintenance Rules

1. **Update when** a new service is deployed, port changes, or user preference shifts
2. **Scan before** answering any user query (user preference: always scan first)
3. **New info from user** → add to relevant note immediately during the session
4. **Dead info** → prefix with `~~DEPRECATED~~` or remove

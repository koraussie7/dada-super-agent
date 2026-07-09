# Logseq + Obsidian Shared Vault

Logseq and Obsidian can share the same markdown vault. Both use markdown files, so a single directory works for both.

## Setup

```
~/obsidian-vault/          ← Same directory for both apps
├── pages/                 ← Logseq pages directory
├── journals/              ← Logseq daily journals
├── logseq/config.edn      ← Logseq settings
├── 02-AI-모델/            ← Obsidian folder structure (any top-level dirs)
├── ...                    ← Both apps read/write all .md files
└── .gitignore             ← Exclude logseq/.recycle*, bak/, etc.
```

## Logseq Config

Create `~/obsidian-vault/logseq/config.edn`:

```clojure
{:journal/file-name-format "yyyy-MM-dd"
 :journal/page-title-format "MMM dd, yyyy"
 :preferred-date-format "yyyy-MM-dd"}
```

## Headless Logseq MCP Bridge

For AI agent access to the Logseq-vault without running the Logseq desktop app:

**Script:** `/root/scripts/logseq-bridge.py`

### Available Tools

| Tool | Purpose | Example |
|------|---------|---------|
| `search` | Full-text search across all vault .md files | `{"query":"AI agent","max_results":5}` |
| `list_pages` | List all pages (excludes journals) | `{}` |
| `list_journals` | List recent journal entries | `{"days":30}` |
| `read_page` | Read a file by vault-relative path | `{"path":"02-AI-모델/note.md"}` |
| `create_page` | Create a new page with content | `{"name":"topic","content":"notes..."}` |
| `append_block` | Append a Logseq-style block (with `id::`) | `{"path":"pages/topic.md","block_text":"new block"}` |
| `today_journal` | Get or create today's journal entry | `{}` |
| `tag_query` | Query pages by tag | `{"tag":"AI"}` |
| `vault_stats` | Vault statistics | `{}` |

### Usage

```bash
# Direct mode
/root/scripts/logseq-bridge.py search '{"query":"keyword"}'
/root/scripts/logseq-bridge.py stats

# MCP stdio mode
echo '{"tool":"search","args":{"query":"keyword"}}' | /root/scripts/logseq-bridge.py mcp
```

## Key Differences from Obsidian MCP

| Aspect | Obsidian MCP (filesystem) | Logseq MCP (bridge) |
|--------|--------------------------|---------------------|
| Tool scope | File-level (read/write/search) | Semantic (blocks, journals, tags) |
| Search | grep/glob based | Full-text across entire vault |
| Write | Raw markdown | Block-aware (`id::` generation) |
| Journal | Manual file create | `today_journal` auto-creation |
| Metadata | Frontmatter read | Frontmatter + tag extraction |

## Pitfalls

- **Same file, different conventions**: Logseq uses `((block-id))` for block references; Obsidian uses `^block-id`. Both work in markdown but cross-app navigation is limited.
- **Simultaneous editing**: Don't edit the same file in both apps at once — use git or sync tool.
- **logseq/ directory**: Logseq creates `logseq/` in the vault root. Add to `.gitignore` if using git.
- **No edge-to-edge sync**: The bridge reads/writes files directly. If the desktop Logseq app also writes, the bridge picks up changes on next call.

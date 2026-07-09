# Obsidian Vault MCP Access

Connect Hermes Agent to an Obsidian vault directory using the filesystem MCP server, enabling the agent to read, write, search, and manage note files directly.

## Configuration

Add to `~/.hermes/config.yaml`:

```yaml
mcp_servers:
  obsidian-fs:
    command: "npx"
    args: ["-y", "@modelcontextprotocol/server-filesystem", "/path/to/obsidian-vault"]
    timeout: 30
```

Replace `/path/to/obsidian-vault` with the absolute path to your vault.

## Available Tools (after restart)

Once Hermes restarts, tools register with the `mcp_obsidian-fs_` prefix:

| Tool | Purpose |
|------|---------|
| `mcp_obsidian-fs_read_text_file` | Read a note's full content |
| `mcp_obsidian-fs_write_file` | Create or overwrite a note |
| `mcp_obsidian-fs_edit_file` | Line-based edits (git-style diff return) |
| `mcp_obsidian-fs_list_directory` | List files in a vault directory |
| `mcp_obsidian-fs_directory_tree` | Recursive vault tree view |
| `mcp_obsidian-fs_search_files` | Glob-pattern search across vault |
| `mcp_obsidian-fs_move_file` | Rename or relocate notes |
| `mcp_obsidian-fs_create_directory` | Create new vault subdirectories |
| `mcp_obsidian-fs_get_file_info` | File metadata (size, mod time) |
| `mcp_obsidian-fs_list_allowed_directories` | Verify server's path boundary |

## Verification

Test the server directly before restarting Hermes:

```bash
echo '{"jsonrpc":"2.0","id":1,"method":"tools/list"}' | \
  timeout 10 npx -y @modelcontextprotocol/server-filesystem /path/to/obsidian-vault
```

Expected: a JSON response listing the 10+ tool definitions above.

## Pitfalls

- **Restart required**: Adding/modifying `mcp_servers` takes effect on Hermes restart (`/reset` in chat is not enough — the whole agent process must restart).
- **Path must exist**: The vault directory must already exist on disk. The server does not create it.
- **Single-root restriction**: The filesystem MCP server exposes only the specified directory tree. Subdirectories are accessible; parent directory traversal is blocked.
- **No Obsidian-specific parsing**: This is a generic filesystem MCP — it treats `.md` files as plain text. It does not understand frontmatter, wikilinks, tags, or Obsidian's internal data model.
- **For Obsidian-aware operations**: Use `obsidian-mcp` (npm package) instead — it requires a valid `.obsidian/` config directory inside the vault. Initialize it by opening the folder in Obsidian Desktop at least once, or manually create the `.obsidian/` directory structure.

## Usage in Session

After restart, ask the agent directly:

> "List the files in my Obsidian vault"
> "Read the note called 'daily/2026-05-19.md'"
> "Search for any notes about MCP in my vault"
> "Create a new note called 'projects/new-idea.md' with content..."

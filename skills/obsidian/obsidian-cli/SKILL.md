---
name: obsidian-cli
description: Interact with Obsidian vaults using the Obsidian CLI to read, create, search, and manage notes, tasks, properties, and more. Requires Obsidian to be running. Also supports plugin/theme development (reload, JavaScript eval, screenshots, DOM inspection). Use when the user asks to interact with their Obsidian vault from the command line, e.g., create/read/search notes, manage tasks, or develop/debug Obsidian plugins.
---

# Obsidian CLI

Use the `obsidian` CLI to interact with a running Obsidian instance. Requires Obsidian to be open.

## Command reference

Run `obsidian help` to see all available commands. Full docs: https://help.obsidian.md/cli

## Syntax

**Parameters** take a value with `=`. Quote values with spaces:

```bash
obsidian create name="My Note" content="Hello world"
```

**Flags** are boolean switches with no value:

```bash
obsidian create name="My Note" silent overwrite
```

For multiline content use `\n` for newline and `\t` for tab.

## File targeting

- `file=<name>` — resolves like a wikilink (name only, no path/extension)
- `path=<path>` — exact path from vault root, e.g. `folder/note.md`

## Vault targeting

Commands target the most recently focused vault by default. Use `vault=<name>` to target a specific vault:

```bash
obsidian vault="My Vault" search query="test"
```

## Common patterns

```bash
# Read
obsidian read file="My Note"

# Create
obsidian create name="New Note" content="# Hello" template="Template" silent

# Append
obsidian append file="My Note" content="New line"

# Search
obsidian search query="search term" limit=10

# Daily notes
obsidian daily:read
obsidian daily:append content="- [ ] New task"

# Properties
obsidian property:set name="status" value="done" file="My Note"

# Tasks
obsidian tasks daily todo

# Tags
obsidian tags sort=count counts

# Backlinks
obsidian backlinks file="My Note"
```

Use `--copy` to copy output to clipboard. Use `silent` to prevent files from opening. Use `total` on list commands to get a count.

## Plugin development

### Develop/test cycle

```bash
# 1. Reload plugin after changes
obsidian plugin:reload id=my-plugin

# 2. Check for errors
obsidian dev:errors

# 3. Verify visually
obsidian dev:screenshot path=screenshot.png
obsidian dev:dom selector=".workspace-leaf" text

# 4. Check console output
obsidian dev:console level=error
```

### Additional developer commands

```bash
# Run JavaScript in app context
obsidian eval code="app.vault.getFiles().length"

# Inspect CSS
obsidian dev:css selector=".workspace-leaf" prop=background-color

# Toggle mobile emulation
obsidian dev:mobile on
```

Run `obsidian help` for additional developer commands (CDP, debugger controls).

## Reference

- [Obsidian CLI Docs](https://help.obsidian.md/cli)
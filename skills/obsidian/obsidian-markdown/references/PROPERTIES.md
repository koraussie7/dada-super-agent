# Properties Reference

## Property Types

| Type | Format | Example |
|------|--------|---------|
| Text | Unquoted or quoted string | `author: John` |
| Number | Numeric | `price: 29.99` |
| Boolean | `true` or `false` | `done: true` |
| Date | `YYYY-MM-DD` or `YYYY-MM-DD HH:mm:ss` | `due: 2024-01-31` |
| Time | `HH:mm:ss` | `deadline: 17:00:00` |
| List | Array or inline | `tags: [project, active]` |

## Default Properties

- **`tags`** — Searchable labels used in graph view and searches
- **`aliases`** — Alternative names for note, used when suggesting links
- **`cssclasses`** — CSS class names applied when viewing the note

### Tags Syntax

In frontmatter:
```yaml
tags:
  - project
  - nested/tag/subtag
```

Or inline:
```yaml
tags: [project, nested/tag/subtag]
```

**Important**: Tag names in frontmatter should not include the `#` prefix. Tags can contain letters, numbers (not as first character), underscores, hyphens, and forward slashes.

### Aliases

```yaml
aliases:
  - Alternative Name
  - Another Name
```

Or inline:
```yaml
aliases: [Alt Name, Another Name]
```

## Custom Properties

Any YAML property is valid. Common custom properties:

```yaml
---
created: 2024-01-15
modified: 2024-01-20
status: in-progress
author: John
category: research
---
```

Properties can be viewed in Obsidian's Properties view and used in queries, searches, and Bases.

## Nested Properties

```yaml
---
metadata:
  author: John
  version: 2
  reviewed: true
---
```

Nested properties are accessible via dot notation in queries: `metadata.author`.

## Property Visibility

Properties can be toggled between visible and hidden in Obsidian's Properties view. Hidden properties remain in the frontmatter but are not displayed by default.
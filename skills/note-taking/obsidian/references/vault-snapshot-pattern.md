# Vault Snapshot Pattern: Organize Server Content for Laptop

## When to Use

The Obsidian vault is on the server but Syncthing/WebDAV sync to the laptop is **not yet connected** (device unpaired, first-time setup incomplete, laptop offline). The user wants to see organized content on their laptop.

## Pattern

Create a **categorized snapshot folder** inside the server vault itself. The folder structure:
- Can be organized with numbered categories for clean Obsidian display
- Will sync automatically once the sync bridge is established
- Preserves the original vault layout (Hermes still finds its files)

## Folder Structure Template

```
📦 서버볼트-스냅샷/           ← Root snapshot folder (emojis for visual distinctiveness)
├── 📁 01-프로젝트/
│   ├── 📁 DADA-AI/           ← Project-specific docs
│   ├── 📁 Liberty-Market/
│   └── 📁 드롭쉬핑/
├── 📁 02-인프라-메모리/       ← Server infra, system memory, user profile
├── 📁 03-프로젝트-현황/       ← Live project tracking
├── 📁 04-보안분석/           ← CVE research, security audits (copied RealMythos dir)
├── 📁 05-세션아카이브/       ← Hermes session logs
└── README.md                 ← Explains structure + sync instructions
```

## Numbering Convention

Use `01-`, `02-`, `03-` prefixes so Obsidian sorts folders alphabetically (and thus in logical order) without needing manual drag-and-drop.

## README Contents

The snapshot folder should include a README.md with:
1. **Source** — which server/vault generated this
2. **Structure explanation** — what each category contains
3. **Sync instructions** — the server's Syncthing Device ID for pairing
4. **WebDAV fallback URL** (if applicable)

## Category Mapping Rules

| Category | Source content | Example files |
|----------|---------------|---------------|
| 01-프로젝트 | DADA-AI/, Liberty-Market files, dropshipping docs | `2026-05-17 DADA-AI Obsidian 전체 분석 보고서.md` |
| 02-인프라-메모리 | Hermes Memory/ infra, memory, profile | `서버 인프라 (Server Infra).md`, `메모리 (Memory).md` |
| 03-프로젝트-현황 | Large live-tracking documents | `프로젝트 (Projects).md` (334 lines) |
| 04-보안분석 | RealMythos/ or any CVE research dir | `CVE-2018-13006.md`, `CVE-Analysis-Pipeline.md` |
| 05-세션아카이브 | Hermes Sessions/ logs | `_INDEX.md`, `*.jsonl` |

## Pitfalls

- ⚠️ **Snapshot is a copy, not a move** — keep original files in place so Hermes continues finding them
- ⚠️ **Session logs can be large** — JSONL files may get truncated on Obsidian mobile; consider excluding them or keeping only `_INDEX.md`
- ⚠️ **Syncthing Device ID is per-server-instance** — regenerating Syncthing config invalidates the ID. Hard-code the current ID from `~/.config/syncthing/config.xml`
- ⚠️ **Korean folder names work in Obsidian** — but avoid trailing spaces or special chars that confuse filesystem

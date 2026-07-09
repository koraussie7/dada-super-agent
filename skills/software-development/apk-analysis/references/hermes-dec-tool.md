# hermes-dec — Quick Reference

**Repo**: https://github.com/P1sec/hermes-dec

## Installation
```bash
git clone --depth 1 https://github.com/P1sec/hermes-dec.git
cd hermes-dec
pip install --break-system-packages -e .
```

## CLI Tools

| Command | Purpose |
|---------|---------|
| `hbc-file-parser <bundle>` | Parse file metadata (magic, version, string table offset) |
| `hbc-disassembler <bundle>` | Disassemble to bytecode listing (string IDs + instructions) |
| `hbc-decompiler <bundle> <output.js>` | Full JS source decompilation |

## Supported Bytecode Version
Tested with Hermes bytecode v96 (APK version 3.0.1 of MMP).

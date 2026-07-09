# Disk Analysis Example Session

This is a reference example from a real disk analysis session (2026-05-26).
Use as a pattern for structure and reporting style.

## Initial State
- Filesystem: /dev/vda1
- Total: 232G
- Used: 226G (98%)
- Available: 6.4G

## Analysis Results (Top Consumers)

| Path | Size | Category |
|------|------|----------|
| /root | 74G | Home + caches |
| /var | 23G | Docker/containerd |
| /usr | 20G | System |
| /opt | 11G | Projects (peertube-fork) |
| /home | 9.6G | User data |
| /snap | 4G | Snap packages |

## /root Breakdown (74G)

### Visible directories
| Path | Size | Notes |
|------|------|-------|
| srt-generator | 5.0G | ML project with venv |
| youtube_shorts | 1.8G | - |
| liberty-reach | 1.7G | - |
| DADA-AI | 1.6G | - |
| loops-fork | 817M | Docker app |
| Minima | 622M | Blockchain node |

### Hidden directories (the real culprits)
| Path | Size | Risk | Notes |
|------|------|:----:|-------|
| .gradle | 16G | 🔴 | caches 13G, wrapper 2.8G |
| .cache | 10G | 🔴 | uv 5.6G (230 archives!), pip 2.3G |
| .hyperspace | 8.2G | 🟡 | AIOS node data |
| .local | 6.6G | 🟡 | pnpm 3.7G, hyperspace bins 2.7G |
| .ollama | 4.4G | 🟢 | LLM models (stable) |
| .hermes | 4.4G | 🟡 | state.db 382MB, growing |
| .pub-cache | 2.5G | 🟢 | Dart cache (stable) |
| .rustup | 1.8G | 🟢 | Rust toolchain (stable) |
| .npm | 1.4G | 🟢 | Node cache (stable) |

## Docker Analysis
```
docker system df:
  Images:       15 active, 11.59GB (0B reclaimable)
  Containers:   15 active, 7.348MB
  Volumes:      5 total, 3 active, 311.4MB (215.4MB reclaimable)
  Build Cache:  18 entries, 620.8MB (0B reclaimable)
```

Actual disk (more accurate):
- /var/lib/docker/rootfs/overlayfs: 7.4G
- /var/lib/containerd/io.containerd.snapshotter.v1.overlayfs: 8.2G
- /var/lib/containerd/io.containerd.content.v1.content: 2.9G

## Large Recent Files (24h, >50MB)
Major pattern: CUDA library duplication across multiple uv archive versions.
- libcublasLt.so.13: 541MB × 3 copies
- libtriton.so: 470MB × 3 copies
- libtorch_cuda.so: 462MB × 3 copies
- libtorch_cpu.so: 447MB × 3 copies

## Key Insight: UV Cache Explosion
- UV caches **entire archive versions** of each library per venv
- CUDA libraries (nvidia/, torch/, triton/) are each 500MB+ and get duplicated
- 230 archive directories means gigabytes of waste
- `uv cache prune` is safe; `rm -rf /root/.cache/uv` is nuclear option
- Unlike pip, uv uses hardlinks but CUDA .so files don't deduplicate well

### Critical Nuance: uv cache prune vs visible size
- **`uv cache prune` removed 30,256 files (5.0GiB)** ✓
- **BUT `du -sh /root/.cache/uv` still showed 5.6G** (only 0.1G decrease)
- **Archive directory count: 230 → 229** (prune removes deep redundant files, not archive dirs)
- **Real disk freed: `df` showed 226G → 224G** (2G, including pip purge)
- **Why?** UV uses reflinks/hardlinks internally. `du` counts logical (apparent) size of all hardlink references. `df` shows actual freed blocks. **Always trust `df` before/after, not `du` on uv cache dir.**

### Hidden Space Consumer: Pip HTTP Cache Body Files
- `/root/.cache/pip/http-v2/` contains `.body` files — partial/aborted pip downloads
- Observed: single `.body` file was 366MB (a failed PyTorch download that never completed)
- These accumulate over time and are not cleaned by regular operations
- `pip cache purge` handles these correctly (observed: 2.3G → 24M)

## Strategic Conclusion from this Session

**The cache is not trash — it regenerates.**

After cleaning ~6G (pip 2.3G, Gradle old versions 4.8G, npm+apt+journald), the disk went from 98%→95%. But the remaining 220G (95%) includes:
- UV cache (5.6G) — recreates on every venv creation
- Docker (19G) — all active, can't prune
- Gradle (11G) — grows on builds
- Hyperspace (8.2G) — continuous blockchain growth

**Verdict:** Cleanup buys 1-2 weeks at most. Disk upgrade (240G→500G+) is the real fix for this server profile. The user's reaction was correct: "지금 지운게 전혀 필요없는게 아니자나" (what we deleted isn't completely unnecessary — it's cache that will regenerate).

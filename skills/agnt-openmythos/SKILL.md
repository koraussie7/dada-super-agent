---
name: agnt-openmythos
description: Hermes+OpenMythos integration bridge — run OpenMythos as OpenAI-compatible backend for Hermes. Use when working with the integration at ~/agnt.harness-hermes-skill-OpenMythos/
---
# Hermes × Mythos Integration

Unified monorepo: Hermes + OpenMythos Recurrent-Depth Transformer.

## What It Does
- `mythos/` — OpenMythos model code (PyTorch)
- `integration/mythos_backend.py` — FastAPI server exposing Mythos as OpenAI-compatible endpoint on port 8765
- Hermes can use it as a model backend

## Important
- OpenMythos has NO pre-trained weights — model starts with random weights
- Training is required before meaningful conversation
- See ~/agnt.harness-hermes-skill-OpenMythos/ for details

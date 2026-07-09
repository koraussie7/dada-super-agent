# CAI (Cybersecurity AI) — Framework Reference

## Overview

[CAI](https://github.com/aliasrobotics/cai) is an open-source Python framework for AI-powered security automation (8.6k stars). It supports 300+ AI models and provides built-in tools for reconnaissance, exploitation, vulnerability discovery, and privilege escalation.

## Installation (Debian/Ubuntu with externally-managed Python)

Python 3.11+ is required. The system Python on Ubuntu 24.04 is externally managed (PEP 668), so install in a virtual environment:

```bash
# Create a dedicated venv
python3 -m venv /opt/cai-env

# Install the framework
/opt/cai-env/bin/pip install cai-framework

# Optional: symlink for convenience
ln -sf /opt/cai-env/bin/cai /usr/local/bin/cai
```

**Disk impact:** ~650 MB (dependencies include litellm, transformers, matplotlib, mkdocs).

## Usage

CAI requires an API key for the AI model backend. Set it as an environment variable before running:

```bash
export OPENAI_API_KEY="sk-..."
export ANTHROPIC_API_KEY="sk-..."
/opt/cai-env/bin/cai
```

### Key Commands (Interactive REPL)

| Command | Description |
|---------|-------------|
| `/agent list` | List available security agents |
| `/agent select [NAME]` | Switch to specific agent |
| `/model [NAME]` | Change AI model |
| `/workspace set [NAME]` | Set workspace directory |
| `/shell [CMD]` or `$` | Execute shell commands from within CAI |
| `/compact` | AI-powered conversation summary |
| `/history` | View conversation history |

### Non-Interactive Mode

```bash
# List available agents
/opt/cai-env/bin/cai /agent list

# Run a specific command (TLDR-style)
/opt/cai-env/bin/cai /agent select default /model claude-sonnet-4
```

## Security Use Cases

- Vulnerability scanning automation
- Log analysis with AI reasoning
- Bug bounty reconnaissance
- CTF challenge solving
- Prompt injection testing

## Links

- GitHub: https://github.com/aliasrobotics/cai
- Website: https://aliasrobotics.com/cybersecurityai.php
- arXiv paper: https://arxiv.org/pdf/2504.06017

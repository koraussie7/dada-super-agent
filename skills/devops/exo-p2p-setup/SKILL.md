---
name: exo-p2p-setup
description: Set up and configure the exo-explore/exo P2P framework for distributed AI agent clusters across heterogeneous environments (Linux, macOS, Windows).
tags: [p2p, exo, ai, distributed-inference, rate-limit, docker, go, nodejs, rust, nvm, uv]
---

# Exo P2P Setup and Configuration

This skill provides a comprehensive guide for setting up `exo-explore/exo` (https://github.com/exo-explore/exo) across heterogeneous environments (Linux servers, macOS machines, Windows laptops) to create a distributed AI agent cluster. This setup is particularly useful for overcoming AI API rate limits by distributing inference tasks and for running models larger than a single device can handle.

## Project Overview

`exo` automatically discovers devices, supports topology-aware model parallelization (Tensor Parallelism), integrates with MLX (especially for Apple Silicon), and provides OpenAI, Claude, and Ollama API compatibility. It includes a built-in dashboard.

## Prerequisites Installation (Linux - 225 Server Example)

Follow these steps on each Linux machine (e.g., your 225 server) that will participate in the `exo` cluster.

### 1. Go Language Runtime Installation (Version 1.25.7+ required)

`exo` requires Go 1.25.7 or higher. If your system's `apt` package provides an older version (e.g., 1.22.x), you must manually update it.

**Installation Steps:**

1.  **Remove existing Go (if apt-installed):**
    ```bash
    sudo apt remove -y golang-go
    ```
2.  **Download and Install latest stable Go (e.g., 1.25.7):**
    ```bash
    wget https://go.dev/dl/go1.25.7.linux-amd64.tar.gz
    sudo rm -rf /usr/local/go # Clear any old manual installation
    sudo tar -C /usr/local -xzf go1.25.7.linux-amd64.tar.gz
    rm go1.25.7.linux-amd64.tar.gz
    ```
3.  **Set PATH environment variable:** Add Go's binary directory to your PATH. This should be added to `~/.profile` or `~/.bashrc` and sourced. For immediate use in the current terminal session, run:
    ```bash
    export PATH=$PATH:/usr/local/go/bin
    source ~/.profile # or ~/.bashrc
    ```
4.  **Verify installation:**
    ```bash
    go version
    ```

### 2. Node.js and npm Installation (via NVM - Recommended for Linux)

System package managers (`apt`) can sometimes cause dependency conflicts with `npm`. Using `nvm` (Node Version Manager) is recommended to manage Node.js and `npm` in a user-isolated environment.

**Installation Steps:**

1.  **Install NVM:**
    ```bash
    curl -o- https://raw.githubusercontent.com/nvm-sh/nvm/v0.39.1/install.sh | bash
    ```
2.  **Activate NVM (for current session):**
    ```bash
    export NVM_DIR="$HOME/.nvm"
    [ -s "$NVM_DIR/nvm.sh" ] && . "$NVM_DIR/nvm.sh"
    [ -s "$NVM_DIR/bash_completion" ] && . "$NVM_DIR/bash_completion"
    ```
3.  **Install Node.js (LTS version) and npm:**
    ```bash
    nvm install --lts
    nvm use --lts
    ```
4.  **Verify installation:**
    ```bash
    node -v
    npm -v
    ```

### 3. `uv` (Python Dependency Manager) Installation

`uv` is used by `exo` for Python dependency management.

**Installation Steps:**

1.  **Install `uv`:**
    ```bash
    curl -LsSf https://astral.sh/uv/install.sh | sh
    ```
2.  **Ensure `uv` is in PATH:** The installer typically adds `~/.local/bin` to PATH. If not, add `export PATH=$PATH:~/.local/bin` to your `~/.profile`.

### 4. Rust Toolchain Installation

`exo` requires Rust for building bindings, specifically the `nightly` toolchain.

**Installation Steps:**

1.  **Install Rust (via `rustup`):**
    ```bash
    curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh -s -- -y
    ```
2.  **Install `nightly` toolchain:** This step can take significant time; use a longer timeout if running in an automated environment.
    ```bash\n    rustup toolchain install nightly
    ```

## Exo Installation and Run

Once all prerequisites are installed on your Linux machine:

1.  **Clone the `exo` repository:** If not already cloned, clone it into a suitable directory (e.g., `/opt/exo` or `~/exo`).
    ```bash
    git clone https://github.com/exo-explore/exo.git
    cd exo
    ```
2.  **Build the dashboard:** This step requires `npm`.
    ```bash
    cd dashboard && npm install && npm run build && cd ..
    ```
3.  **Run `exo`:** This command will download and build Python/Rust dependencies and then start the `exo` service. It can take a very long time (e.g., 10-30 minutes or more) during the initial run.

    **For initial setup (long-running):** Use a background process with a very long timeout and notification to avoid blocking your session.
    ```python
    print(default_api.terminal(background=True, command="cd /path/to/exo && uv run exo", notify_on_complete=True, timeout=1800))
    ```

    ⚠️ **Pitfall**: The first `uv run exo` downloads CPython 3.13 and dozens of Python packages (tokenizers, transformers, numpy, playwright, nodejs-wheel-binaries, etc.) on first run. With a 600-second foreground timeout, it WILL fail. Use background mode with 1800s timeout minimum. Even in background, the process may silently exit if the session watching it times out — verify with `process(action='poll')` after a delay, or check `http://localhost:52415` when you expect it to be running.

    **For subsequent runs:** If `exo` needs to be restarted and dependencies are already built, it will start much faster. You can run it in the foreground or background as needed.
    ```bash
    cd /path/to/exo && uv run exo
    ```

**Verification:** After `exo` starts, its dashboard and API will be available at `http://localhost:52415`.

## Heterogeneous Environment Notes

*   **macOS (MacBook, Mac Mini):** Refer to `exo`'s `README.md`'s "Run from Source (macOS)" or "macOS App" sections. Consider installing via `brew install --cask exo` for the app, and enabling RDMA for Thunderbolt 5-enabled Macs.
*   **Windows (Laptop):** `exo`'s `README.md` doesn't explicitly detail "Run from Source (Windows)". You might need to set up Python, uv, and Rust manually. GPU support on Windows might require custom builds or may not be fully supported by MLX backend at this time. It's likely to run on CPU mode on Windows.

## Rate Limit Overcoming Strategy with Exo

`exo` provides a robust foundation for overcoming AI API rate limits:

*   **Distributed API Endpoints:** Each `exo` node exposes OpenAI, Claude, and Ollama compatible APIs. By routing agent requests to different `exo` nodes (e.g., using a load balancer or a smart client), you can distribute API calls across multiple external API keys or local LLM instances.
*   **Topology-Aware Auto Parallel:** `exo` automatically shards models across available devices, increasing effective inference capacity and potentially reducing the need for external API calls for larger models.
*   **P2P Caching:** Implement caching mechanisms within your agent workflow that leverage the distributed nature of `exo`. Frequently accessed LLM responses can be cached across the cluster.
*   **Orchestration and Queueing:** Build an orchestration layer on top of `exo` that intelligently queues requests and dispatches them to available `exo` nodes, ensuring that individual API rate limits are not breached.
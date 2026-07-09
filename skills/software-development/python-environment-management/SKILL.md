---
name: python-environment-management
description: >
  How to manage Python dependencies, virtual environments (venv), and common
  `externally-managed-environment` issues when running scripts with Hermes Agent.
  Includes `pip install` workarounds and shebang modifications for scripts.
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux]
metadata:
  hermes:
    tags: [python, environment, venv, pip, dependencies, troubleshooting, scripts]
    related_skills: []
---

# Python Environment Management

When running Python scripts with Hermes Agent, especially in environments where `pip install` directly to the system Python is prevented by PEP 668 (e.g., "externally-managed-environment" errors), follow this workflow.

## Problem: `externally-managed-environment` error

Attempting `pip install <package>` often results in:
```
error: externally-managed-environment
× This environment is externally managed
╰─> To install Python packages system-wide, try apt install
    python3-xyz, where xyz is the package you are trying to
    install.
...
```
This means you cannot directly install Python packages into the system's default Python interpreter.

## Solution: Create and Use a Virtual Environment (venv)

The recommended approach is to create a Python virtual environment (`venv`) for your script, install its dependencies there, and then ensure your script uses that virtual environment's Python interpreter.

### Workflow:

1.  **Create a Virtual Environment**:
    Create a `venv` in a sensible location, often within your project or script directory.
    ```bash
    python3 -m venv /path/to/your/venv_name
    ```
    *Example:* `/root/.hermes/scripts/venv_my_script`

2.  **Install Dependencies into the Virtual Environment**:
    Use the `pip` from your newly created `venv` to install required packages.
    ```bash
    /path/to/your/venv_name/bin/pip install <package_name>
    ```
    *Example:* `/root/.hermes/scripts/venv_my_script/bin/pip install paramiko requests`

3.  **Update Your Python Script's Shebang**:
    Modify the first line (shebang) of your Python script to point directly to the Python interpreter within your virtual environment. This ensures the script is always executed with the correct environment.
    ```python
    #!/path/to/your/venv_name/bin/python
    # Your script content starts here
    ```
    *Example (using `patch` tool):*
    ```python
    print(default_api.patch(
        path="/path/to/your/script.py",
        old_string="#!/usr/bin/env python3", # Or other existing shebang/first line
        new_string="#!/root/.hermes/scripts/venv_my_script/bin/python"
    ))
    ```
    If your script doesn't have a shebang, you might need to add it, or directly call the script using the venv's python:
    ```bash
    /path/to/your/venv_name/bin/python /path/to/your/script.py
    ```

4.  **Ensure Script is Executable**:
    Make sure your script has execute permissions.
    ```bash
    chmod +x /path/to/your/script.py
    ```

5.  **Configure Cron Jobs (if applicable)**:
    If running via a cron job (especially `no_agent: true`), the `script` field should directly reference the script, which will then use its shebang.
    ```yaml
    script: "my_script.py" # Assumes my_script.py is in ~/.hermes/scripts/
    ```
    Alternatively, if the cron job is `no_agent: false` and uses a `prompt`, ensure the prompt instructs the agent to use the virtual environment's python.

## Pitfalls

*   **Absolute Paths**: Always use absolute paths for `venv` and script execution in cron jobs or when modifying shebangs to avoid ambiguity.
*   **Permissions**: Ensure the `venv` directory and the script itself have appropriate read/execute permissions for the user running the cron job or agent.
*   **Updating Dependencies**: To update packages, reactivate the `venv` or use its `pip` directly.
    ```bash
    /path/to/your/venv_name/bin/pip install --upgrade <package_name>
    ```

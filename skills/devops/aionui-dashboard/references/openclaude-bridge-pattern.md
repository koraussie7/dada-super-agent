# OpenClaude Bridge — Non-Root Execution Pattern

Full Python asyncio subprocess pattern for running OpenClaude under a non-root user from a root-managed bridge/bot.

## Working Code (bridge.py)

```python
OPENCLAUDE_BIN = "/usr/bin/openclaude"

async def run_openclaude(prompt: str) -> str:
    log.info(f"Running openclaude ({len(prompt)} chars) as openclaude user...")
    try:
        proc = await asyncio.create_subprocess_exec(
            "/usr/sbin/runuser", "-u", "openclaude", "--",
            OPENCLAUDE_BIN, "-p", prompt,
            "--model", "deepseek-v4-flash",
            "--bare",
            "--tools", "Bash", "Read", "Edit", "Write",
            "--permission-mode=bypassPermissions",
            stdin=asyncio.subprocess.DEVNULL,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            cwd="/home/openclaude",
            env={
                "CLAUDE_CODE_USE_OPENAI": "1",
                "OPENAI_API_KEY": "sk-LYWTRexX6XOAXa8GZTdiXWgYfzcVO2GpguDl7WXUhgy4c6p4zcqs6YcPxiVTOXaV",
                "OPENAI_BASE_URL": "https://opencode.ai/zen/go/v1",
                "HOME": "/home/openclaude",
                "USER": "openclaude",
                "PATH": "/usr/local/bin:/usr/bin:/bin",
            },
        )
        stdout, stderr = await asyncio.wait_for(
            proc.communicate(), timeout=300
        )
        output = stdout.decode("utf-8", errors="replace").strip() if stdout else ""
        err = stderr.decode("utf-8", errors="replace").strip() if stderr else ""

        if not output:
            real_err = [l for l in err.split("\n") if l and "Warning" not in l]
            if real_err:
                output = f"Error: {'; '.join(real_err[:3])[:3000]}"
            else:
                output = "✅ Done"
        return output[:8000]
    except asyncio.TimeoutError:
        if proc:
            proc.kill()
            try:
                _, err_data = await asyncio.wait_for(proc.communicate(), timeout=5)
                if err_data:
                    err_text = err_data.decode("utf-8", errors="replace").strip()
                    if err_text:
                        log.warning(f"Timeout stderr: {err_text[:500]}")
            except:
                pass
        return "⏱️ Timeout (300s)"
    except FileNotFoundError:
        return "❌ OpenClaude not found"
    except Exception as e:
        return f"❌ Error: {str(e)}"
```

## Key Details

- **`runuser -u openclaude --`** is required — the asyncio subprocess runs as root, but `runuser` drops privileges to the `openclaude` user
- **`cwd` must be the user's home dir** or another dir the user can access
- **All env vars must be explicit** — the non-root user doesn't inherit root's environment
- **Project files** under `/root/` must be symlinked: `ln -sf /root/project /home/openclaude/project`
- **`--permission-mode=bypassPermissions`** works under non-root (unlike `--dangerously-skip-permissions` under root)

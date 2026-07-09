#!/root/.hermes/scripts/venv_fetch_loop_worker/bin/python
"""Fetch LoopMasterWorker status from public S3 URL (fallback: SSH to 110 server)."""
import json
import sys
import subprocess
import requests
from pathlib import Path
from datetime import datetime, timezone

DASHBOARD_DIR = Path("/var/www/privseai/puter-apps/progress-dashboard")
PUBLIC_S3_URL = "https://danang-hermes-data.s3.amazonaws.com/loop-master-worker.json"
SSH_HOST = "root@185.55.240.110"
SSH_STATUS_FILE = "/var/www/loop-master-worker/status.json"

def fetch_from_public_s3():
    try:
        response = requests.get(PUBLIC_S3_URL, timeout=10)
        response.raise_for_status()
        data = response.json()
        return json.dumps(data)
    except requests.exceptions.RequestException as e:
        print(f"WARN: S3 fetch failed: {e}", file=sys.stderr)
        return None
    except json.JSONDecodeError as e:
        print(f"WARN: Invalid JSON from S3: {e}", file=sys.stderr)
        return None
    except Exception as e:
        print(f"WARN: General error during S3 fetch: {e}", file=sys.stderr)
        return None

def fetch_via_ssh():
    """Fallback: SSH to 110 server and read the live status file."""
    try:
        result = subprocess.run(
            ["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=5", SSH_HOST,
             "cat", SSH_STATUS_FILE],
            capture_output=True, text=True, timeout=15
        )
        if result.returncode != 0:
            print(f"WARN: SSH fetch failed (exit {result.returncode}): {result.stderr.strip()}", file=sys.stderr)
            return None
        data_str = result.stdout.strip()
        if not data_str:
            print("WARN: SSH returned empty status.", file=sys.stderr)
            return None
        # Validate JSON
        json.loads(data_str)
        return data_str
    except subprocess.TimeoutExpired:
        print("WARN: SSH connection timed out.", file=sys.stderr)
        return None
    except json.JSONDecodeError as e:
        print(f"WARN: Invalid JSON from SSH: {e}", file=sys.stderr)
        return None
    except Exception as e:
        print(f"WARN: SSH error: {e}", file=sys.stderr)
        return None

def main():
    DASHBOARD_DIR.mkdir(parents=True, exist_ok=True)
    LOCAL_JSON_PATH = DASHBOARD_DIR / "loop-master-worker.json"

    # Try S3 first, then SSH fallback
    json_data_str = fetch_from_public_s3()
    source = "S3"
    if not json_data_str or not json_data_str.strip():
        print("INFO: Falling back to SSH fetch from 110 server...", file=sys.stderr)
        json_data_str = fetch_via_ssh()
        source = "SSH"

    if json_data_str and json_data_str.strip():
        try:
            LOCAL_JSON_PATH.write_text(json_data_str)
            d = json.loads(json_data_str)
            w = d.get('worker', {})
            print(f"OK [{source}]: {w.get('name', 'N/A')} | {w.get('status', 'N/A')} | uptime={w.get('uptime', 'N/A')}")
        except json.JSONDecodeError as e:
            print(f"ERR: Invalid JSON from {source}: {e}", file=sys.stderr)
            generate_fallback_status(f"Invalid JSON from {source}")
            sys.exit(1)
    else:
        print("ERR: All fetch methods failed (S3 + SSH).", file=sys.stderr)
        generate_fallback_status("All fetch methods failed (S3 404 + SSH unreachable)")
        sys.exit(1)

def generate_fallback_status(reason):
    fallback = json.dumps({
        "worker": {"name": "loop-master-worker", "status": "unreachable"},
        "loops": {"total_files": 0},
        "health": {"score": 0, "issues": [f"Data unreachable: {reason}"]},
        "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    }, indent=2)
    LOCAL_JSON_PATH = DASHBOARD_DIR / "loop-master-worker.json"
    LOCAL_JSON_PATH.write_text(fallback)
    print(f"Updated dashboard with unreachable status due to: {reason}", file=sys.stderr)

if __name__ == "__main__":
    main()

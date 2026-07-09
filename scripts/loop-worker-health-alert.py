#!/usr/bin/env python3
import json
from pathlib import Path
from datetime import datetime, timedelta, timezone
import sys

DASHBOARD_DIR = Path("/var/www/privseai/puter-apps/progress-dashboard")
LOCAL_JSON_PATH = DASHBOARD_DIR / "loop-master-worker.json"
ALERT_THRESHOLD_HOURS = 24

def main():
    if not LOCAL_JSON_PATH.exists():
        print(f"INFO: {LOCAL_JSON_PATH} not found. Skipping health alert.", file=sys.stderr)
        return

    try:
        with open(LOCAL_JSON_PATH, 'r') as f:
            data = json.load(f)

        worker_status = data.get('worker', {}).get('status')
        timestamp_str = data.get('timestamp')

        if worker_status == 'unreachable' and timestamp_str:
            timestamp = datetime.fromisoformat(timestamp_str.replace('Z', '+00:00')) # Ensure timezone awareness
            now = datetime.now(timezone.utc)

            if (now - timestamp) > timedelta(hours=ALERT_THRESHOLD_HOURS):
                alert_message = (
                    f"⚠️ CRITICAL ALERT: LoopMasterWorker on 110 server has been 'unreachable' for "
                    f"more than {ALERT_THRESHOLD_HOURS} hours.\n"
                    f"Last reported status: {timestamp_str}\n"
                    f"Please check 110 server (LoopMasterWorker service, push script, AWS CLI credentials)."
                )
                print(alert_message) # This will be delivered to Telegram
                sys.exit(1) # Indicate error to cron job
            else:
                print(f"INFO: LoopMasterWorker is 'unreachable' but within {ALERT_THRESHOLD_HOURS}h threshold. Last status: {timestamp_str}", file=sys.stderr)
                sys.exit(0) # Not an error yet
        else:
            print(f"INFO: LoopMasterWorker status is '{worker_status}' (reachable). All good.", file=sys.stderr)
            sys.exit(0) # All good

    except json.JSONDecodeError:
        print(f"ERR: Invalid JSON in {LOCAL_JSON_PATH}. Skipping health alert.", file=sys.stderr)
        sys.exit(0) # Treat as non-critical error for cron status
    except Exception as e:
        print(f"ERR: An unexpected error occurred: {e}", file=sys.stderr)
        sys.exit(0) # Treat as non-critical error for cron status

if __name__ == "__main__":
    main()

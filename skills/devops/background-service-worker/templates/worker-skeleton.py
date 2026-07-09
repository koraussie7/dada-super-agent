#!/usr/bin/env python3
"""{{WORKER_NAME}} — {{WORKER_DESCRIPTION}}"""
import json, os, sys, time, subprocess, threading, logging, signal
from pathlib import Path
from datetime import datetime

# ── Config ──
WORKER_NAME = "{{WORKER_NAME}}"
WORKER_VERSION = "0.1.0"
HEARTBEAT_INTERVAL = 60
MAIN_LOOP_INTERVAL = 300
STATUS_FILE = "/var/www/dashboard/{{WORKER_NAME}}.json"
LOG_DIR = Path("/var/log/{{WORKER_NAME}}")
API_PORT = {{API_PORT}}

log_dir = LOG_DIR
log_dir.mkdir(parents=True, exist_ok=True)
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.FileHandler(log_dir / "worker.log"), logging.StreamHandler()])
log = logging.getLogger(WORKER_NAME)

# ── State ──
class WorkerState:
    def __init__(self):
        self.running = True
        self.uptime_start = time.time()
        self.current_task = None
        self.tasks_completed = 0
        self.tasks_failed = 0
state = WorkerState()

# ── Helpers ──
def ts(): return datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")
def run_cmd(cmd, timeout=60, cwd=None):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, cwd=cwd)
        return r.stdout.strip(), r.stderr.strip(), r.returncode
    except subprocess.TimeoutExpired: return "", "TIMEOUT", -1
    except Exception as e: return "", str(e), -1

# ── Background Loops ──
def main_loop():
    while state.running:
        try:
            # TODO: main work here
            time.sleep(MAIN_LOOP_INTERVAL)
        except Exception as e:
            log.error(f"Main loop error: {e}"); time.sleep(30)

def heartbeat_loop():
    while state.running:
        try:
            write_status()
            time.sleep(HEARTBEAT_INTERVAL)
        except Exception as e:
            log.error(f"HB error: {e}"); time.sleep(10)

# ── Status Writer ──
def write_status():
    data = {
        "worker": {"name": WORKER_NAME, "version": WORKER_VERSION, "status": "running" if state.running else "stopped"},
        "tasks": {"completed": state.tasks_completed, "failed": state.tasks_failed, "current": state.current_task},
        "timestamp": ts(),
    }
    try:
        Path(STATUS_FILE).parent.mkdir(parents=True, exist_ok=True)
        Path(STATUS_FILE).write_text(json.dumps(data, indent=2))
    except Exception as e:
        log.error(f"Failed to write status: {e}")

# ── HTTP API ──
def start_api():
    from http.server import HTTPServer, BaseHTTPRequestHandler
    import json as jmod
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path in ("/health", "/"):
                self.send_response(200)
                self.send_header("Content-Type", "application/json"); self.end_headers()
                self.wfile.write(jmod.dumps({"status": "ok", "worker": WORKER_NAME}).encode())
            elif self.path == "/status":
                self.send_response(200)
                self.send_header("Content-Type", "application/json"); self.end_headers()
                write_status()
                sf = Path(STATUS_FILE)
                self.wfile.write((sf.read_text() if sf.exists() else "{}").encode())
            else:
                self.send_response(404); self.end_headers()
        def do_POST(self):
            if self.path.startswith("/task/"):
                result = {"status": "ok", "task": self.path}
                self.send_response(200)
                self.send_header("Content-Type", "application/json"); self.end_headers()
                self.wfile.write(jmod.dumps(result).encode())
            else:
                self.send_response(404); self.end_headers()
    server = HTTPServer(("127.0.0.1", API_PORT), Handler)
    log.info(f"API server on http://127.0.0.1:{API_PORT}")
    server.serve_forever()

# ── Signal Handler ──
def handle_signal(sig, frame):
    log.info("Shutting down..."); state.running = False; write_status(); sys.exit(0)

# ── Main ──
def main():
    log.info(f"Starting {WORKER_NAME} v{WORKER_VERSION}")
    signal.signal(signal.SIGINT, handle_signal); signal.signal(signal.SIGTERM, handle_signal)
    write_status()
    threads = [
        threading.Thread(target=main_loop, daemon=True),
        threading.Thread(target=heartbeat_loop, daemon=True),
        threading.Thread(target=start_api, daemon=True),
    ]
    for t in threads: t.start(); log.info(f"Thread {t.name} started")
    try:
        while state.running: time.sleep(1)
    except KeyboardInterrupt: handle_signal(None, None)

if __name__ == "__main__":
    main()

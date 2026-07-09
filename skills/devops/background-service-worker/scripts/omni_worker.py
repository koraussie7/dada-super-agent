#!/usr/bin/env python3
"""
OmniWorker (만능 워커) — OpenClaw 대체 백그라운드 워커
=================================================
역할: Rust 빌드 관리, P2P 모니터링, FastAPI 헬스체크, 백그라운드 태스크 처리
실행: python3 omni_worker.py (백그라운드 데몬)

참조: devops/background-service-worker/SKILL.md
"""

import json, os, sys, time, subprocess, threading, logging, signal
from pathlib import Path
from datetime import datetime
from typing import Optional

# ── Config ──────────────────────────────────────────────────────────────────
WORKER_NAME = "omni-worker"
WORKER_VERSION = "0.1.0"
HEARTBEAT_INTERVAL = 30       # 상태 보고 간격 (초)
RUST_BUILD_CHECK = 120        # Rust 변경 감지 간격 (초)
FASTAPI_CHECK = 30            # FastAPI 헬스체크 간격 (초)
STATUS_FILE = os.getenv("WORKER_STATUS_FILE",
    "/var/www/privseai/puter-apps/progress-dashboard/omni-worker.json")
LOG_DIR = Path(os.getenv("WORKER_LOG_DIR", "/var/log/omni-worker"))
CARGO = os.environ.get("CARGO", "/root/.cargo/bin/cargo")
RUST_DIR = Path(os.environ.get("RUST_DIR", "/root/DADA-AI/rust_core"))
SERVER_DIR = Path(os.environ.get("SERVER_DIR", "/root/DADA-AI/server"))

log_dir = LOG_DIR
log_dir.mkdir(parents=True, exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler(log_dir / "worker.log"),
        logging.StreamHandler(),
    ],
)
log = logging.getLogger(WORKER_NAME)

# ── Shared State ────────────────────────────────────────────────────────────
class WorkerState:
    def __init__(self):
        self.running = True
        self.rust_binary_exists = False
        self.rust_last_build = None
        self.rust_build_status = "unknown"
        self.fastapi_status = "unknown"
        self.fastapi_last_check = None
        self.p2p_status = "inactive"
        self.tasks_completed = 0
        self.tasks_failed = 0
        self.uptime_start = time.time()
        self.last_heartbeat = time.time()
        self.current_task = None

state = WorkerState()

# ── Helpers ──────────────────────────────────────────────────────────────────
def run_cmd(cmd: list, timeout: int = 60, cwd: Optional[str] = None) -> tuple:
    """Run a shell command, return (stdout, stderr, exit_code)."""
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, cwd=cwd)
        return r.stdout.strip(), r.stderr.strip(), r.returncode
    except subprocess.TimeoutExpired:
        return "", "TIMEOUT", -1
    except Exception as e:
        return "", str(e), -1

def ts() -> str:
    return datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")

def duration_str(seconds: float) -> str:
    h, rem = divmod(int(seconds), 3600)
    m, s = divmod(rem, 60)
    if h > 0: return f"{h}h {m}m"
    if m > 0: return f"{m}m {s}s"
    return f"{s}s"

# ── Rust Manager ────────────────────────────────────────────────────────────
def check_rust_source_hash() -> str:
    """Aggregate hash of all .rs files to detect changes."""
    out, _, _ = run_cmd(
        ["find", str(RUST_DIR / "src"), "-name", "*.rs",
         "-exec", "md5sum", "{}", "+"],
        timeout=15
    )
    return out or ""

def check_rust_binary() -> bool:
    return (RUST_DIR / "target" / "release" / "liberty-reach").exists()

def build_rust() -> tuple:
    log.info("🦀 Building Rust core...")
    state.current_task = "rust-build"
    out, err, code = run_cmd(
        [CARGO, "build", "--release"],
        timeout=600, cwd=str(RUST_DIR)
    )
    state.current_task = None
    if code == 0:
        log.info("✅ Rust build succeeded")
        state.rust_build_status = "success"
        state.rust_last_build = ts()
        state.tasks_completed += 1
    else:
        log.error(f"❌ Rust build failed: {err[:200]}")
        state.rust_build_status = "failed"
        state.tasks_failed += 1
    return out, err, code

def rust_watch_loop():
    """Periodically check for source changes and auto-build."""
    last_hash = ""
    while state.running:
        try:
            current_hash = check_rust_source_hash()
            state.rust_binary_exists = check_rust_binary()

            if current_hash and current_hash != last_hash:
                if not state.rust_binary_exists:
                    log.info("⏩ No binary exists, building fresh...")
                    build_rust()
                else:
                    log.debug("Source changed, binary exists — skipping")
            last_hash = current_hash or last_hash
            time.sleep(RUST_BUILD_CHECK)
        except Exception as e:
            log.error(f"Rust watch error: {e}")
            time.sleep(30)

# ── FastAPI Monitor ─────────────────────────────────────────────────────────
def check_fastapi() -> bool:
    try:
        import urllib.request
        req = urllib.request.Request(
            f"http://{os.environ.get('FASTAPI_HOST', 'localhost')}:{os.environ.get('FASTAPI_PORT', '8000')}/health",
            method="GET"
        )
        resp = urllib.request.urlopen(req, timeout=5)
        state.fastapi_status = "healthy" if resp.status == 200 else "degraded"
        state.fastapi_last_check = ts()
        return resp.status == 200
    except Exception:
        state.fastapi_status = "unreachable"
        state.fastapi_last_check = ts()
        return False

def fastapi_monitor_loop():
    while state.running:
        try:
            check_fastapi()
            time.sleep(FASTAPI_CHECK)
        except Exception as e:
            log.error(f"FastAPI monitor error: {e}")
            time.sleep(15)

# ── P2P Monitor ─────────────────────────────────────────────────────────────
def check_p2p_status():
    out, _, code = run_cmd(["pgrep", "-f", "liberty-reach"], timeout=5)
    if code == 0 and out.strip():
        state.p2p_status = "running"
    else:
        state.p2p_status = "inactive"

# ── Dashboard Writer ────────────────────────────────────────────────────────
def write_status():
    uptime = time.time() - state.uptime_start
    data = {
        "worker": {
            "name": WORKER_NAME,
            "version": WORKER_VERSION,
            "status": "running" if state.running else "stopped",
            "uptime": duration_str(uptime),
            "uptime_seconds": int(uptime),
            "heartbeat": ts(),
        },
        "rust": {
            "binary_exists": state.rust_binary_exists,
            "last_build": state.rust_last_build or "never",
            "build_status": state.rust_build_status,
        },
        "fastapi": {
            "status": state.fastapi_status,
            "last_check": state.fastapi_last_check or "never",
        },
        "p2p": {"status": state.p2p_status},
        "tasks": {
            "completed": state.tasks_completed,
            "failed": state.tasks_failed,
            "current": state.current_task,
        },
        "timestamp": ts(),
    }
    try:
        Path(STATUS_FILE).parent.mkdir(parents=True, exist_ok=True)
        Path(STATUS_FILE).write_text(json.dumps(data, indent=2))
    except Exception as e:
        log.error(f"Failed to write status: {e}")

def heartbeat_loop():
    while state.running:
        try:
            state.last_heartbeat = time.time()
            check_p2p_status()
            check_fastapi()
            write_status()
            time.sleep(HEARTBEAT_INTERVAL)
        except Exception as e:
            log.error(f"Heartbeat error: {e}")
            time.sleep(10)

# ── Task Executor ───────────────────────────────────────────────────────────
def run_task(task_type: str, params: dict = None) -> dict:
    state.current_task = task_type
    log.info(f"📋 Running task: {task_type}")
    result = {"task": task_type, "status": "unknown", "timestamp": ts()}

    try:
        if task_type == "rust-build":
            out, err, code = build_rust()
            result.update({"status": "ok" if code == 0 else "failed",
                          "output": out[:500], "error": err[:500]})
        elif task_type == "rust-check":
            result.update({"status": "ok", "binary_exists": check_rust_binary()})
        elif task_type == "fastapi-restart":
            r = run_cmd(["systemctl", "restart", "dada-fastapi"], timeout=30)
            result.update({"status": "ok" if r[2] == 0 else "failed"})
        elif task_type == "health-check":
            result.update({"status": "ok", "fastapi": state.fastapi_status,
                          "rust_binary": check_rust_binary(), "p2p": state.p2p_status})
        else:
            result.update({"status": "unknown_task", "error": f"No handler for {task_type}"})
    except Exception as e:
        log.error(f"Task {task_type} failed: {e}")
        result.update({"status": "error", "error": str(e)})
        state.tasks_failed += 1

    state.current_task = None
    if result["status"] in ("ok", "success"):
        state.tasks_completed += 1
    elif result["status"] in ("failed", "error"):
        state.tasks_failed += 1
    return result

# ── HTTP API ────────────────────────────────────────────────────────────────
def start_api_server():
    from http.server import HTTPServer, BaseHTTPRequestHandler
    import json as jmod

    class WorkerHandler(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path == "/health":
                self.send_json({"status": "ok", "worker": WORKER_NAME})
            elif self.path == "/status":
                check_p2p_status()
                write_status()
                data = Path(STATUS_FILE).read_text() if Path(STATUS_FILE).exists() else "{}"
                self.send_json(jmod.loads(data))
            else:
                self.send_error(404)

        def do_POST(self):
            if self.path.startswith("/task/"):
                task_type = self.path.replace("/task/", "")
                content_len = int(self.headers.get("Content-Length", 0))
                body = self.rfile.read(content_len) if content_len else b"{}"
                params = jmod.loads(body) if body else {}
                result = run_task(task_type, params)
                self.send_json(result)
            else:
                self.send_error(404)

        def send_json(self, data):
            body = jmod.dumps(data).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def send_error(self, code):
            self.send_response(code)
            self.end_headers()

        def log_message(self, format, *args):
            pass  # suppress HTTP log noise

    api_port = int(os.environ.get("WORKER_API_PORT", "9876"))
    server = HTTPServer(("127.0.0.1", api_port), WorkerHandler)
    log.info(f"🌐 Worker API on http://127.0.0.1:{api_port}")
    server.serve_forever()

# ── Signal Handler ──────────────────────────────────────────────────────────
def handle_signal(sig, frame):
    log.info("📥 Shutdown signal received")
    state.running = False
    write_status()
    sys.exit(0)

# ── Main ─────────────────────────────────────────────────────────────────────
def main():
    log.info("=" * 50)
    log.info(f"🚀 {WORKER_NAME} v{WORKER_VERSION} starting...")
    log.info(f"📁 Rust: {RUST_DIR}")
    log.info("=" * 50)

    signal.signal(signal.SIGINT, handle_signal)
    signal.signal(signal.SIGTERM, handle_signal)

    check_fastapi()
    check_p2p_status()
    state.rust_binary_exists = check_rust_binary()
    write_status()

    log.info(f"📊 FastAPI={state.fastapi_status} | "
             f"Rust={'✅ binary' if state.rust_binary_exists else '❌ no binary'} | "
             f"P2P={state.p2p_status}")

    threads = [
        threading.Thread(target=rust_watch_loop, daemon=True, name="rust-watch"),
        threading.Thread(target=fastapi_monitor_loop, daemon=True, name="fastapi-mon"),
        threading.Thread(target=heartbeat_loop, daemon=True, name="heartbeat"),
        threading.Thread(target=start_api_server, daemon=True, name="api-server"),
    ]
    for t in threads:
        t.start()
        log.info(f"▶️ Thread {t.name} started")

    try:
        while state.running:
            time.sleep(1)
    except KeyboardInterrupt:
        handle_signal(None, None)

if __name__ == "__main__":
    main()

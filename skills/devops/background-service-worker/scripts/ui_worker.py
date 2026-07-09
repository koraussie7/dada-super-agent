#!/usr/bin/env python3
"""
UIWorker (디자인 워커) — Flutter UI/Design 전담 관리
===================================================
Specialized variant of background-service-worker for Flutter UI monitoring.
See background-service-worker SKILL.md for the generic architecture.
"""

import json, os, time, subprocess, threading, logging, signal, re
from pathlib import Path
from datetime import datetime

WORKER_NAME = "ui-worker"
HEARTBEAT_INTERVAL = 60
UI_CHECK_INTERVAL = 300
STATUS_FILE = "/var/www/privseai/puter-apps/progress-dashboard/ui-worker.json"
LOG_DIR = Path("/var/log/ui-worker")
FLUTTER_LIB = Path("/root/DADA-AI/flutter_app/lib")

LOG_DIR.mkdir(parents=True, exist_ok=True)
logging.basicConfig(level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.FileHandler(LOG_DIR / "worker.log"), logging.StreamHandler()])
log = logging.getLogger("ui-worker")

class UIState:
    running = True; uptime_start = time.time(); last_heartbeat = time.time()
    current_task = None; tasks_completed = 0; tasks_failed = 0
    dart_file_count = 0; total_lines = 0; screen_count = 0
    build_status = "unknown"; design_issues = []; last_audit = None
    ui_health_score = 100

state = UIState()

def ts(): return datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")
def duration_str(s): h,m = divmod(int(s),3600)[0],divmod(int(s),60); return f"{h}h {m[0]}m" if h else f"{m[0]}m {m[1]}s" if m[0] else f"{s}s"

def find_dart_files(): return list(FLUTTER_LIB.rglob("*.dart"))
def count_lines(files): return sum(len(f.read_text().splitlines()) for f in files if f.exists())

def audit_design():
    files = find_dart_files(); all_c = "".join(f.read_text()+"\n" for f in files if f.exists())
    hc = len(re.findall(r'Color\(0x[0-9A-Fa-f]{8}\)', all_c))
    dp = len(re.findall(r'FlatButton|RaisedButton|OutlineButton', all_c))
    issues = []
    if hc > 30: issues.append(f"⚠️ {hc} hardcoded colors — use theme colors"); score = 100 - 10
    else: score = 100
    if dp > 0: issues.append(f"⚠️ {dp} deprecated widgets (use FilledButton/OutlinedButton)"); score -= 5
    screens = len(list((FLUTTER_LIB / "screens").rglob("*.dart"))) if (FLUTTER_LIB / "screens").exists() else 0
    return {"score": max(0,score), "issues": issues, "hardcoded_colors": hc, "screen_count": screens}

def ui_audit_loop():
    while state.running:
        try:
            state.current_task = "ui-audit"
            files = find_dart_files(); state.dart_file_count = len(files); state.total_lines = count_lines(files)
            audit = audit_design(); state.ui_health_score = audit["score"]; state.design_issues = audit["issues"]
            state.last_audit = ts()
            state.build_status = "deployed" if (Path("/var/www/privseai/build/web/main.dart.js")).exists() else "not_deployed"
            state.current_task = None; state.tasks_completed += 1
            time.sleep(UI_CHECK_INTERVAL)
        except Exception as e: state.tasks_failed += 1; time.sleep(30)

def write_status():
    data = {
        "worker": {"name": WORKER_NAME, "status": "running" if state.running else "stopped", "uptime": duration_str(time.time()-state.uptime_start), "version": "0.1.0", "heartbeat": ts()},
        "flutter": {"dart_files": state.dart_file_count, "total_lines": state.total_lines, "screens": state.screen_count,
            "build": {"deployed": state.build_status=="deployed", "js_size_str": "-", "built_at": state.last_audit}},
        "design_audit": {"health_score": state.ui_health_score, "issues": state.design_issues[:5], "last_audit": state.last_audit},
        "tasks": {"completed": state.tasks_completed, "failed": state.tasks_failed, "current": state.current_task},
        "timestamp": ts()}
    Path(STATUS_FILE).parent.mkdir(parents=True,exist_ok=True); Path(STATUS_FILE).write_text(json.dumps(data,indent=2))

def heartbeat_loop():
    while state.running:
        state.last_heartbeat = time.time(); write_status()
        time.sleep(HEARTBEAT_INTERVAL)

def start_api_server():
    from http.server import HTTPServer, BaseHTTPRequestHandler
    import json as jmod
    class H(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path=="/health": self.send_response(200); self.send_header("Content-Type","application/json"); self.end_headers(); self.wfile.write(jmod.dumps({"status":"ok"}).encode())
            elif self.path=="/status": self.send_response(200); self.send_header("Content-Type","application/json"); self.end_headers(); sf=Path(STATUS_FILE); self.wfile.write((sf.read_text() if sf.exists() else "{}").encode())
            elif self.path=="/audit": self.send_response(200); self.send_header("Content-Type","application/json"); self.end_headers(); self.wfile.write(jmod.dumps(audit_design(),indent=2).encode())
            else: self.send_response(404); self.end_headers()
        def do_POST(self):
            if self.path=="/task/audit": audit=audit_design(); state.ui_health_score=audit["score"]; state.design_issues=audit["issues"]; state.last_audit=ts(); state.tasks_completed+=1; self.send_response(200); self.send_header("Content-Type","application/json"); self.end_headers(); self.wfile.write(jmod.dumps(audit).encode())
            else: self.send_response(404); self.end_headers()
    HTTPServer(("127.0.0.1",9877),H).serve_forever()

def main():
    log.info(f"🚀 {WORKER_NAME} starting...")
    signal.signal(signal.SIGINT, lambda *a: setattr(state,'running',False) or write_status() or exit(0))
    signal.signal(signal.SIGTERM, lambda *a: setattr(state,'running',False) or write_status() or exit(0))
    files = find_dart_files(); state.dart_file_count = len(files); state.total_lines = count_lines(files)
    audit = audit_design(); state.ui_health_score = audit["score"]; state.design_issues = audit["issues"]; state.last_audit = ts()
    write_status()
    for t in [threading.Thread(target=ui_audit_loop, daemon=True), threading.Thread(target=heartbeat_loop, daemon=True), threading.Thread(target=start_api_server, daemon=True)]:
        t.start()
    try:
        while state.running: time.sleep(1)
    except KeyboardInterrupt: exit(0)

if __name__ == "__main__": main()

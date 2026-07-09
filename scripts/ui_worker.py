#!/usr/bin/env python3
"""
UIWorker (디자인 워커) — Flutter UI/디자인 전담 관리
===================================================
역할: Flutter Web 앱 디자인 모니터링, UI 일관성 체크, 스타일 가이드 관리
실행: systemd 백그라운드 데몬
"""

import json, os, sys, time, subprocess, threading, logging, signal, re
from pathlib import Path
from datetime import datetime
from typing import Optional, List, Dict, Any

# ── Config ──────────────────────────────────────────────────────────────────
WORKER_NAME = "ui-worker"
WORKER_VERSION = "0.1.0"
HEARTBEAT_INTERVAL = 60
UI_CHECK_INTERVAL = 300       # 5분마다 UI 상태 체크
STATUS_FILE = "/var/www/privseai/puter-apps/progress-dashboard/ui-worker.json"
LOG_DIR = Path("/var/log/ui-worker")
FLUTTER_LIB = Path("/root/DADA-AI/flutter_app/lib")
FLUTTER_PUBSPEC = Path("/root/DADA-AI/flutter_app/pubspec.yaml")
DASHBOARD_DIR = Path("/var/www/privseai/puter-apps/progress-dashboard")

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
log = logging.getLogger("ui-worker")

# ── State ───────────────────────────────────────────────────────────────────
class UIState:
    def __init__(self):
        self.running = True
        self.uptime_start = time.time()
        self.last_heartbeat = time.time()
        self.current_task = None
        self.tasks_completed = 0
        self.tasks_failed = 0
        
        # Flutter app stats
        self.dart_file_count = 0
        self.total_lines = 0
        self.screen_count = 0
        self.widget_count = 0
        self.last_build_time = None
        self.build_status = "unknown"
        
        # Design audit
        self.design_issues = []
        self.last_audit = None
        self.ui_health_score = 100
        
        # Theme info
        self.theme_primary_color = ""
        self.color_scheme = ""
        
state = UIState()

# ── Helpers ──────────────────────────────────────────────────────────────────
def ts() -> str:
    return datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")

def duration_str(seconds: float) -> str:
    h, rem = divmod(int(seconds), 3600)
    m, s = divmod(rem, 60)
    if h > 0: return f"{h}h {m}m"
    if m > 0: return f"{m}m {s}s"
    return f"{s}s"

def find_dart_files() -> List[Path]:
    """Find all .dart files in the Flutter lib directory."""
    if not FLUTTER_LIB.exists():
        return []
    return list(FLUTTER_LIB.rglob("*.dart"))

def count_lines(files: List[Path]) -> int:
    """Count total lines in dart files."""
    total = 0
    for f in files:
        try:
            total += len(f.read_text().splitlines())
        except:
            pass
    return total

def get_pubspec_version() -> str:
    """Extract app version from pubspec.yaml."""
    if not FLUTTER_PUBSPEC.exists():
        return "unknown"
    try:
        content = FLUTTER_PUBSPEC.read_text()
        m = re.search(r'version:\s*([\d.+\-]+)', content)
        return m.group(1) if m else "unknown"
    except:
        return "unknown"

def get_theme_colors() -> Dict[str, str]:
    """Extract theme colors from main.dart or app_theme.dart."""
    theme_files = [
        FLUTTER_LIB / "main.dart",
        FLUTTER_LIB / "core" / "theme" / "app_theme.dart",
    ]
    colors = {"primary": "", "background": "", "surface": ""}
    for tf in theme_files:
        if tf.exists():
            content = tf.read_text()
            pm = re.search(r'primary(?:\s*:|=)\s*(?:const\s+)?Color\(0x([0-9A-Fa-f]+)\)', content)
            bm = re.search(r'(?:background|scaffoldBackgroundColor)(?:\s*:|=)\s*(?:const\s+)?Color\(0x([0-9A-Fa-f]+)\)', content)
            sm = re.search(r'(?:surface|cardColor)(?:\s*:|=)\s*(?:const\s+)?Color\(0x([0-9A-Fa-f]+)\)', content)
            if pm: colors["primary"] = f"0x{pm.group(1)}"
            if bm: colors["background"] = f"0x{bm.group(1)}"
            if sm: colors["surface"] = f"0x{sm.group(1)}"
    return colors

def check_build_artifacts() -> bool:
    """Check if the Flutter web build exists and is recent."""
    build_dir = Path("/var/www/privseai/build/web")
    if not build_dir.exists():
        return False
    main_js = build_dir / "main.dart.js"
    if not main_js.exists():
        return False
    return True

def get_build_info() -> Dict:
    """Get build timestamp and size info."""
    build_dir = Path("/var/www/privseai/build/web")
    if not build_dir.exists():
        return {"deployed": False}
    main_js = build_dir / "main.dart.js"
    main_wasm = build_dir / "main.dart.wasm"
    info = {"deployed": True}
    if main_js.exists():
        info["js_size"] = main_js.stat().st_size
        info["js_size_str"] = fmt_size(main_js.stat().st_size)
        info["built_at"] = datetime.fromtimestamp(main_js.stat().st_mtime).strftime("%Y-%m-%d %H:%M:%S")
    if main_wasm.exists():
        info["wasm_size"] = main_wasm.stat().st_size
        info["wasm_size_str"] = fmt_size(main_wasm.stat().st_size)
    return info

def fmt_size(n: int) -> str:
    if n >= 1_000_000: return f"{n/1_000_000:.1f}MB"
    if n >= 1_000: return f"{n/1_000:.0f}KB"
    return f"{n}B"

def get_last_build_time() -> Optional[str]:
    """Get last Flutter build time from build directory."""
    build_dir = Path("/var/www/privseai/build/web")
    version_file = build_dir / "version.json"
    if version_file.exists():
        try:
            data = json.loads(version_file.read_text())
            return data.get("app_version", "unknown")
        except:
            pass
    return None

# ── UI Audit Functions ──────────────────────────────────────────────────────
def audit_design() -> Dict[str, Any]:
    """Audit the Flutter app's design consistency."""
    issues = []
    score = 100
    warnings = []
    
    dart_files = find_dart_files()
    all_content = ""
    for f in dart_files:
        try:
            all_content += f.read_text() + "\n"
        except:
            pass
    
    # 1. Check if ThemeData / AppTheme is used consistently
    theme_refs = len(re.findall(r'Theme\.of\(context\)', all_content))
    if theme_refs > 50:
        warnings.append(f"⚠️ Many direct Theme.of() calls ({theme_refs}) — consider using styled widgets")
        score -= 5
    
    # 2. Check for hardcoded colors
    hardcoded_colors = len(re.findall(r'Color\(0x[0-9A-Fa-f]{8}\)', all_content))
    if hardcoded_colors > 30:
        warnings.append(f"⚠️ {hardcoded_colors} hardcoded colors — consider using theme colors")
        score -= 10
    
    # 3. Check for empty containers or deprecated widgets
    deprecated = len(re.findall(r'FlatButton|RaisedButton|OutlineButton', all_content))
    if deprecated > 0:
        warnings.append(f"⚠️ {deprecated} deprecated button widgets (use FilledButton/OutlinedButton)")
        score -= 5
    
    # 4. Check screen file count
    screens_dir = FLUTTER_LIB / "screens"
    screen_files = list(screens_dir.rglob("*.dart")) if screens_dir.exists() else []
    screen_count = len(screen_files)
    
    # 5. Check for const constructors (performance)
    missing_const = len(re.findall(r'^\s+Widget\s+\w+\(', all_content, re.MULTILINE))
    
    # 6. Dark mode consistency
    dark_theme_mentions = all_content.count("Brightness.dark")
    light_theme_mentions = all_content.count("Brightness.light")
    if dark_theme_mentions > 0 and light_theme_mentions == 0:
        pass  # Dark mode only - fine
    elif dark_theme_mentions == 0 and light_theme_mentions > 0:
        pass  # Light mode only
    
    return {
        "score": max(0, score),
        "issues": warnings[:10],
        "hardcoded_colors": hardcoded_colors,
        "theme_of_calls": theme_refs,
        "deprecated_widgets": deprecated,
        "screen_count": screen_count,
        "dart_files": len(dart_files),
    }

# ── Screen Inventory ────────────────────────────────────────────────────────
def inventory_screens() -> List[Dict]:
    """List all screens in the Flutter app with their routes."""
    screens_dir = FLUTTER_LIB / "screens"
    if not screens_dir.exists():
        return []
    
    screens = []
    for sf in sorted(screens_dir.rglob("*.dart")):
        try:
            content = sf.read_text()
            # Extract class names that extend StatefulWidget or StatelessWidget
            classes = re.findall(r'class\s+(\w+)\s+extends\s+(StatefulWidget|StatelessWidget)', content)
            routes = []
            # Check main.dart for route registrations
            main_path = FLUTTER_LIB / "main.dart"
            if main_path.exists():
                main_content = main_path.read_text()
                screen_name = sf.stem
                rm = re.findall(rf"['\"/]({screen_name.replace('_screen', '')}|{screen_name})['\"]", main_content, re.IGNORECASE)
                routes = list(set(rm))
            
            screens.append({
                "file": str(sf.relative_to(FLUTTER_LIB)),
                "classes": [c[0] for c in classes],
                "routes": routes[:3],
                "lines": len(content.splitlines()),
            })
        except:
            pass
    return screens

# ── Dashboard Writer ────────────────────────────────────────────────────────
def write_status():
    """Write UIWorker status JSON for dashboard."""
    uptime = time.time() - state.uptime_start
    colors = get_theme_colors()
    dart_files = find_dart_files()
    build_info = get_build_info()
    
    data = {
        "worker": {
            "name": WORKER_NAME,
            "version": WORKER_VERSION,
            "status": "running" if state.running else "stopped",
            "uptime": duration_str(uptime),
            "uptime_seconds": int(uptime),
            "heartbeat": ts(),
        },
        "flutter": {
            "app_version": get_pubspec_version(),
            "dart_files": len(dart_files),
            "total_lines": count_lines(dart_files),
            "screens": state.screen_count,
            "build": build_info,
        },
        "theme": {
            "primary_color": colors.get("primary", ""),
            "background_color": colors.get("background", ""),
            "surface_color": colors.get("surface", ""),
        },
        "design_audit": {
            "health_score": state.ui_health_score,
            "issues": state.design_issues[:5],
            "last_audit": state.last_audit or "never",
        },
        "tasks": {
            "completed": state.tasks_completed,
            "failed": state.tasks_failed,
            "current": state.current_task,
        },
        "timestamp": ts(),
    }
    try:
        DASHBOARD_DIR.mkdir(parents=True, exist_ok=True)
        (DASHBOARD_DIR / "ui-worker.json").write_text(json.dumps(data, indent=2))
    except Exception as e:
        log.error(f"Failed to write status: {e}")

# ── Loops ───────────────────────────────────────────────────────────────────
def ui_audit_loop():
    """Periodic UI audit and monitoring."""
    while state.running:
        try:
            state.current_task = "ui-audit"
            dart_files = find_dart_files()
            state.dart_file_count = len(dart_files)
            state.total_lines = count_lines(dart_files)
            
            # Screen inventory
            screens = inventory_screens()
            state.screen_count = len(screens)
            
            # Design audit
            audit = audit_design()
            state.ui_health_score = audit["score"]
            state.design_issues = audit["issues"]
            state.last_audit = ts()
            
            # Build check
            state.build_status = "deployed" if check_build_artifacts() else "not_deployed"
            
            log.info(f"🎨 UI Audit | Score={state.ui_health_score}% | "
                     f"Screens={state.screen_count} | Files={state.dart_file_count} | "
                     f"Lines={state.total_lines} | Issues={len(state.design_issues)}")
            
            state.current_task = None
            state.tasks_completed += 1
            time.sleep(UI_CHECK_INTERVAL)
        except Exception as e:
            log.error(f"UI audit error: {e}")
            state.tasks_failed += 1
            time.sleep(30)

def heartbeat_loop():
    """Periodic heartbeat + dashboard update."""
    while state.running:
        try:
            state.last_heartbeat = time.time()
            write_status()
            log.info(f"💓 HB | Score={state.ui_health_score}% | "
                     f"Files={state.dart_file_count} | Screens={state.screen_count}")
            time.sleep(HEARTBEAT_INTERVAL)
        except Exception as e:
            log.error(f"Heartbeat error: {e}")
            time.sleep(10)

# ── HTTP API ────────────────────────────────────────────────────────────────
def start_api_server():
    """Start a minimal HTTP API for UI worker."""
    from http.server import HTTPServer, BaseHTTPRequestHandler
    import json as jmod

    class UIHandler(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path == "/health":
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(jmod.dumps({"status": "ok", "worker": WORKER_NAME}).encode())
            elif self.path == "/status":
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                write_status()
                sf = DASHBOARD_DIR / "ui-worker.json"
                data = sf.read_text() if sf.exists() else "{}"
                self.wfile.write(data.encode())
            elif self.path == "/audit":
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                audit = audit_design()
                screens = inventory_screens()
                result = {"audit": audit, "screens": screens, "timestamp": ts()}
                self.wfile.write(jmod.dumps(result, indent=2).encode())
            elif self.path == "/screens":
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(jmod.dumps(inventory_screens(), indent=2).encode())
            else:
                self.send_response(404)
                self.end_headers()

        def do_POST(self):
            if self.path == "/task/audit":
                state.current_task = "manual-audit"
                audit = audit_design()
                state.ui_health_score = audit["score"]
                state.design_issues = audit["issues"]
                state.last_audit = ts()
                state.current_task = None
                state.tasks_completed += 1
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(jmod.dumps(audit).encode())
            else:
                self.send_response(404)
                self.end_headers()

    server = HTTPServer(("127.0.0.1", 9877), UIHandler)
    log.info("🌐 UIWorker API server started on http://127.0.0.1:9877")
    server.serve_forever()

# ── Signal Handler ──────────────────────────────────────────────────────────
def handle_signal(sig, frame):
    log.info("📥 Shutdown signal received, stopping UI worker...")
    state.running = False
    write_status()
    sys.exit(0)

# ── Main ─────────────────────────────────────────────────────────────────────
def main():
    log.info("=" * 50)
    log.info(f"🎨 UIWorker v{WORKER_VERSION} starting...")
    log.info(f"📁 Flutter lib: {FLUTTER_LIB}")
    log.info("=" * 50)

    signal.signal(signal.SIGINT, handle_signal)
    signal.signal(signal.SIGTERM, handle_signal)

    # Initial audit
    dart_files = find_dart_files()
    state.dart_file_count = len(dart_files)
    state.total_lines = count_lines(dart_files)
    screens = inventory_screens()
    state.screen_count = len(screens)
    audit = audit_design()
    state.ui_health_score = audit["score"]
    state.design_issues = audit["issues"]
    state.last_audit = ts()
    state.build_status = "deployed" if check_build_artifacts() else "not_deployed"
    write_status()

    log.info(f"📊 Initial: Score={state.ui_health_score}% | "
             f"Screens={state.screen_count} | DartFiles={state.dart_file_count} | "
             f"Status={state.build_status}")

    # Start threads
    threads = [
        threading.Thread(target=ui_audit_loop, daemon=True, name="ui-audit"),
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

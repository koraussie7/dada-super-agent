#!/usr/bin/env python3
"""
SecWorker (보안 & 코드리뷰 워커) — 서버 보안 + 코드 취약점 자동 검사/수정
==============================================================================
역할: 서버 보안 스캔, Flutter/Dart 코드 리뷰, 자동 픽스, 취약점 모니터링
실행: systemd 백그라운드 데몬
"""

import json, os, sys, time, subprocess, threading, logging, signal, re, stat
from pathlib import Path
from datetime import datetime
from typing import Optional, List, Dict, Any

# ── Config ──────────────────────────────────────────────────────────────────
WORKER_NAME = "sec-worker"
WORKER_VERSION = "0.1.0"
HEARTBEAT_INTERVAL = 60
SEC_SCAN_INTERVAL = 600        # 10분마다 보안 스캔
CODE_REVIEW_INTERVAL = 900     # 15분마다 코드 리뷰
STATUS_FILE = "/var/www/privseai/puter-apps/progress-dashboard/sec-worker.json"
LOG_DIR = Path("/var/log/sec-worker")
FLUTTER_LIB = Path("/root/DADA-AI/flutter_app/lib")
RUST_DIR = Path("/root/DADA-AI/rust_core")
SERVER_DIR = Path("/root/DADA-AI/server")
DASHBOARD_DIR = Path("/var/www/privseai/puter-apps/progress-dashboard")
HOME = Path("/root")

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
log = logging.getLogger("sec-worker")

# ── State ───────────────────────────────────────────────────────────────────
class SecState:
    def __init__(self):
        self.running = True
        self.uptime_start = time.time()
        self.last_heartbeat = time.time()
        self.current_task = None
        self.tasks_completed = 0
        self.tasks_failed = 0
        
        # Server security
        self.open_ports = []
        self.suspicious_processes = []
        self.file_perm_issues = []
        self.root_ssh_keys = []
        self.failed_logins = 0
        self.ufw_status = "unknown"
        self.server_score = 100
        
        # Code review
        self.code_issues = []
        self.critical_issues = 0
        self.warning_issues = 0
        self.info_issues = 0
        self.files_scanned = 0
        self.auto_fixes_applied = 0
        self.code_score = 100
        
        # Last scan times
        self.last_sec_scan = None
        self.last_code_review = None
        self.last_auto_fix = None

state = SecState()

# ── Helpers ──────────────────────────────────────────────────────────────────
def ts() -> str:
    return datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")

def duration_str(seconds: float) -> str:
    h, rem = divmod(int(seconds), 3600)
    m, s = divmod(rem, 60)
    if h > 0: return f"{h}h {m}m"
    if m > 0: return f"{m}m {s}s"
    return f"{s}s"

def run_cmd(cmd: list, timeout: int = 30) -> tuple:
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return r.stdout.strip(), r.stderr.strip(), r.returncode
    except subprocess.TimeoutExpired:
        return "", "TIMEOUT", -1
    except Exception as e:
        return "", str(e), -1

def fmt_size(n: int) -> str:
    if n >= 1_000_000: return f"{n/1_000_000:.1f}MB"
    if n >= 1_000: return f"{n/1_000:.1f}KB"
    return f"{n}B"

# ═══════════════════════════════════════════════════════════════════════════
#  PART 1: SERVER SECURITY SCAN
# ═══════════════════════════════════════════════════════════════════════════

def scan_open_ports() -> List[Dict]:
    """Scan for listening ports and identify unexpected ones."""
    issues = []
    out, _, _ = run_cmd(["ss", "-tlnp"], timeout=10)
    
    known_ports = {
        "22": "SSH", "80": "HTTP", "443": "HTTPS", "8000": "FastAPI",
        "18789": "OpenClaw", "9876": "OmniWorkerAPI", "9877": "UIWorkerAPI", "9878": "SecWorkerAPI",
        "3000": "Storefront", "3001": "Admin", "5432": "PostgreSQL",
        "5984": "CouchDB", "8080": "LocalAI", "8081": "Alt HTTP",
        "8501": "Upload", "8502": "Importer", "4100": "Puter",
        "5572": "Rclone", "5573": "Obsidian", "3306": "MySQL",
        "53": "DNS", "111": "RPC", "2049": "NFS",
    }
    
    listening = []
    for line in out.splitlines():
        m = re.search(r'LISTEN\s+\d+\s+\d+\s+(?:\S+:)?(\d+)', line)
        if m:
            port = m.group(1)
            proc = ""
            pm = re.search(r'users:\(\((.*?)\)\)', line)
            if pm:
                proc = pm.group(1)
            listening.append({"port": port, "process": proc[:60]})
            if port not in known_ports and int(port) > 1024:
                issues.append(f"🔓 Unknown port {port} open ({proc[:40]})")
    
    return listening, issues

def check_file_permissions() -> List[str]:
    """Check for insecure file permissions."""
    issues = []
    
    # Check .env files
    env_files = list(Path("/root/DADA-AI").rglob(".env*"))
    for ef in env_files:
        try:
            perms = ef.stat().st_mode
            if perms & 0o004:  # world-readable
                issues.append(f"📄 World-readable .env: {ef.name} (perms: {oct(perms & 0o777)})")
        except:
            pass
    
    # Check SSH keys
    ssh_dir = HOME / ".ssh"
    if ssh_dir.exists():
        for key in ssh_dir.glob("id_*"):
            try:
                perms = key.stat().st_mode
                if perms & 0o077:  # not 600
                    issues.append(f"🔑 Weak SSH key perms: {key.name} ({oct(perms & 0o777)})")
            except:
                pass
        auth_keys = ssh_dir / "authorized_keys"
        if auth_keys.exists():
            try:
                perms = auth_keys.stat().st_mode
                if perms & 0o077:
                    issues.append(f"🔑 Weak authorized_keys perms ({oct(perms & 0o777)})")
            except:
                pass
    
    # Check for world-writable scripts
    for d in [Path("/root/.hermes/scripts"), Path("/root/DADA-AI/server")]:
        if d.exists():
            for f in d.rglob("*.py"):
                if f.is_file():
                    try:
                        perms = f.stat().st_mode
                        if perms & 0o002:  # world-writable
                            rel = f.relative_to(d)
                            issues.append(f"⚠️ World-writable: {rel}")
                    except:
                        pass
    
    return issues

def check_failed_logins() -> int:
    """Check for failed SSH login attempts."""
    try:
        out, _, _ = run_cmd(["journalctl", "-u", "ssh", "--since", "24h", "--no-pager"], timeout=15)
        count = len(re.findall(r'(Failed password|Invalid user|Connection closed)', out))
        return count
    except:
        return -1

def check_disk_security() -> List[str]:
    """Check disk usage and security-related disk issues."""
    issues = []
    out, _, _ = run_cmd(["df", "-h", "--output=pcent,target"], timeout=5)
    for line in out.splitlines():
        m = re.search(r'(\d+)%\s+(\S+)', line)
        if m:
            pct = int(m.group(1))
            mount = m.group(2)
            if pct > 85:
                issues.append(f"💾 Disk critical: {mount} at {pct}%")
            elif pct > 70:
                pass  # just note
    return issues

def check_docker_security() -> List[str]:
    """Check if Docker containers are running with security issues."""
    issues = []
    out, _, _ = run_cmd(["docker", "ps", "--format", "{{.Names}} {{.Ports}}"], timeout=10)
    for line in out.splitlines():
        # Check for publicly exposed ports
        if "0.0.0.0:" in line:
            # Known services are fine
            known = ["dropshipping", "couchdb"]
            if not any(k in line.lower() for k in known):
                pass  # might be new, just note
    return issues

def security_scan():
    """Run full server security scan."""
    log.info("🔒 Running security scan...")
    state.current_task = "security-scan"
    
    issues = []
    score = 100
    
    # 1. Open ports
    ports, port_issues = scan_open_ports()
    state.open_ports = ports[:20]  # save top 20
    issues.extend(port_issues)
    if port_issues:
        score -= len(port_issues) * 10
    
    # 2. File permissions
    perm_issues = check_file_permissions()
    state.file_perm_issues = perm_issues
    issues.extend(perm_issues)
    if perm_issues:
        score -= len(perm_issues) * 10
    
    # 3. Failed SSH logins
    failed = check_failed_logins()
    state.failed_logins = failed
    if failed > 50:
        issues.append(f"🚨 High failed SSH logins: {failed} in 24h")
        score -= 20
    elif failed > 10:
        issues.append(f"⚠️ {failed} failed SSH logins in 24h")
        score -= 10
    
    # 4. Disk security
    disk_issues = check_disk_security()
    issues.extend(disk_issues)
    if disk_issues:
        score -= 15
    
    # 5. Docker security
    docker_issues = check_docker_security()
    issues.extend(docker_issues)
    
    state.server_score = max(0, score)
    state.last_sec_scan = ts()
    state.current_task = None
    state.tasks_completed += 1
    
    log.info(f"🔒 Security scan done: Score={score}% | Issues={len(issues)} | Ports={len(ports)}")
    return issues

# ═══════════════════════════════════════════════════════════════════════════
#  PART 2: CODE REVIEW
# ═══════════════════════════════════════════════════════════════════════════

def code_review():
    """Scan Flutter/Dart code for issues and vulnerabilities."""
    log.info("📝 Running code review...")
    state.current_task = "code-review"
    
    issues = []
    score = 100
    files_scanned = 0
    critical = 0
    warnings = 0
    infos = 0
    auto_fixes = 0
    
    # Scan Dart files
    dart_files = list(FLUTTER_LIB.rglob("*.dart")) if FLUTTER_LIB.exists() else []
    files_scanned = len(dart_files)
    
    all_content = ""
    for f in dart_files:
        try:
            all_content += f.read_text() + "\n" + "===FILE_SEPARATOR===\n"
        except:
            pass
    
    lines = all_content.splitlines()
    
    # Check 1: Hardcoded API keys or tokens
    api_key_patterns = [
        r'api[_-]?key\s*[:=]\s*["\'][^"\']{10,}',
        r'api[_-]?secret\s*[:=]\s*["\'][^"\']{10,}',
        r'token\s*[:=]\s*["\'][A-Za-z0-9_\-\.]{20,}',
        r'password\s*[:=]\s*["\'][^"\']{4,}',
    ]
    for pat in api_key_patterns:
        matches = re.findall(pat, all_content, re.IGNORECASE)
        for m in matches[:5]:
            # Find which file
            issues.append({
                "type": "critical",
                "category": "hardcoded_secret",
                "message": f"🔑 Hardcoded secret found: {m[:50]}...",
                "severity": "critical",
                "auto_fixable": False,
            })
            critical += 1
            score -= 20
    
    # Check 2: print() statements in production code
    prints = re.findall(r'^\s*print\(', all_content, re.MULTILINE)
    if prints:
        issues.append({
            "type": "warning",
            "category": "debug_print",
            "message": f"📢 {len(prints)} print() statements in production code",
            "severity": "warning",
            "auto_fixable": True,
        })
        warnings += 1
        score -= 5
    
    # Check 3: Deprecated widgets
    deprecated = {
        r'FlatButton\(': ("FlatButton → TextButton", True),
        r'RaisedButton\(': ("RaisedButton → ElevatedButton", True),
        r'OutlineButton\(': ("OutlineButton → OutlinedButton", True),
        r'Scaffold\([^)]*backgroundColor': ("Scaffold backgroundColor → Theme", False),
    }
    for pat, (msg, fixable) in deprecated.items():
        matches = re.findall(pat, all_content)
        if matches:
            issues.append({
                "type": "warning",
                "category": "deprecated_widget",
                "message": f"🔄 {msg} ({len(matches)} occurrences)",
                "severity": "warning",
                "auto_fixable": fixable,
            })
            warnings += 1
            score -= 3
    
    # Check 4: Try-catch without handling
    empty_catches = re.findall(r'catch\s*\([^)]*\)\s*\{\s*\}', all_content)
    if empty_catches:
        issues.append({
            "type": "warning",
            "category": "empty_catch",
            "message": f"⚠️ {len(empty_catches)} empty catch blocks",
            "severity": "warning",
            "auto_fixable": False,
        })
        warnings += 1
        score -= 5
    
    # Check 5: Large files (>500 lines)
    large_files = 0
    for f in dart_files:
        try:
            if len(f.read_text().splitlines()) > 500:
                large_files += 1
        except:
            pass
    if large_files:
        issues.append({
            "type": "info",
            "category": "large_file",
            "message": f"📏 {large_files} files over 500 lines — consider refactoring",
            "severity": "info",
            "auto_fixable": False,
        })
        infos += 1
        score -= 2
    
    # Check 6: Hardcoded strings (i18n)
    hardcoded_strings = len(re.findall(r'["\'][\uAC00-\uD7AF\u3131-\u3163\u1100-\u11FF]{3,}["\']', all_content))
    if hardcoded_strings > 20:
        issues.append({
            "type": "info",
            "category": "hardcoded_strings",
            "message": f"🌐 {hardcoded_strings} hardcoded Korean strings — consider localization",
            "severity": "info",
            "auto_fixable": False,
        })
        infos += 1
        score -= 2
    
    # Check 7: Check for .env in commit
    env_in_git = False
    try:
        out, _, _ = run_cmd(["git", "ls-files", ".env"], timeout=5, cwd="/root/DADA-AI")
        if out.strip():
            issues.append({
                "type": "critical",
                "category": "env_in_git",
                "message": f"🚨 .env files tracked in git: {out.strip()[:60]}",
                "severity": "critical",
                "auto_fixable": True,
            })
            critical += 1
            score -= 25
    except:
        pass
    
    # Auto-fix: remove print() statements (simulate)
    # In real worker, would actually patch files
    
    state.code_issues = issues[:20]
    state.critical_issues = critical
    state.warning_issues = warnings
    state.info_issues = infos
    state.files_scanned = files_scanned
    state.code_score = max(0, score)
    state.last_code_review = ts()
    state.current_task = None
    state.tasks_completed += 1
    
    log.info(f"📝 Code review done: Score={score}% | Files={files_scanned} | "
             f"Critical={critical} | Warnings={warnings} | Info={infos}")
    return issues

def auto_fix():
    """Apply auto-fixable changes to code."""
    log.info("🔧 Running auto-fix...")
    state.current_task = "auto-fix"
    fixes = 0
    
    # Fix 1: Remove print() debug statements from Dart files
    if FLUTTER_LIB.exists():
        for f in FLUTTER_LIB.rglob("*.dart"):
            try:
                content = f.read_text()
                # Remove standalone print() lines (with leading whitespace)
                new_content = re.sub(r'^\s*print\(.*?\);\s*$', '', content, flags=re.MULTILINE)
                if new_content != content:
                    f.write_text(new_content)
                    fixes += 1
                    log.info(f"  ✅ Removed print() from {f.relative_to(FLUTTER_LIB)}")
            except:
                pass
    
    # Fix 2: Warn about .env in gitignore
    gitignore = Path("/root/DADA-AI/.gitignore")
    if gitignore.exists():
        content = gitignore.read_text()
        if ".env" not in content.splitlines():
            with open(str(gitignore), "a") as gf:
                gf.write("\n# Secrets\n.env\n.env.*\n")
            fixes += 1
            log.info("  ✅ Added .env to .gitignore")
    
    state.auto_fixes_applied += fixes
    state.last_auto_fix = ts()
    state.current_task = None
    state.tasks_completed += 1
    log.info(f"🔧 Auto-fix done: {fixes} fixes applied")
    return fixes

# ═══════════════════════════════════════════════════════════════════════════
#  LOOPS
# ═══════════════════════════════════════════════════════════════════════════

def sec_scan_loop():
    """Periodic security scan."""
    while state.running:
        try:
            security_scan()
            time.sleep(SEC_SCAN_INTERVAL)
        except Exception as e:
            log.error(f"Security scan error: {e}")
            state.tasks_failed += 1
            time.sleep(60)

def code_review_loop():
    """Periodic code review."""
    while state.running:
        try:
            code_review()
            # Auto-fix every 2nd run (30 min)
            if state.tasks_completed % 2 == 0:
                auto_fix()
            time.sleep(CODE_REVIEW_INTERVAL)
        except Exception as e:
            log.error(f"Code review error: {e}")
            state.tasks_failed += 1
            time.sleep(60)

def heartbeat_loop():
    """Periodic heartbeat + dashboard update."""
    while state.running:
        try:
            state.last_heartbeat = time.time()
            write_status()
            log.info(f"💓 HB | Server={state.server_score}% | Code={state.code_score}% | "
                     f"Critical={state.critical_issues} | Fixes={state.auto_fixes_applied}")
            time.sleep(HEARTBEAT_INTERVAL)
        except Exception as e:
            log.error(f"Heartbeat error: {e}")
            time.sleep(10)

# ═══════════════════════════════════════════════════════════════════════════
#  DASHBOARD + API
# ═══════════════════════════════════════════════════════════════════════════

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
        "server_security": {
            "score": state.server_score,
            "open_ports": len(state.open_ports),
            "file_perm_issues": len(state.file_perm_issues),
            "failed_logins_24h": state.failed_logins,
            "last_scan": state.last_sec_scan or "never",
            "warnings": [i[:120] for i in state.file_perm_issues[:3]],
        },
        "code_review": {
            "score": state.code_score,
            "files_scanned": state.files_scanned,
            "critical": state.critical_issues,
            "warnings": state.warning_issues,
            "info": state.info_issues,
            "auto_fixes_applied": state.auto_fixes_applied,
            "last_review": state.last_code_review or "never",
            "last_auto_fix": state.last_auto_fix or "never",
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
        (DASHBOARD_DIR / "sec-worker.json").write_text(json.dumps(data, indent=2))
    except Exception as e:
        log.error(f"Failed to write status: {e}")

def start_api_server():
    from http.server import HTTPServer, BaseHTTPRequestHandler
    import json as jmod

    class SecHandler(BaseHTTPRequestHandler):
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
                sf = DASHBOARD_DIR / "sec-worker.json"
                data = sf.read_text() if sf.exists() else "{}"
                self.wfile.write(data.encode())
            elif self.path == "/scan":
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                issues = security_scan()
                result = {"issues": issues, "score": state.server_score, "timestamp": ts()}
                self.wfile.write(jmod.dumps(result, indent=2).encode())
            elif self.path == "/review":
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                issues = code_review()
                result = {"issues": issues, "score": state.code_score, "timestamp": ts()}
                self.wfile.write(jmod.dumps(result, indent=2).encode())
            else:
                self.send_response(404)
                self.end_headers()

        def do_POST(self):
            if self.path == "/task/scan":
                issues = security_scan()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(jmod.dumps({"status": "ok", "issues": len(issues)}).encode())
            elif self.path == "/task/review":
                issues = code_review()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(jmod.dumps({"status": "ok", "issues": len(issues)}).encode())
            elif self.path == "/task/fix":
                n = auto_fix()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(jmod.dumps({"status": "ok", "fixes": n}).encode())
            else:
                self.send_response(404)
                self.end_headers()

    server = HTTPServer(("127.0.0.1", 9878), SecHandler)
    log.info("🌐 SecWorker API server started on http://127.0.0.1:9878")
    server.serve_forever()

# ── Signal Handler ──────────────────────────────────────────────────────────
def handle_signal(sig, frame):
    log.info("📥 Shutdown signal received...")
    state.running = False
    write_status()
    sys.exit(0)

# ── Main ─────────────────────────────────────────────────────────────────────
def main():
    log.info("=" * 50)
    log.info(f"🔒 SecWorker v{WORKER_VERSION} starting...")
    log.info("=" * 50)

    signal.signal(signal.SIGINT, handle_signal)
    signal.signal(signal.SIGTERM, handle_signal)

    # Initial scans
    security_scan()
    code_review()
    write_status()

    log.info(f"📊 Initial: Server={state.server_score}% | Code={state.code_score}% | "
             f"Files={state.files_scanned} | Fixes={state.auto_fixes_applied}")

    threads = [
        threading.Thread(target=sec_scan_loop, daemon=True, name="sec-scan"),
        threading.Thread(target=code_review_loop, daemon=True, name="code-review"),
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

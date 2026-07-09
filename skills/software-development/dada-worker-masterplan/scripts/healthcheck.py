#!/usr/bin/env python3
"""워커 상태 모니터링 — 3서버 클러스터 전체 체크"""
import subprocess, json, sys
from datetime import datetime

def ssh(host, cmd, user=None):
    prefix = f"ssh -o BatchMode=yes -o ConnectTimeout=10 "
    if user: prefix += f"{user}@"
    r = subprocess.run(f"{prefix}{host} \"{cmd}\"", shell=True, capture_output=True, text=True, timeout=15)
    return r.stdout.strip()

checks = {
    "225 Caddy": ("localhost", "curl -so /dev/null -w '%{http_code}' http://localhost/", None),
    "225 API": ("localhost", "curl -so /dev/null -w '%{http_code}' http://localhost:8000/wallet/info", None),
    "110 Matrix": ("185.55.240.110", "curl -so /dev/null -w '%{http_code}' http://localhost:8008/_matrix/static/", "root"),
    "110 STT": ("185.55.240.110", "curl -so /dev/null -w '%{http_code}' http://localhost:8090/health", "root"),
    "110 Docker": ("185.55.240.110", "docker ps --format '{{.Names}} {{.Status}}' | head -5", "root"),
    "VPS3 Alive": ("15.204.211.233", "echo 'ok'", "ubuntu"),
}

all_ok = True
for name, (host, cmd, user) in checks.items():
    try:
        result = ssh(host, cmd, user) if user else subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=10).stdout.strip()
        status = "✅" if "200" in result or "ok" in result or "Up" in result else f"⚠️ {result[:50]}"
        if "⚠️" in status: all_ok = False
        print(f"  {status} {name}")
    except Exception as e:
        print(f"  ❌ {name}: {e}")
        all_ok = False

print(f"\n{'✅ ALL OK' if all_ok else '⚠️ ISSUES FOUND'} — {datetime.now().strftime('%H:%M:%S')}")
sys.exit(0 if all_ok else 1)

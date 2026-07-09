#!/usr/bin/env python3
"""워커 상태 모니터링 - 3서버 워커팜"""

import subprocess
from datetime import datetime

def run(cmd, timeout=10):
    try:
        r = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=timeout)
        return r.stdout.strip()
    except Exception as e:
        return f"error: {e}"

def get_local():
    mem = run("free -h | awk '/Mem:/ {print $2 \" total, \" $3 \" used, \" $4 \" free\"}'")
    cpu = run("nproc")
    load = run("uptime | awk -F'load average:' '{print $2}'")
    disk = run("df -h / | tail -1 | awk '{print $3\"/\"$2}'")
    return {"name": "225", "ip": "185.55.243.225", "mem": mem, "cpu": cpu.strip(), "load": load, "disk": disk}

def get_remote(host, user, name, ip):
    mem = run(f"ssh -o BatchMode=yes -o ConnectTimeout=10 {user}@{host} \"free -h | awk '/Mem:/ {{print \\$2 \\\" total, \\\" \\$3 \\\" used, \\\" \\$4 \\\" free\\\"}}'\"")
    cpu = run(f"ssh {user}@{host} nproc")
    load = run(f"ssh {user}@{host} uptime | awk -F'load average:' '{{print $2}}'")
    disk = run(f"ssh {user}@{host} df -h / | tail -1 | awk '{{print $3\"/\"$2}}'")
    return {"name": name, "ip": ip, "mem": mem, "cpu": cpu.strip(), "load": load, "disk": disk}

s225 = get_local()
s110 = get_remote("185.55.240.110", "root", "110", "185.55.240.110")
svps = get_remote("15.204.211.233", "ubuntu", "VPS3", "15.204.211.233")

now = datetime.now().strftime('%Y-%m-%d %H:%M')
print(f"\n{'='*55}")
print(f"  DADA-AI 워커팜 - {now}")
print(f"{'='*55}")

for s in [s225, s110, svps]:
    icon = {"225": "🟢", "110": "🔵", "VPS3": "🟣"}.get(s["name"], "⚪")
    print(f"\n  {icon} {s['name']} 서버 ({s['ip']})")
    print(f"     RAM:  {s['mem']}")
    print(f"     CPU:  {s['cpu']} Core  |  Load: {s['load']}")
    print(f"     Disk: {s['disk']}")

print(f"\n{'='*55}")

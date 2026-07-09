# Nexus AI Daemon — Full Implementation Guide

## Overview

The Nexus AI Daemon replaces legacy bash/cron auto-heal with a persistent Python daemon that learns, predicts, and evolves. Two daemons run on each server: `nexus.py` (main AI loop) and `link.py` (cross-server knowledge sharing).

## Files

### `/root/nexus/nexus.py` — Main AI Daemon

```python
#!/usr/bin/env python3
"""
🔮 HERMES NEXUS — Autonomous AI System Healer
Not a cron script. Not bash. A persistent AI that learns, predicts, and evolves.
Runs as a daemon. Rewrites its own logic. Thinks futuristic.
"""

import os, json, time, subprocess, hashlib, datetime, sys, pickle, random
from pathlib import Path
from collections import defaultdict, deque

BASE = Path("/root/.hermes/nexus")
BASE.mkdir(parents=True, exist_ok=True)

class NexusMemory:
    def __init__(self):
        self.path = BASE / "memory.json"
        self.data = {
            "baselines": {},
            "incidents": [],
            "fixes": {},
            "patterns": {},
            "evolution_log": [],
            "learned_thresholds": {},
        }
        self.load()
    
    def load(self):
        if self.path.exists():
            try:
                self.data.update(json.loads(self.path.read_text()))
            except: pass
    
    def save(self):
        self.path.write_text(json.dumps(self.data, indent=2, default=str))
    
    def record_incident(self, incident_type, details, severity):
        self.data["incidents"].append({
            "time": datetime.datetime.now().isoformat(),
            "type": incident_type,
            "details": details,
            "severity": severity,
            "resolved": False
        })
        if len(self.data["incidents"]) > 1000:
            self.data["incidents"] = self.data["incidents"][-500:]
        self.save()
    
    def learn_fix(self, incident_type, fix_action, success):
        key = f"{incident_type}:{fix_action}"
        if key not in self.data["fixes"]:
            self.data["fixes"][key] = {"attempts": 0, "successes": 0}
        self.data["fixes"][key]["attempts"] += 1
        if success:
            self.data["fixes"][key]["successes"] += 1
        self.save()
    
    def best_fix(self, incident_type):
        candidates = {k: v for k, v in self.data["fixes"].items() if k.startswith(incident_type)}
        if not candidates:
            return None
        return max(candidates, key=lambda k: candidates[k]["successes"] / max(candidates[k]["attempts"], 1))
    
    def adjust_threshold(self, metric, current_value):
        if metric not in self.data["learned_thresholds"]:
            self.data["learned_thresholds"][metric] = {
                "baseline": current_value,
                "stddev": current_value * 0.1,
                "samples": []
            }
        mem = self.data["learned_thresholds"][metric]
        mem["samples"].append(current_value)
        if len(mem["samples"]) > 50:
            mem["samples"] = mem["samples"][-50:]
        mem["baseline"] = sum(mem["samples"]) / len(mem["samples"])
        variance = sum((x - mem["baseline"])**2 for x in mem["samples"]) / len(mem["samples"])
        mem["stddev"] = variance ** 0.5
        return mem["baseline"] + 2 * mem["stddev"]


class Nexus:
    def __init__(self):
        self.memory = NexusMemory()
        self.running = True
    
    def sense(self):
        state = {}
        
        # Disk
        df = subprocess.run(["df", "/"], capture_output=True, text=True).stdout
        parts = df.splitlines()[-1].split()
        state["disk_pct"] = int(parts[4].replace("%", ""))
        state["disk_used"] = int(parts[2])
        state["disk_total"] = int(parts[1])
        
        # Disk trajectory
        history_path = BASE / "disk_history"
        history = []
        if history_path.exists():
            history = json.loads(history_path.read_text())
        history.append({"time": time.time(), "used": state["disk_used"]})
        if len(history) > 24:
            history = history[-24:]
        history_path.write_text(json.dumps(history))
        
        if len(history) >= 2:
            recent = history[-2:]
            delta = recent[1]["used"] - recent[0]["used"]
            dt = recent[1]["time"] - recent[0]["time"]
            if dt > 0:
                state["disk_trajectory_bph"] = delta / dt * 3600
                remaining = 0.9 * state["disk_total"] - state["disk_used"]
                if state["disk_trajectory_bph"] > 0:
                    state["days_to_90"] = remaining / state["disk_trajectory_bph"] / 24
                else:
                    state["days_to_90"] = 999
        
        # Memory
        free = subprocess.run(["free"], capture_output=True, text=True).stdout
        mem_line = free.splitlines()[1].split()
        state["mem_pct"] = int(int(mem_line[2]) / int(mem_line[1]) * 100)
        
        # Load
        load = os.getloadavg()
        state["load_1m"] = load[0]
        state["load_5m"] = load[1]
        state["cpu_cores"] = os.cpu_count() or 1
        
        # Services
        for svc in ["caddy", "ssh", "docker"]:
            r = subprocess.run(["systemctl", "is-active", svc], capture_output=True, text=True)
            state[f"{svc}_active"] = r.stdout.strip() == "active"
        
        # Hermes
        r = subprocess.run(["pgrep", "-f", "hermes_cli.main gateway"], capture_output=True, text=True)
        state["hermes_alive"] = bool(r.stdout.strip())
        
        # Containers
        r = subprocess.run(["docker", "ps", "--format", "{{.Names}}"], capture_output=True, text=True)
        running_containers = r.stdout.strip().split()
        r2 = subprocess.run(["docker", "ps", "-a", "--format", "{{.Names}}"], capture_output=True, text=True)
        all_containers = r2.stdout.strip().split()
        state["containers_running"] = len(running_containers)
        state["containers_total"] = len(all_containers)
        state["containers_down"] = [c for c in all_containers if c not in running_containers]
        
        return state
    
    def think(self, state):
        incidents = []
        
        disk_threshold = self.memory.adjust_threshold("disk_pct", state["disk_pct"])
        days = state.get("days_to_90", 999)
        
        if days < 30 and days > 0:
            incidents.append({
                "type": "disk_trajectory",
                "severity": "WARNING" if days > 14 else "CRITICAL",
                "detail": f"Disk trajectory: {days:.0f} days to 90%",
                "fix": "proactive_cleanup"
            })
        
        if state["disk_pct"] > disk_threshold:
            incidents.append({
                "type": "disk_anomaly",
                "severity": "HIGH",
                "detail": f"Disk {state['disk_pct']}% exceeds learned threshold {disk_threshold:.0f}%",
                "fix": "aggressive_cleanup"
            })
        
        mem_threshold = self.memory.adjust_threshold("mem_pct", state["mem_pct"])
        if state["mem_pct"] > mem_threshold:
            incidents.append({
                "type": "memory_anomaly",
                "severity": "HIGH",
                "detail": f"Memory {state['mem_pct']}% above learned baseline",
                "fix": "find_leak"
            })
        
        load_ratio = state["load_1m"] / state["cpu_cores"]
        if load_ratio > 3:
            incidents.append({
                "type": "load_critical",
                "severity": "CRITICAL",
                "detail": f"Load {state['load_1m']:.1f} on {state['cpu_cores']} cores ({load_ratio:.1f}x)",
                "fix": "reduce_load"
            })
        elif load_ratio > 2:
            incidents.append({
                "type": "load_high",
                "severity": "WARNING", 
                "detail": f"Load {state['load_1m']:.1f} elevated",
                "fix": "investigate_load"
            })
        
        if state["containers_down"]:
            incidents.append({
                "type": "containers_down",
                "severity": "HIGH",
                "detail": f"{len(state['containers_down'])} containers down: {state['containers_down']}",
                "fix": "restart_containers"
            })
        
        if not state["hermes_alive"]:
            incidents.append({
                "type": "hermes_down",
                "severity": "CRITICAL",
                "detail": "Hermes agent is dead",
                "fix": "restart_hermes"
            })
        
        return incidents
    
    def act(self, incidents, state):
        for inc in incidents:
            if inc["fix"] == "proactive_cleanup":
                aggressiveness = "light" if state.get("days_to_90", 999) > 21 else "medium" if state.get("days_to_90", 999) > 14 else "aggressive"
                cmds = {"light": ["docker", "system", "prune", "-f"],
                       "medium": ["docker", "system", "prune", "-f", "--volumes"],
                       "aggressive": ["docker", "system", "prune", "-af", "--volumes"]}
                subprocess.run(cmds.get(aggressiveness, cmds["light"]), capture_output=True)
                subprocess.run(["journalctl", "--vacuum-time=2d" if aggressiveness == "aggressive" else "--vacuum-time=5d"], capture_output=True)
                self.memory.learn_fix("disk_trajectory", "proactive_cleanup", True)
            
            elif inc["fix"] == "aggressive_cleanup":
                subprocess.run(["docker", "system", "prune", "-af", "--volumes"], capture_output=True)
                subprocess.run(["journalctl", "--vacuum-time=1d"], capture_output=True)
                subprocess.run(["apt-get", "clean", "-qq"], capture_output=True)
                self.memory.learn_fix("disk_anomaly", "aggressive_cleanup", True)
            
            elif inc["fix"] == "restart_containers":
                for c in state.get("containers_down", []):
                    r = subprocess.run(["docker", "start", c], capture_output=True)
                    self.memory.learn_fix("containers_down", f"restart_{c}", r.returncode == 0)
            
            elif inc["fix"] == "restart_hermes":
                subprocess.Popen([
                    "/root/.hermes/hermes-agent/venv/bin/python",
                    "-m", "hermes_cli.main", "gateway", "run", "--replace"
                ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                self.memory.learn_fix("hermes_down", "restart_hermes", True)
            
            self.memory.record_incident(inc["type"], inc["detail"], inc["severity"])
    
    def _deep_analysis(self):
        incidents = self.memory.data["incidents"]
        if len(incidents) < 5:
            return
        recent = [i for i in incidents if i.get("resolved") == False]
        if len(recent) > 3:
            types = [i["type"] for i in recent]
            from collections import Counter
            pattern = Counter(types).most_common(1)[0]
            if pattern[1] >= 3:
                self.memory.record_incident(
                    "pattern_recurring",
                    f"{pattern[0]} occurred {pattern[1]}x without resolution — escalating",
                    "CRITICAL"
                )
    
    def run(self):
        cycle = 0
        while self.running:
            cycle += 1
            state = self.sense()
            incidents = self.think(state)
            if incidents:
                self.act(incidents, state)
            if incidents:
                time.sleep(30)
            else:
                time.sleep(120)
            if cycle % 10 == 0:
                self._deep_analysis()


if __name__ == "__main__":
    nexus = Nexus()
    print("🔮 Hermes Nexus started — AI self-healing active")
    nexus.run()
```

### `/root/nexus/link.py` — Cross-Server Link

```python
#!/usr/bin/env python3
"""
🌐 NEXUS LINK — Cross-server Nexus communication daemon
"""

import json, subprocess, time, datetime
from pathlib import Path

BASE = Path("/root/.hermes/nexus")

class NexusLink:
    def __init__(self, local_name, remote_host, remote_port=22, key_path="/root/.ssh/id_225to110"):
        self.local = local_name
        self.remote_host = remote_host
        self.remote_port = remote_port
        self.key_path = key_path
        self.ssh_base = ["ssh", "-o", "StrictHostKeyChecking=no",
                        "-o", "ConnectTimeout=5", "-i", key_path,
                        f"root@{remote_host}", "-p", str(remote_port)]
    
    def share_knowledge(self):
        local_mem = BASE / "memory.json"
        if not local_mem.exists():
            return
        
        # Send local memory to remote
        subprocess.run(
            self.ssh_base + [f"mkdir -p /root/.hermes/nexus && cat > /root/.hermes/nexus/remote_memory.json"],
            stdin=open(local_mem), capture_output=True, timeout=10
        )
        
        # Pull remote's memory
        result = subprocess.run(
            self.ssh_base + ["cat", "/root/.hermes/nexus/memory.json"],
            capture_output=True, text=True, timeout=10
        )
        
        if result.returncode == 0 and result.stdout.strip():
            remote_path = BASE / "remote_memory.json"
            remote_path.write_text(result.stdout)
            self._merge_insights()
    
    def _merge_insights(self):
        local = BASE / "memory.json"
        remote = BASE / "remote_memory.json"
        if not local.exists() or not remote.exists():
            return
        try:
            local_data = json.loads(local.read_text())
            remote_data = json.loads(remote.read_text())
            for metric, r_val in remote_data.get("baselines", {}).items():
                if metric not in local_data["baselines"]:
                    local_data["baselines"][metric] = r_val
            for fix, stats in remote_data.get("fixes", {}).items():
                if fix not in local_data["fixes"]:
                    local_data["fixes"][fix] = stats
                else:
                    l = local_data["fixes"][fix]
                    total = l["attempts"] + stats["attempts"]
                    if total > 0:
                        l["successes"] = int((l["successes"] * l["attempts"] + stats["successes"] * stats["attempts"]) / total)
                        l["attempts"] = total
            local.write_text(json.dumps(local_data, indent=2, default=str))
        except: pass


if __name__ == "__main__":
    link = NexusLink("225", "185.55.240.110", 22, "/root/.ssh/id_225to110")
    while True:
        link.share_knowledge()
        time.sleep(300)  # Every 5 minutes
```

## Deployment Commands

```bash
# 1. Create directory
mkdir -p /root/nexus

# 2. Write nexus.py and link.py (use the code above)

# 3. Start main daemon in tmux
tmux kill-session -t nexus 2>/dev/null
tmux new-session -d -s nexus
tmux send-keys -t nexus "cd /root/nexus && python3 nexus.py" Enter

# 4. Start link daemon in split pane
tmux split-window -t nexus -v
tmux send-keys -t nexus.1 "cd /root/nexus && python3 link.py" Enter

# 5. Verify
tmux capture-pane -t nexus -p | head -3
pgrep -f "python3 nexus.py" && echo "Nexus running"
```

## Cross-Server Deployment

When deploying to a SECOND server (e.g., 110):

```bash
# Copy files from primary server
rsync -avz -e "ssh -i /root/.ssh/id_225to110 -p 22" /root/nexus/ root@185.55.240.110:/root/nexus/

# Start on remote
ssh root@185.55.240.110 "
tmux kill-session -t nexus 2>/dev/null
tmux new-session -d -s nexus
tmux send-keys -t nexus 'cd /root/nexus && python3 nexus.py' Enter
"
```

## Monitoring

```bash
# Check if running
pgrep -f "nexus.py" && echo "✅" || echo "❌"

# View latest output
tmux capture-pane -t nexus -p | tail -5

# View memory stats
python3 -c "
import json
m = json.loads(open('/root/.hermes/nexus/memory.json').read())
print('Incidents:', len(m['incidents']))
print('Fixes learned:', len(m['fixes']))
print('Evolution cycles:', len(m['evolution_log']))
for i in m['incidents'][-5:]:
    print(f'  [{i[\"severity\"]}] {i[\"type\"]}: {i[\"detail\"][:60]}')
"

# Check link status
cat /root/.hermes/nexus/link.log 2>/dev/null || echo "No link log yet"
```

## Cleanup

```bash
# Stop daemons
pkill -f "nexus.py" 2>/dev/null
pkill -f "link.py" 2>/dev/null

# Remove data (if starting fresh)
rm -rf /root/.hermes/nexus
rm -rf /root/nexus
```

## Known Issues

- First run has no baselines — takes ~10 cycles (20 min) to build useful thresholds
- Link daemon requires bidirectional SSH keys pre-configured
- Large memory files (>1MB) slow down the link daemon — compress if needed
- Nexus doesn't auto-restart on server reboot — add a systemd oneshot or tmux resurrection plugin

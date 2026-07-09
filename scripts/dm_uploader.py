#!/usr/bin/env python3
"""
DM External URL Uploader - USADISK 다운로드 파일 → 110 서버 → DM 등록
1분마다 실행 가능, DM rate limit에 맞춰 천천히 업로드
"""
import os, sys, json, time, subprocess, requests
from urllib.parse import quote
from datetime import datetime

# ─── Config ───
DM_API_BASE = "https://api.dailymotion.com"
DM_KEY = "b130f5908701ed71bf96"
DM_SECRET = "a2dc857a67aa8e6c11cf1df2f013e55ade29bbf3"
DM_USER = "buldak747@gmail.com"
DM_PASS = "Interpia_3337"

HOST_110 = "185.55.240.110"
HOST_110_PORT = 2222
HOST_110_PASS = "Zu4rtnfsv"
HOST_110_VIDEO_DIR = "/var/www/videos"
HOST_110_VIDEO_URL = f"http://{HOST_110}:8082/videos"

DOWNLOAD_DIR = "/mnt/usadisk-s3"
STATE_FILE = os.path.expanduser("~/ott-project/data/dm_uploaded.json")

# ─── Helpers ───

def get_token():
    resp = requests.post(f"{DM_API_BASE}/oauth/token", data={
        "client_id": DM_KEY, "client_secret": DM_SECRET,
        "grant_type": "password", "username": DM_USER, "password": DM_PASS,
        "scope": "manage_videos",
    }, timeout=15)
    data = resp.json()
    if "access_token" in data:
        return data["access_token"]
    print(f"❌ DM auth: {data.get('error_description', '?')}")
    return None

def load_state():
    if os.path.exists(STATE_FILE):
        with open(STATE_FILE) as f:
            return json.load(f)
    return {"uploaded": [], "last_run": None, "today_count": 0, "today_date": ""}

def save_state(state):
    os.makedirs(os.path.dirname(STATE_FILE), exist_ok=True)
    with open(STATE_FILE, "w") as f:
        json.dump(state, f, indent=2, ensure_ascii=False)

def scp_to_110(file_path):
    filename = os.path.basename(file_path)
    cmd = ["sshpass", "-p", HOST_110_PASS, "scp", "-P", str(HOST_110_PORT),
           "-o", "StrictHostKeyChecking=no", file_path,
           f"root@{HOST_110}:{HOST_110_VIDEO_DIR}/"]
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
    if result.returncode == 0:
        encoded = quote(filename)
        return f"{HOST_110_VIDEO_URL}/{encoded}"
    print(f"  ❌ SCP failed: {result.stderr[:200]}")
    return None

def register_dm(token, video_url, title, channel="tv"):
    resp = requests.post(f"{DM_API_BASE}/me/videos", data={
        "url": video_url, "title": title, "channel": channel,
        "published": "true", "private": "false", "is_created_for_kids": "false",
    }, headers={"Authorization": f"Bearer {token}"}, timeout=30)
    if resp.status_code == 200:
        return resp.json()["id"]
    return None

# ─── Main ───

def main():
    state = load_state()
    today = datetime.now().strftime("%Y-%m-%d")
    
    # Reset daily counter if new day
    if state["today_date"] != today:
        state["today_count"] = 0
        state["today_date"] = today
    
    # Check daily limit
    if state["today_count"] >= 9:
        return  # Silent exit - rate limited
    
    # Get token
    token = get_token()
    if not token:
        return
    
    # Get unprocessed MP4 files sorted by size (smallest first)
    all_files = sorted([f for f in os.listdir(DOWNLOAD_DIR) if f.endswith('.mp4')],
                       key=lambda f: os.path.getsize(os.path.join(DOWNLOAD_DIR, f)))
    
    uploaded_set = set(state["uploaded"])
    pending = [f for f in all_files if f not in uploaded_set]
    if not pending:
        return  # Silent exit - nothing pending
    
    uploaded_any = False
    
    for fname in pending:
        if state["today_count"] >= 9:
            break
        
        file_path = os.path.join(DOWNLOAD_DIR, fname)
        size_mb = os.path.getsize(file_path) / (1024*1024)
        
        # Step 1: SCP to 110
        dm_url = scp_to_110(file_path)
        if not dm_url:
            continue
        
        # Step 2: Register with DM
        title = os.path.splitext(fname)[0].replace("_", " ").replace("-", " ")
        video_id = register_dm(token, dm_url, title)
        if video_id:
            uploaded_any = True
            state["uploaded"].append(fname)
            state["today_count"] += 1
            os.remove(file_path)
        else:
            # Wait and retry once
            time.sleep(10)
            token = get_token()
            if token:
                video_id = register_dm(token, dm_url, title)
                if video_id:
                    uploaded_any = True
                    state["uploaded"].append(fname)
                    state["today_count"] += 1
                    os.remove(file_path)
            else:
                break
        
        # Cleanup 110 old files (>5min old, already fetched by DM)
        subprocess.run(["sshpass", "-p", HOST_110_PASS, "ssh", "-p", str(HOST_110_PORT),
                       "-o", "StrictHostKeyChecking=no", f"root@{HOST_110}",
                       f"find {HOST_110_VIDEO_DIR} -name '*.mp4' -type f -mmin +5 -delete"],
                      capture_output=True, timeout=30)
        
        save_state(state)
        
        if not video_id:
            break  # Stop on failure
    
    if uploaded_any:
        remaining = len(pending) - state["today_count"]
        print(f"✅ DM Upload: {state['today_count']} today | ~{remaining} files remaining")
    
    save_state(state)

if __name__ == "__main__":
    main()

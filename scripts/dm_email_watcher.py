#!/usr/bin/env python3
"""DM verification email watcher - checks for new Dailymotion verification emails."""
import json
import os
import sys
import time
from datetime import datetime, timezone

LOG_DIR = "/var/log/mailgun-emails"
STATE_FILE = "/tmp/dm_email_watcher_last.txt"

def get_last_check():
    try:
        with open(STATE_FILE) as f:
            return f.read().strip()
    except:
        return ""

def set_last_check(val):
    with open(STATE_FILE, "w") as f:
        f.write(val)

def main():
    last = get_last_check()
    
    files = sorted([f for f in os.listdir(LOG_DIR) if f.endswith('.json')])
    if not files:
        print("[SILENT]")
        return
    
    latest = files[-1]
    if latest == last:
        print("[SILENT]")
        return
    
    # Read latest email
    with open(os.path.join(LOG_DIR, latest)) as f:
        data = json.load(f)
    
    sender = data.get('from', '').lower()
    subject = data.get('subject', '')
    to = data.get('recipient', data.get('to', ''))
    
    if 'dailymotion' in sender and 'verification' in subject.lower():
        # Extract verification code
        code = subject.split('is your')[0].strip() if 'is your' in subject else ''
        body = data.get('body-plain', '')
        
        print(f"📬 DM 인증메일 도착!")
        print(f"  To: {to}")
        print(f"  Subject: {subject}")
        if code:
            print(f"  🔑 인증코드: {code}")
        print(f"  만료: 3시간")
        
        set_last_check(latest)
    elif 'dailymotion' in sender:
        print(f"📬 DM 메일 도착: {subject}")
        print(f"  To: {to}")
        set_last_check(latest)
    else:
        set_last_check(latest)
        print("[SILENT]")

if __name__ == "__main__":
    main()

#!/bin/bash
# USADISK → Dailymotion Upload (multi-account rotation)
# Uses the proper async pipeline with 52 accounts
cd /root/ott-project
source venv/bin/activate
python3 usadisk_upload.py --rotate 2>&1

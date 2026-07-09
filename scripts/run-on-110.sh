#!/bin/bash
# run-on-110.sh — Execute a command on 110 server (185.55.240.110) via SSH
# Usage: run-on-110.sh <command>

ssh -o StrictHostKeyChecking=no -o BatchMode=yes -o ConnectTimeout=10 root@185.55.240.110 "cd /root && $*"

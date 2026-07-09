#!/bin/bash
# run-on-vps3.sh — Execute a command on the 3rd server (15.204.211.233) via SSH
# Usage: run-on-vps3.sh <command>
# Example: run-on-vps3.sh "free -h && nproc"
# Example: run-on-vps3.sh "docker ps 2>/dev/null || echo 'no docker'"

ssh -o StrictHostKeyChecking=no -o BatchMode=yes -o ConnectTimeout=10 ubuntu@15.204.211.233 "cd /home/ubuntu && $*"

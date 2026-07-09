#!/bin/bash

# Ensure systemctl is available if Tailscale is managed by it
if command -v systemctl &> /dev/null; then
    TAILSCALE_SERVICE_COMMAND="sudo systemctl"
else
    # Fallback for manual tailscaled management
    TAILSCALE_SERVICE_COMMAND="sudo /usr/sbin/tailscaled --state=/var/lib/tailscale/tailscaled.state --socket=/run/tailscale/tailscaled.sock --port=41641"
fi

STATUS=$(sudo tailscale status 2>&1)

if echo "$STATUS" | grep -q "not running"; then
    echo "Tailscale is not running. Attempting to start..."
    # Try systemctl first, then fallback to manual start if service not found
    if command -v systemctl &> /dev/null && sudo systemctl is-system-running &> /dev/null; then
        sudo systemctl start tailscale || $TAILSCALE_SERVICE_COMMAND > /var/log/tailscaled.log 2>&1 &
    else
        $TAILSCALE_SERVICE_COMMAND > /var/log/tailscaled.log 2>&1 &
    fi
    sleep 5 # Wait for it to start
    NEW_STATUS=$(sudo tailscale status 2>&1)
    if echo "$NEW_STATUS" | grep -q "active"; then
        echo "Tailscale successfully started."\n        exit 0
    else
        echo "Failed to start Tailscale. Status: $NEW_STATUS"\n        exit 1
    fi
elif ! echo "$STATUS" | grep -q "active"; then
    echo "Tailscale is not active or connected. Attempting to restart..."
    # Try systemctl restart, then fallback to kill and manual start
    if command -v systemctl &> /dev/null && sudo systemctl is-system-running &> /dev/null; then
        sudo systemctl restart tailscale || (sudo killall tailscaled && $TAILSCALE_SERVICE_COMMAND > /var/log/tailscaled.log 2>&1 &)
    else
        sudo killall tailscaled >/dev/null 2>&1 || true # Kill if running
        $TAILSCALE_SERVICE_COMMAND > /var/log/tailscaled.log 2>&1 &
    fi
    sleep 5
    NEW_STATUS=$(sudo tailscale status 2>&1)
    if echo "$NEW_STATUS" | grep -q "active"; then
        echo "Tailscale successfully restarted and active."
        exit 0
    else
        echo "Failed to get Tailscale active. Status: $NEW_STATUS"\n        exit 1
    fi
else
    echo "Tailscale is running and active."
    exit 0
fi

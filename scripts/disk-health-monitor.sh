#!/bin/bash
THRESHOLD=80
DISK_USAGE=$(df -h / | awk 'NR==2 {print $5}' | sed 's/%//g')

if (( DISK_USAGE > THRESHOLD )); then
    MESSAGE="CRITICAL: Disk usage is ${DISK_USAGE}% on /. Attempting to run disk cleanup."
    echo "$MESSAGE"
    
    # Run the existing disk cleanup script
    /root/.hermes/scripts/disk-cleanup.sh
    CLEANUP_EXIT_CODE=$?

    if [ $CLEANUP_EXIT_CODE -eq 0 ]; then
        echo "Disk cleanup script ran successfully."
        NEW_DISK_USAGE=$(df -h / | awk 'NR==2 {print $5}' | sed 's/%//g')
        if (( NEW_DISK_USAGE < THRESHOLD )); then
            echo "SUCCESS: Disk usage reduced to ${NEW_DISK_USAGE}% after cleanup."
        else
            echo "WARNING: Disk usage is still ${NEW_DISK_USAGE}% after cleanup. Manual intervention might be needed."
        fi
    else
        echo "ERROR: Disk cleanup script failed with exit code $CLEANUP_EXIT_CODE. Manual intervention is required." # send to origin
    fi
    exit 1 # Indicate an issue (cron job reports error)
else
    echo "Disk usage is ${DISK_USAGE}%. All good."
    exit 0 # Indicate success
fi

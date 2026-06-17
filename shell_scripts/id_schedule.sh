#!/bin/bash

VENV_PATH="/data/aadhaarmask/masking"
SCRIPT_PATH="/data/aadhaarmask/identification_main.py"
LOCK_FILE="/tmp/identification_script.lock"

# Check if lock file exists and process is still running
if [ -f "$LOCK_FILE" ] && kill -0 "$(cat $LOCK_FILE)" 2>/dev/null; then
    echo "[$(date)] Script is already running (PID: $(cat $LOCK_FILE))" >> /data/workflow_v2/cronlogs/id_cron_job.log
    exit 1
fi

# Write current PID to lock file
echo $$ > "$LOCK_FILE"

# Activate venv and run the script
source "$VENV_PATH/bin/activate"

cd "/data/aadhaarmask"

python3.11 "$SCRIPT_PATH" >> /data/workflow_v2/cronlogs/id_cron_job.log 2>&1

# Remove lock file after execution
rm -f "$LOCK_FILE"

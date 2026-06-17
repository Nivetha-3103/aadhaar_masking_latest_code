#!/bin/bash

VENV_PATH="/data/utility/mutility"
SCRIPT_PATH="/data/workflow_v2/output_creation/outputfilecreation_main.py"
LOCK_FILE="/tmp/output_script.lock"

# Check if lock file exists and process is still running
if [ -f "$LOCK_FILE" ] && kill -0 "$(cat $LOCK_FILE)" 2>/dev/null; then
    echo "[$(date)] Script is already running (PID: $(cat $LOCK_FILE))" >> /data/workflow_v2/cronlogs/output_cron_job.log
    exit 1
fi

# Write current PID to lock file
echo $$ > "$LOCK_FILE"

# Activate venv and run the script
source "$VENV_PATH/bin/activate"
python3.11 "$SCRIPT_PATH" >> /data/workflow_v2/cronlogs/output_cron_job.log 2>&1

# Remove lock file after execution
rm -f "$LOCK_FILE"
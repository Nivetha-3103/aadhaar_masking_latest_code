#!/bin/bash

source /data/aadhaarmask/masking/bin/activate

if ! pgrep -f "gunicorn.*realtime_pwsgi:app" > /dev/null
then
    echo "$(date): Gunicorn not running. Restarting..." >> /data/aadhaarmask/realtime_restart.log
    cd /data/aadhaarmask
    nohup gunicorn -w 1 -b 0.0.0.0:8088 realtime_pwsgi:app --timeout 300 > realtime_nohup.out 2>&1 &
else
    echo "$(date): Gunicorn is running."  >> /data/aadhaarmask/realtime_restart.log
fi
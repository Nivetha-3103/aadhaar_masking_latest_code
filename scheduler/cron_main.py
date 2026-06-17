import os
import pyodbc
import subprocess
from dotenv import load_dotenv
from urllib.parse import quote_plus

try:
   subprocess.run("crontab -r", shell=True, check=True)
except Exception as e:
   print(f"{e}")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
env_path = os.path.join(BASE_DIR, '.env.cron')
if not os.path.exists(env_path):
    env_path = os.path.join(BASE_DIR, 'config', '.env.cron')
load_dotenv(dotenv_path=env_path)

SQL_SERVER = os.getenv("SQL_SERVER")
SQL_DATABASE = os.getenv("SQL_DATABASE")
SQL_USERNAME = os.getenv("SQL_USERNAME")
#SQL_PASSWORD = quote_plus(os.getenv("SQL_PASSWORD"))
SQL_PASSWORD = os.getenv("SQL_PASSWORD")
SQL_DRIVER = os.getenv("SQL_DRIVER", "ODBC Driver 18 for SQL Server")

try:
    conn = pyodbc.connect(
        f"DRIVER={SQL_DRIVER};"
        f"SERVER={SQL_SERVER};"
        f"DATABASE={SQL_DATABASE};"
        f"UID={SQL_USERNAME};"
        f"PWD={SQL_PASSWORD};"
        f"TrustServerCertificate=yes;"
    )
except Exception as e:
    print(f"Database connection failed: {e}")
    exit(1)

cursor = conn.cursor()

default_crontab_lines = [
    "* * * * * /data/aadhaarmask/restart_watchdog.sh >> /data/workflow_v2/runner_log/watchdog_runner.log 2>&1\n",
    "#* * * * * /data/workflow_v2/shell_scripts/stroage_schedule.sh >> /data/workflow_v2/runner_log/str_runner.log 2>&1\n",
    "#* * * * * /data/workflow_v2/shell_scripts/cron_schedule.sh >> /data/workflow_v2/runner_log/cron_runner.log 2>&1\n"
]

try:
    cursor.execute("""
        SELECT ProcessName, Action, ScheduleDate 
        FROM ProcessHealthCheck 
        WHERE ProcessName IN (
            'Download','Output Creation','Middleware','Identification',
            'Workers','Extraction','Zip','Upload'
        )
    """)
    rows = cursor.fetchall()
except Exception as e:
    print(f"Failed to fetch data from DB: {e}")
    conn.close()
    exit(1)

db_data = {
    row.ProcessName.strip().lower().replace(" ", "_"): {
        "status": row.Action.strip().lower(),
        "schedule": str(row.ScheduleDate).strip()
    } for row in rows
}

process_script_map = {
    "download": "du",
    "extraction": "ext",
    "workers": "workers",
    "identification": "id",
    "middleware": "mw",
    "output_creation": "out",
    "upload": "up",
    "zip": "zip"
}

updated_crontab = list(default_crontab_lines)

for process_key, data in db_data.items():
    script_suffix = process_script_map.get(process_key, process_key)
    script_path = f"/data/workflow_v2/shell_scripts/{script_suffix}_schedule.sh"
    log_path = f"/data/workflow_v2/runner_log/{script_suffix}_runner.log"

    try:
        interval = int(data["schedule"])
        if interval <= 0:
            continue
    except ValueError:
        continue

    cron_timing = f"*/{interval} * * * *" if interval > 1 else "* * * * *"
    cron_command = f"{cron_timing} {script_path} >> {log_path} 2>&1"

    if data["status"] == "start":
        updated_crontab.append(f"{cron_command}\n")
    else:
        updated_crontab.append(f"# {cron_command}\n")

res = ''.join(updated_crontab)
process = subprocess.Popen(['crontab', '-'], stdin=subprocess.PIPE)
process.communicate(input=res.encode())

cursor.close()
conn.close()

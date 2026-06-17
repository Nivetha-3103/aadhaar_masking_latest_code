# Aadhaar Masking Pipeline — Deployment Guide (Linux / RHEL)

This guide describes how to deploy and operate the Aadhaar Masking pipeline on a **RHEL/Linux** server. All commands, paths, service/lock names, cron schedules, and scripts are derived from the actual codebase and deployment artifacts in this repository.

---

## 1. Target Layout & Conventions

The system is deployed across two trees and two Python virtualenvs (as referenced throughout the shell scripts and code):

| Path | Purpose |
|------|---------|
| `/data/workflow_v2/` | Main pipeline repo (download, extraction, worker, middleware, output_creation, zip, upload, storage_checkup, scheduler, shell_scripts) |
| `/data/aadhaarmask/` | Identification scripts, ML model weights, Realtime Masking API, watchdog |
| `/data/utility/mutility/` | **Virtualenv** for workflow_v2 stages (lightweight) |
| `/data/aadhaarmask/masking/` | **Virtualenv** for identification + masking API (heavy ML deps) |
| `/data/Aadhaar/` | Shared working data: `Input/`, `extracted_files/`, `pickle_input/`, `pickle_output/`, `Output/` |
| `/data/workflow_v2/cronlogs/` | Per‑stage cron wrapper logs |
| `/data/workflow_v2/runner_log/` | Per‑stage cron runner redirection logs |

Python interpreter used everywhere: **`python3.11`**.

---

## 2. Server Prerequisites

### OS packages (RHEL)
```bash
# Build/runtime essentials
sudo dnf install -y gcc gcc-c++ make python3.11 python3.11-devel cronie

# ODBC + Microsoft SQL Server driver 18
#   (add the Microsoft RHEL repo first, then:)
sudo ACCEPT_EULA=Y dnf install -y msodbcsql18 unixODBC unixODBC-devel

# File/format tooling required by extraction, identification, output creation
sudo dnf install -y poppler-utils    # pdf2image (pdftoppm)
sudo dnf install -y file-libs        # libmagic (python-magic)
sudo dnf install -y p7zip p7zip-plugins
# RAR support: install 'unrar' or 'unar' (EPEL/RPM Fusion) for rarfile
```

Additional native libraries are typically required by the ML stack (OpenCV, PaddleOCR/PaddlePaddle): e.g. `mesa-libGL`, `glib2`. Install as prompted by import errors.

### Network / access
- TCP access to **SQL Server** `10.21.42.17,1433` (prod DB `abhi_maskv5`).
- TCP access to the **OmniDocs** upload/update/delete API hosts (see `upload_code/.env`).
- The DMS download utility (`run.sh`) and its connectivity to OmniDocs.
- Localhost port **8088** (masking API) and **5050** (dashboard API) free.

### Service account
- A user that owns `/data/...`, can run `crontab`, and can execute the shell wrappers.

---

## 3. Python Environment Setup

Create the two virtualenvs and install dependencies.

```bash
# 1) Workflow venv (lightweight pipeline stages)
python3.11 -m venv /data/utility/mutility
source /data/utility/mutility/bin/activate
pip install --upgrade pip
pip install -r /data/workflow_v2/download_utility/requirements.txt
pip install -r /data/workflow_v2/extraction/requirements.txt
pip install -r /data/workflow_v2/worker/requirements.txt
pip install -r /data/workflow_v2/middleware/requirements.txt
pip install -r /data/workflow_v2/output_creation/requirements.txt
# upload/zip/storage/scheduler have no requirements file; they need:
pip install pyodbc python-dotenv requests pandas psutil flask flask-sqlalchemy sqlalchemy pytz
deactivate

# 2) Masking venv (identification + realtime API, heavy ML)
python3.11 -m venv /data/aadhaarmask/masking
source /data/aadhaarmask/masking/bin/activate
pip install --upgrade pip
pip install -r /data/workflow_v2/identification/requirements.txt
# Realtime masking API extras (not in a requirements file):
pip install flask gunicorn paddleocr paddlepaddle transformers torch qrdet \
            pycryptodome ultralytics pdf2image PyMuPDF python-magic joblib opencv-python pillow
deactivate
```

> `middleware/output_creation` use `pycryptodome` (imported as `Crypto`) and `python-magic`; ensure these resolve (`python-magic-bin` is Windows‑only — on Linux use system `libmagic` + `python-magic`).

### ML model weights (must be placed manually)
| File / dir | Used by | Expected location |
|------------|---------|-------------------|
| `yollox_extended_last.pt` | Identification YOLO | `/data/aadhaarmask/yollox_extended_last.pt` |
| `yollo11m_last.pt` | Masking API YOLO | `realtimeapi` working dir / `/data/aadhaarmask` |
| `model_layoutlm` | Masking API LayoutLM | masking API working dir |
| `text_image_orientation_infer/` | Masking API orientation | masking API working dir |
| `.model/` | QR detector weights | identification & masking working dirs |

---

## 4. Dependency Installation — summary of per‑stage requirements

| Stage | requirements.txt? | Key libs |
|-------|-------------------|----------|
| download_utility | yes | pandas, pyodbc, python-dotenv, extract-msg |
| extraction | yes | Flask, Flask-SQLAlchemy, pyodbc, py7zr, rarfile, extract_msg, PyPDF2 |
| worker | yes | Flask, Flask-SQLAlchemy, SQLAlchemy, pyodbc |
| middleware | yes | Flask, Flask-SQLAlchemy, pyodbc (+ pycryptodome, requests, psutil) |
| output_creation | yes | + ultralytics, pdf2image, PyMuPDF, joblib, opencv, python-magic |
| identification | yes | ultralytics, pdf2image, PyMuPDF, joblib, opencv, olefile, python-magic, qrdet |
| realtimeapi | no | flask, gunicorn, paddleocr, paddlepaddle, transformers/torch, qrdet, pycryptodome |
| upload_code / zip / storage_checkup / scheduler | no | pyodbc, requests, pytz, psutil, python-dotenv (storage/scheduler use SQLAlchemy too) |
| dashboard_apis | yes | Flask, Flask-SQLAlchemy, Flask-CORS, SQLAlchemy, python-dotenv (+ pyodbc / python-tds) |

---

## 5. Configuration Setup

Each stage reads a dotenv file from its own directory (fallback `<dir>/config/<file>`). Review and set every one before go‑live:

| File | Notes |
|------|-------|
| `download_utility/.env.downloads` | DB, `SQL_VIEW_NAME`, `BAT_FILEPATH` (DMS `run.sh`), Input/Success/Reject/Download folders, `DOWNLOAD_LIMIT`, `SQL_VIEW_LIMIT`, `SHARED_PATH`, `STORAGEPATH`, `MEMORY_USAGE_THRESHOLD_PERCENT`, status strings, `VALID_EXTENSIONS`. |
| `extraction/.env.extraction` | DB, `SHARED_FOLDER=/data/Aadhaar/extracted_files`, `LIMIT`, `FILE_OPERATION`, `INVALID_EXTENSIONS`, `ARCHIVE_EXTENSIONS`, status strings. |
| `worker/.env.workers` | DB, `NO_OF_WORKERS`, `IDENTIFICATION_STATUS`, `LIMIT`. **Currently points at UAT DB** — switch to prod. |
| `identification/.env.identification` | DB, `OUTPUT_FOLDER=/data/Aadhaar/pickle_input`, `WORKERS_STATUS=Worker 1`, status strings, `MEMORY_USAGE_THRESHOLD_PERCENT=95`. |
| `middleware/.env.middleware` | DB, `API_URL`, `OUTPUT_FOLDER=/data/Aadhaar/pickle_output`, `MAX_TRY`, `TIME_DELAY`, status strings. **Verify `API_URL` matches the masking API port (8088).** |
| `output_creation/.env.outputfilecreation` | DB, `OUTPUT_FOLDER=/data/Aadhaar/Output`, `LIMIT`, `RETRY_*`. |
| `upload_code/.env` | `ENVIRONMENT=PROD\|UAT` switch; per‑env DB + 3 OmniDocs API URLs/creds; `MAX_THREADS`. |
| `storage_checkup/.env.storage`, `scheduler/.env.cron` | DB + `STORAGEPATH`. |
| `dashboard_apis/.env` | `SQL_SERVER`, `SQL_DATABASE`, `SQL_USERNAME/PASSWORD` (blank = Trusted Connection), `DAYS`. |
| `dashboard_ui/.env` | `VITE_BASE_URL=http://127.0.0.1:5050/api`, refresh/UX settings. |

**Security hardening (do before production):**
- `.env` files contain **plaintext DB and OmniDocs passwords and the AES key/IV** — restrict permissions (`chmod 600`), keep out of any public VCS, and rotate credentials.
- `zip/zip_Creation.py` has a **hard‑coded UAT connection string** and `OUTPUT_ZIP_DIR='/data/Aadhaar/Output'` — edit to prod before enabling the Zip stage.
- The AES key/IV in `middleware/crypto_util.py` and `realtimeapi/realtime_crypto_util.py` **must match**.

---

## 6. Database Setup

1. Provision SQL Server access to `abhi_maskv5` (or your DB) reachable at the `SQL_SERVER` in the `.env` files.
2. Create tables — run every script in `DatabaseSchemas/Table/`:
   `documents`, `files`, `extractionDetails`, `aadhaar_occurrences`, `file_logs`, `ProcessHealthCheck`, `document_details`, `DuplicateFiles`, `Document_Download_Status`, `master_document`, `master_doc_search_id`.
3. Create stored procedures — run every script in `DatabaseSchemas/StoreProcedures/`:
   `DOWNLOAD_VIEW_DATEWISE`, `UpdateFilesFromExtractionDetails`, `sp_get_dashboard_details`, `sp_get_documents_details`, `sp_get_month_wise_details`, `GetDocumentStatusMetrics`, `sp_get_dashboard_metric(_updated)`, `get_files_year_wise_details`.
4. Ensure the **linked server** referenced by `DOWNLOAD_VIEW_DATEWISE` / the download view (`[10.21.42.36].[abhiprod]...DocumentDetailsView*`) is configured.
5. **Seed `ProcessHealthCheck`** by running the storage checkup once:
   ```bash
   source /data/utility/mutility/bin/activate
   cd /data/workflow_v2/storage_checkup && python3.11 storage_main.py
   ```
   This inserts rows for Download (limit 1000), Extraction, Workers, Identification, Middleware, Output Creation, Upload, Health Checkup, CPU Utilization, Memory Utilization, Zip (limit 100; `Status='Ideal'`, `GetLimits=100`).
6. For each pipeline stage row, set **`Action='start'`** and a **`ScheduleDate`** (interval in minutes) to enable it via the scheduler.

---

## 7. OmniDocs Connectivity

- **Inbound (download)** is performed by the external DMS utility at `BAT_FILEPATH` (`.../DocumentDownloadDMS-Utility/Script/run.sh`, plus `trimfile.sh`). Deploy/configure that utility separately; verify it writes result CSVs into `SUCCESS_FOLDER`.
- **Outbound (upload)** uses three REST endpoints from `upload_code/.env` (Upload / Update / Delete). Validate connectivity and credentials:
  ```bash
  curl -sS -o /dev/null -w "%{http_code}\n" <UPLOAD_API_URL>
  ```
  Confirm the `Username`/`Password` (Upload/Update) and `userName`/`password` (Delete) headers are accepted.

---

## 8. Scheduling Model — choose ONE of two approaches

This codebase ships **two scheduling mechanisms**. Do not enable both.

### Option A — Static crontab (`cronjobs.txt`)
The reference crontab runs every stage **every minute** (all lines are commented in `cronjobs.txt`; uncomment to use). Install with `crontab -e`:
```cron
* * * * * /data/workflow_v2/shell_scripts/stroage_schedule.sh   >> /data/workflow_v2/runner_log/str_runner.log 2>&1
* * * * * /data/workflow_v2/shell_scripts/du_schedule.sh        >> /data/workflow_v2/runner_log/du_runner.log 2>&1
* * * * * /data/workflow_v2/shell_scripts/ext_schedule.sh       >> /data/workflow_v2/runner_log/ext_runner.log 2>&1
* * * * * /data/workflow_v2/shell_scripts/workers_schedule.sh   >> /data/workflow_v2/runner_log/wrk_runner.log 2>&1
* * * * * /data/workflow_v2/shell_scripts/id_schedule.sh        >> /data/workflow_v2/runner_log/id_runner.log 2>&1
* * * * * /data/workflow_v2/shell_scripts/mw_Schedule.sh        >> /data/workflow_v2/runner_log/mw_runner.log 2>&1
* * * * * /data/workflow_v2/shell_scripts/out_schedule.sh       >> /data/workflow_v2/runner_log/out_runner.log 2>&1
```
(Add `up_schedule.sh`, `zip_schedule.sh`, `sp_schedule.sh` as needed.)

### Option B — Dynamic crontab via `scheduler/cron_main.py` (recommended)
Schedule **only** the scheduler; it rebuilds the entire crontab from `ProcessHealthCheck` on each run:
```cron
* * * * * /data/workflow_v2/shell_scripts/cron_schedule.sh >> /data/workflow_v2/cronlogs/cron_cron_job.log 2>&1
```
On each run `cron_main.py`:
- runs `crontab -r` (clears the crontab),
- reads `ProcessName, Action, ScheduleDate` for Download/Output Creation/Middleware/Identification/Workers/Extraction/Zip/Upload,
- emits `*/N * * * *` (or `* * * * *` if interval 1) per stage, **active** when `Action='start'`, otherwise commented,
- always re‑adds the realtime watchdog line:
  `* * * * * /data/aadhaarmask/restart_watchdog.sh >> /data/workflow_v2/runner_log/watchdog_runner.log 2>&1`.

> With Option B, control the pipeline from the DB (`Action`, `ScheduleDate`) — not by editing crontab.

### Stage → wrapper → script → venv → lock map
| Stage | Wrapper | Script | Venv | Lock file |
|-------|---------|--------|------|-----------|
| Storage | `stroage_schedule.sh` | `storage_checkup/storage_main.py` | mutility | `/tmp/storage_script.lock` |
| Download | `du_schedule.sh` | `download_utility/main.py` | mutility | `/tmp/utility_script.lock` |
| Download SP | `sp_schedule.sh` | `download_utility/sp_main.py` | mutility | `/tmp/sp_utility_script.lock` |
| Extraction | `ext_schedule.sh` | `extraction/extraction_main.py` | mutility | `/tmp/ext_script.lock` |
| Worker | `workers_schedule.sh` | `worker/worker_main.py` | mutility | `/tmp/worker_script.lock` |
| Identification | `id_schedule.sh` | `/data/aadhaarmask/identification_main.py` | **masking** | `/tmp/identification_script.lock` |
| Middleware | `mw_schedule.sh` | `middleware/middleware.py` | mutility | `/tmp/middleware_script.lock` |
| Output | `out_schedule.sh` | `output_creation/outputfilecreation_main.py` | mutility | `/tmp/output_script.lock` |
| Zip | `zip_schedule.sh` | `zip/zip_Creation.py` | mutility | `/tmp/utilityzip_script.lock` |
| Upload | `up_schedule.sh` | `upload_code/upload.py` | mutility | `/tmp/ext_script.lock` |
| Scheduler | `cron_schedule.sh` | `scheduler/cron_main.py` | mutility | `/tmp/ext_script.lock` |

> ⚠ **Known issue:** `ext_schedule.sh`, `up_schedule.sh`, and `cron_schedule.sh` all use the **same lock `/tmp/ext_script.lock`**, which can cause these unrelated stages to block each other. Give each its own lock file before production.

Each wrapper: checks the PID lock, `source`s its venv, runs the script appending to `/data/workflow_v2/cronlogs/<stage>_cron_job.log`, then removes the lock. Make them executable:
```bash
chmod +x /data/workflow_v2/shell_scripts/*.sh
```

---

## 9. Realtime Masking API Service

The masking API is the only persistent server process. It is kept alive by a **watchdog** (`/data/aadhaarmask/restart_watchdog.sh`, content per `realtimeapi/realtime_watchdog.sh`) run every minute from cron:

```bash
#!/bin/bash
source /data/aadhaarmask/masking/bin/activate
if ! pgrep -f "gunicorn.*realtime_pwsgi:app" > /dev/null; then
    echo "$(date): Gunicorn not running. Restarting..." >> /data/aadhaarmask/realtime_restart.log
    cd /data/aadhaarmask
    nohup gunicorn -w 1 -b 0.0.0.0:8088 realtime_pwsgi:app --timeout 300 > realtime_nohup.out 2>&1 &
else
    echo "$(date): Gunicorn is running." >> /data/aadhaarmask/realtime_restart.log
fi
```

- Bind: `0.0.0.0:8088`, 1 worker, 300s timeout.
- Ensure `realtime_pwsgi.py`, `realtime_api.py`, `realtime_application.py`, `realtime_crypto_util.py` and the model weights are in `/data/aadhaarmask`.
- Align `middleware/.env.middleware` `API_URL` with `:8088`.

### Optional: run masking API as a systemd service instead of nohup
The repo ships no `.service` unit. If you prefer systemd over the nohup watchdog, create one:
```ini
# /etc/systemd/system/aadhaar-masking-api.service
[Unit]
Description=Aadhaar Realtime Masking API
After=network.target

[Service]
User=<service-user>
WorkingDirectory=/data/aadhaarmask
ExecStart=/data/aadhaarmask/masking/bin/gunicorn -w 1 -b 0.0.0.0:8088 realtime_pwsgi:app --timeout 300
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```
```bash
sudo systemctl daemon-reload
sudo systemctl enable --now aadhaar-masking-api
```
If you use systemd, **disable the watchdog cron line** to avoid duplicate processes.

The Dashboard API (`dashboard_apis/app.py`, port 5050) and Dashboard UI can likewise be run under systemd (Flask dev server / `gunicorn`, and a static build served by Nginx).

---

## 10. Nginx Configuration

The repository contains **no Nginx config file**. Below is a recommended reverse‑proxy config derived from the actual ports/paths used (dashboard UI build + dashboard API `:5050`; expose the masking API `:8088` only if external access is required — it is normally localhost‑only for the Middleware stage).

```nginx
server {
    listen 80;
    server_name <dashboard-host>;

    # Dashboard UI (Vite production build: dashboard_ui/dist)
    root /data/workflow_v2/dashboard_ui/dist;
    index index.html;
    location / {
        try_files $uri $uri/ /index.html;   # SPA routing
    }

    # Dashboard API
    location /api/ {
        proxy_pass http://127.0.0.1:5050/api/;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```
Build the UI first:
```bash
cd /data/workflow_v2/dashboard_ui
npm install
npm run build     # outputs dist/
```
Set `dashboard_ui/.env` `VITE_BASE_URL` to the public `/api` path before building.

---

## 11. Deployment Validation Steps

1. **Venvs**: `source /data/utility/mutility/bin/activate && python3.11 -c "import pyodbc, pandas, flask"` (and the masking venv with `import ultralytics, joblib, Crypto`).
2. **DB connectivity**: run `storage_checkup/storage_main.py`; confirm `ProcessHealthCheck` is populated and a `health-YYYY-MM-DD.log` appears.
3. **Masking API**: `curl -s -o /dev/null -w "%{http_code}" http://127.0.0.1:8088/upload-file-json` (expect a non‑connection‑refused response); check `realtime_restart.log`.
4. **One manual pass per stage** (with `Action` set, or run directly):
   ```bash
   source /data/utility/mutility/bin/activate
   cd /data/workflow_v2/extraction && python3.11 extraction_main.py
   ```
   Verify status transitions in `files`/`extractionDetails` and rows in `file_logs`.
5. **Scheduler**: run `cron_schedule.sh` once; `crontab -l` should show the rebuilt entries matching `ProcessHealthCheck.Action`/`ScheduleDate`.
6. **End‑to‑end**: seed one eligible document, watch it move Download → … → Upload (`Upload_Status='Completed'`), and confirm the masked file in OmniDocs.
7. **Dashboard**: hit `http://127.0.0.1:5050/api/dashboard-details?fromDate=...&toDate=...` and load the UI.

---

## 12. Rollback Procedures

1. **Stop processing immediately**: set every pipeline row’s `Action` to anything other than `start` in `ProcessHealthCheck`, then run `cron_schedule.sh` (Option B). For Option A, comment the lines in `crontab -e`. This halts new work without killing in‑flight runs.
2. **Stop the masking API**: disable the watchdog cron line (or `systemctl stop aadhaar-masking-api`) and `pkill -f "gunicorn.*realtime_pwsgi:app"`.
3. **Revert code**: redeploy the previous known‑good copy of `/data/workflow_v2` and `/data/aadhaarmask` (keep timestamped backups before each release).
4. **Revert DB objects**: re‑apply the prior table/SP scripts if a schema/SP change is being rolled back.
5. **Stuck items**: reset affected rows’ status back to the relevant “waiting” value so they reprocess once the pipeline is re‑enabled.
6. **Re‑enable**: set `Action='start'` again and confirm via validation step 5.

> Because stages communicate only through DB status + files, rollback is mostly about **pausing (Action flags)** and restoring code/schema; no message broker or in‑memory state needs draining.

---

## 13. Log Locations

| Log | Path |
|-----|------|
| Per‑stage app logs | `/data/workflow_v2/<stage>/logs/log-YYYY-MM-DD.txt` |
| Storage health log | `/data/workflow_v2/storage_checkup/logs/health-YYYY-MM-DD.log` |
| Zip log | `/data/utility/zip_processing.log` |
| Download batch util log | `/data/workflow_v2/download_utility/utilitylog.log` |
| Cron wrapper logs | `/data/workflow_v2/cronlogs/<stage>_cron_job.log` |
| Cron runner logs | `/data/workflow_v2/runner_log/<suffix>_runner.log` |
| Masking API | `/data/aadhaarmask/realtime_nohup.out`, `/data/aadhaarmask/realtime_restart.log`, `realtimeapi/logs/log-YYYY-MM-DD.txt` |
| Structured DB log | `dbo.file_logs` table |
| Process health | `dbo.ProcessHealthCheck` table |

---

## 14. Monitoring Procedures

- **Health table**: query `ProcessHealthCheck` for `Status='Critical'` or `IsCritical=1`; check `CPU Utilization`/`Memory Utilization` rows (≥70% flagged Critical by `storage_main.py`).
- **Throughput**: trend today’s `documents.DownloadStatus='Downloaded'` and `files.Upload_Status='Completed'` counts (Dashboard).
- **Errors**: tail `file_logs` for `log_type='ERROR'` grouped by `failure_stage`.
- **Disk**: keep `STORAGEPATH` (`/data`) below thresholds (download/extraction/middleware/output use 70%, identification 95%) — stages self‑halt above threshold.
- **Masking API**: `pgrep -f "gunicorn.*realtime_pwsgi:app"` and watch `realtime_restart.log`.
- **Locks**: stale `/tmp/*.lock` files indicate a crashed run; verify no live PID then remove.

---

## 15. Troubleshooting Guide (deployment)

| Symptom | Cause / Fix |
|---------|-------------|
| `pyodbc` connect errors | Install `msodbcsql18` + `unixODBC`; confirm `SQL_DRIVER='ODBC Driver 18 for SQL Server'` and `TrustServerCertificate=yes`; check firewall to `1433`. |
| Stage runs but processes nothing | Wrong status/worker filters or `Action≠start`; identification needs `workers='Worker 1'`. Confirm upstream stage ran. |
| Masking stalls | `API_URL` (8080) vs Gunicorn bind (8088) mismatch; align them. Check the watchdog/API is up. |
| Decrypt errors at masking | AES key/IV mismatch between `middleware/crypto_util.py` and `realtime_crypto_util.py`. |
| `pdf2image`/RAR/`magic` errors | Missing OS packages: poppler-utils, unrar/unar, file-libs. |
| Stages serialise unexpectedly | Shared `/tmp/ext_script.lock` across ext/up/cron wrappers — give each a unique lock. |
| Crontab disappeared | Expected with Option B (`crontab -r` then rebuild). Manage via DB. |
| Zip writes to wrong DB/dir | Hard‑coded UAT connection + output dir in `zip/zip_Creation.py`; edit for prod. |
| Worker stage uses UAT DB | `worker/.env.workers` ships with UAT active; switch to prod block. |
| Uploads fail | Wrong `ENVIRONMENT`, bad OmniDocs creds/URL, or network; inspect `file_logs` Upload entries. |
| Local files never purged | `os.remove()` is commented out in `upload.py`; re‑enable intentionally if purge is required. |
| Disk fills | Stages halt at threshold and mark Critical; clear `/data/Aadhaar/*` intermediates and old logs. |

---
*Derived from the repository’s code and deployment artifacts on 2026‑06‑17. Where a service unit or Nginx file did not exist in the repo, a recommended configuration consistent with the codebase’s ports/paths is provided and labelled as such.*

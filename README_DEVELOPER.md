# Aadhaar Masking Pipeline — Developer Guide

---

## 1. Architecture Overview

The system is a **batch, file‑based document processing pipeline** that detects and masks Aadhaar numbers inside documents sourced from an **OmniDocs DMS**, then re‑uploads the masked documents back to OmniDocs.

It is built as a set of **independent, single‑shot Python scripts**, each responsible for one stage. There is **no long‑running orchestrator**. Instead:

- Each stage is launched once per minute by **cron**, via a per‑stage **shell wrapper** in `shell_scripts/`.
- Each wrapper uses a **PID lock file** in `/tmp` to guarantee only one instance of a stage runs at a time.
- Stages communicate **only through the SQL Server database** (status columns) and through **shared folders on disk** (the actual files and intermediate `.pkl` artifacts).
- A **`ProcessHealthCheck`** table acts as the control plane: it carries per‑stage batch limits, on/off actions, schedule intervals, health status, and CPU/disk metrics.

```
                          ┌──────────────────────────────┐
                          │      SQL Server (abhi_maskv5) │
                          │  documents / files /          │
                          │  extractionDetails /          │
                          │  aadhaar_occurrences /        │
                          │  file_logs / ProcessHealthCheck│
                          └──────────────────────────────┘
                                     ▲   ▲   ▲   ▲
        status + limits (read/write) │   │   │   │
   ┌───────────┬───────────┬─────────┴───┴───┴───┴───────────┬───────────┬───────────┐
   │           │           │             │                   │           │           │
[Download] →[Extraction]→[Worker]→[Identification]→[Middleware/Masking]→[Output]→[Zip]→[Upload]
   │           │           │             │   │                 │           │           │
   │           │           │             │   └─ pickle_input   │           │           │
   ▼           ▼           ▼             ▼       (.pkl)        ▼           ▼           ▼
 run.sh    extracted_   (DB only)   YOLO+QR    HTTP→ Realtime  reconstruct ZIP    OmniDocs
 (DMS      files/                   detection  Masking API     PDF/img            Upload/
 utility)                                      (Gunicorn:8088) from pickle_output  Update/
                                                                                   Delete APIs
```

Supporting components (out of the main pipeline path):
- **Realtime Masking API** (`realtimeapi/`) — Flask app served by Gunicorn on port **8088**, does the heavy ML masking. Called synchronously by the Middleware stage.
- **Storage Checkup** (`storage_checkup/`) — seeds and updates `ProcessHealthCheck`, records CPU/disk metrics.
- **Scheduler** (`scheduler/cron_main.py`) — rewrites the crontab dynamically from `ProcessHealthCheck` (enable/disable + interval per stage).
- **Dashboard API** (`dashboard_apis/`) — Flask read‑only reporting API on port **5050**.
- **Dashboard UI** (`dashboard_ui/`) — React + Vite single‑page app.

### Runtime layout on the server

| Path | Contents |
|------|----------|
| `/data/workflow_v2/` | This repo (download, extraction, worker, middleware, output_creation, zip, upload, storage_checkup, scheduler, shell_scripts) |
| `/data/aadhaarmask/` | Identification scripts + ML model weights + Realtime Masking API + watchdog |
| `/data/utility/mutility/` | Python 3.11 virtualenv for the workflow_v2 stages |
| `/data/aadhaarmask/masking/` | Python 3.11 virtualenv for identification + realtime API (GPU/ML deps) |
| `/data/Aadhaar/` | Shared working directories (Input, extracted_files, pickle_input, pickle_output, Output) |
| `/data/workflow_v2/cronlogs/`, `/data/workflow_v2/runner_log/` | Cron stdout/stderr logs |

---

## 2. End‑to‑End Workflow (as implemented)

| # | Stage | Script | Reads (status) | Writes (status) | Disk in → out |
|---|-------|--------|----------------|-----------------|---------------|
| 1 | **Download** | `download_utility/main.py` | `documents.DownloadStatus = 'Yet to Download'` | `documents.DownloadStatus = 'Downloaded'/'Failed'`; inserts `files` rows (`processing_status='Pending'`) | DMS → `SHARED_PATH` (`/data/Aadhaar/Input/<date>/`) |
| 1b | **SP seeding** | `download_utility/sp_main.py` | — | runs `DOWNLOAD_VIEW_DATEWISE` (currently the SP call is **commented out** in code) | — |
| 2 | **Extraction** | `extraction/extraction_main.py` | `files.processing_status = 'Pending'` | `files.processing_status = 'Queued'/'Invalid Files'/'No Files'/'Failed'`; inserts `extractionDetails` (`identificationStatus='Yet to start'`) | `files.file_path` → `/data/Aadhaar/extracted_files/<date>/<documentindex>_<name>` |
| 3 | **Worker** | `worker/worker_main.py` | `extractionDetails.identificationStatus='yet to start' AND workers IS NULL` | sets `extractionDetails.workers = 'Worker N'` (round‑robin) | DB only |
| 4 | **Identification** | `identification/identification_main.py` (+ `identification_application_linux.py`) | `identificationStatus='yet to start' AND workers='Worker 1'` | `identificationStatus='Completed'/'Failed'`, `maskingStatus='Aadhar found'/'Aadhar not found'`, `processingStatus`, `binaryFilePath`/`pickleInputPath` | extracted file → `/data/Aadhaar/pickle_input/<name>.pkl` |
| 5 | **Middleware (Masking)** | `middleware/middleware.py` | `maskingStatus ilike 'Aadhar Found' AND processingStatus='Yet to Start'` | `processingStatus='Completed'/'Aadhaar Not Found'/'Failed'/'Error'`, `outputFilePrepration='Yet to start'`, `pickleOutputPath`; inserts `aadhaar_occurrences` | reads `pickleInputPath`, POSTs to Masking API, writes `/data/Aadhaar/pickle_output/<name>` |
| 6 | **Output Creation** | `output_creation/outputfilecreation_main.py` | `maskingStatus='aadhar found' AND processingStatus in (completed, %aadhar not found%) AND outputFilePrepration='yet to start' AND identificationStatus != failed` | `outputFilePrepration='Completed'/'Failed'`, `outputFilePath` | reads `pickleOutputPath` + original file → reconstructs to `/data/Aadhaar/Output/<name>` |
| 7 | **Zip** | `zip/zip_Creation.py` | runs `UpdateFilesFromExtractionDetails`; then `files.processing_status='Zip'` | `files.processing_status='Completed'/'Error'`, `files.output_file_path` (zip) | bundles output/extracted files → `/data/Aadhaar/Output/<zip>` |
| 8 | **Upload** | `upload_code/upload.py` | `files.processing_status='completed' AND (Upload_Status IS NULL/'yet to start') AND purged_status='Not Purged'` | `files.Upload_Status='Completed'/'Failed'`, `DeleteStatus`, `purged_status` | reads masked output → OmniDocs Upload/Update/Delete APIs |

> **Note on the reference “Status 7 — Cleanup/Delete”**: the cleanup/purge logic lives **inside the Upload stage** (`delete_all_related_local_files`). In the current code the actual `os.remove()` of local files is **commented out**, so files are *not* physically purged; only the OmniDocs Delete API call and DB status updates happen.

### ⚠ Differences from the reference business workflow

1. **Download is not a direct OmniDocs API pull.** The Download stage reads eligible records from a SQL view, exports `documentindex` values into an Excel template (`export_batch_*.xlsx`), and invokes an **external shell/“BAT” utility** (`BAT_FILEPATH = .../DocumentDownloadDMS-Utility/Script/run.sh`, plus `trimfile.sh`) which performs the actual DMS download and produces a result **CSV**. The Python code then reconciles that CSV back into the `files`/`documents` tables.
2. **A “Worker” assignment stage exists** between Extraction and Identification (not in the reference). It simply tags each `extractionDetails` row with `Worker N` for round‑robin distribution. Identification only picks up rows whose `workers` matches `WORKERS_STATUS` (default `Worker 1`).
3. **Masking is split into two processes.** The reference describes one “Masking” step; here the **Middleware** stage is an orchestrator that reads the pickle input and calls a **separate Realtime Masking API** (Gunicorn, port 8088) which runs the ML pipeline (YOLO + PaddleOCR + LayoutLM).
4. **Identification already does some masking** (QR codes are whited out during identification before the pickle input is saved).
5. **A Zip stage** exists to bundle multi‑part documents (originals that were `.zip`/`.msg`) before upload.

---

## 3. Module Responsibilities

### 3.1 Download (`download_utility/`)
- `config.py` — loads `.env.downloads`, exposes all config constants.
- `main.py` — orchestrates batch download. Reads dynamic limits from `ProcessHealthCheck` (`ProcessName='download'` → `ProcessLimits`=daily download limit, `GetLimits`=SQL view/batch size). Loops up to 7 batches: export `documentindex` to Excel → run `run.sh`/`trimfile.sh` → read result CSV from `SUCCESS_FOLDER` → reconcile via `update_download_status()`. Marks `ProcessHealthCheck` `Running`/`Ideal`. Stops on disk‑usage threshold, daily limit reached, or no pending records.
- `sp_main.py` — thin entry meant to call the `DOWNLOAD_VIEW_DATEWISE` SP (the call is currently commented out; the SP is normally invoked from SQL/the seeding job).
- `handlers/bat_handler.py` — `run_batch_file()` runs a shell script via `subprocess.run(['bash', path], check=True)`, logs stdout/stderr to `utilitylog.log`, `exit(1)` on failure.
- `handlers/file_handler.py` — file moves, MSG/ZIP extraction (`extract_pdfs_from_msg`, `extract_pdfs_from_zip`), filename sanitisation, extension validation (`VALID_EXTENSIONS`), date‑foldered moves (`move_file_if_valid`).
- `handlers/sql_server_handler.py` — all DB I/O: `get_sql_server_connection` (pyodbc), `export_mssql_data_to_excel`, `process_csv`, `update_download_status`, `insert_file_record_bulk`, `get_process_details`/`update_process_details`, today’s counts.
- `handlers/sql_server_handler-26-08-25.py` — dated backup of the handler; not used at runtime.

### 3.2 Extraction (`extraction/extraction_main.py`)
- Flask‑SQLAlchemy app (used only for ORM/session, not served).
- Picks `files` with `processing_status='Pending'` (batch size from `ProcessHealthCheck['Extraction'].GetLimits` else `LIMIT`).
- Validates against `INVALID_EXTENSIONS` (`.xlsx,.xlx,.csv,.doc,.docx`) → `Invalid Files`.
- Recursively extracts archives (`.zip/.rar/.7z/.msg`, max depth 5) via `zipfile`, `py7zr`, `rarfile`, `extract_msg`.
- Moves/copies each leaf file to `/data/Aadhaar/extracted_files/<YYYY-MM-DD>/<documentindex>_<name>` (`FILE_OPERATION=move|copy`).
- Counts PDF pages with `PyPDF2.PdfReader`.
- Inserts one `extractionDetails` row per leaf file (`identificationStatus='Yet to start'`); sets `files.processing_status='Queued'`.
- Logs to `file_logs` (`failure_stage='Extraction'/'Validation'`).

### 3.3 Worker (`worker/worker_main.py`)
- Selects `extractionDetails` where `identificationStatus='yet to start'` and `workers IS NULL`.
- Assigns `workers = 'Worker {idx % NO_OF_WORKERS + 1}'` round‑robin.
- Controls `ProcessHealthCheck['Workers']` status.

### 3.4 Identification (`identification/`)
- `identification_main.py` — selects `extractionDetails` (`identificationStatus='yet to start' AND workers=WORKERS_STATUS`), runs the `AadhaarMasking` (detection‑only) wrapper, saves a **joblib `.pkl`** to `OUTPUT_FOLDER` (`/data/Aadhaar/pickle_input`), and writes results back: `identificationStatus`, `maskingStatus` (`Aadhar found`/`Aadhar not found`), `processingStatus`, `binaryFilePath`/`pickleInputPath`, `imageArray`, `identifiedOn`, `identificationProcessingTime`. Retries `RETRY_COUNT` times.
- `identification_application_linux.py` — the engine: `FileProcessor` (format detection + image conversion via `pdf2image`/PyMuPDF DPI detection), `DetectDocuments`/`Only_YoloDetection` (Ultralytics YOLO at `/data/aadhaarmask/yollox_extended_last.pt`, classes `Aadhar` + `personal_info`), QR masking via `qrdet.QRDetector(model_size='l', weights_folder='.model')`, and `JoblibDataManager` (`joblib.dump(..., compress=9)`).
- Pickle payload structure: `[{page_index: (png_bytes, [[x1,y1,x2,y2], ...])}, ...]`.

### 3.5 Middleware / Masking orchestrator (`middleware/`)
- `middleware.py` — Flask‑SQLAlchemy app. Selects `extractionDetails` with `maskingStatus ilike 'Aadhar Found'` and `processingStatus='Yet to Start'` (limit from `ProcessHealthCheck['Middleware'].GetLimits` else `GET_LIMIT`). For each: reads `pickleInputPath` as base64, **AES‑encrypts** the payload, POSTs to `API_URL` (`http://localhost:8080/upload-file-json`), decrypts the response, writes the masked output to `OUTPUT_FOLDER` (`/data/Aadhaar/pickle_output`), updates `pickleOutputPath` + `outputFilePrepration='Yet to start'`, sets `processingStatus` to `Completed`/`Aadhaar Not Found`/`Error`/`Failed`, and inserts `aadhaar_occurrences` rows. Retries `MAX_TRY` times with `TIME_DELAY` backoff.
- `crypto_util.py` — AES‑256‑CBC with hard‑coded key/IV (PKCS7). Must match the Realtime API’s `realtime_crypto_util.py`.
- `config.py` — loads `.env.middleware`.

> **Config caveat**: `.env.middleware` sets `API_URL=http://localhost:8080/upload-file-json`, but the Realtime Masking API is served by Gunicorn on **8088** (per `realtime_watchdog.sh`). Verify the port the masking API is actually bound to and align `API_URL` with it during deployment.

### 3.6 Realtime Masking API (`realtimeapi/`)
- `realtime_api.py` — Flask app, single route `POST /upload-file-json`. Decrypts request → runs `AadhaarMasking.run()` → encrypts response. Returns `aadhaar_occurrences`, `filebytearray` (base64 masked doc), `processing_time`, `output_filepath`, `execution_status`.
- `realtime_application.py` — full ML masking engine (YOLO `yollo11m_last.pt` + PaddleOCR + LayoutLM `model_layoutlm` + orientation classifier `text_image_orientation_infer`). Masks the middle 8 digits of detected 12‑digit Aadhaar numbers, orientation‑aware. CPU‑only (`CUDA_VISIBLE_DEVICES=-1`).
- `realtime_crypto_util.py` — AES‑CBC (same key/IV as middleware).
- `realtime_pwsgi.py` — WSGI entry (`from realtime_api import app`).
- `realtime_watchdog.sh` — restarts Gunicorn (`-w 1 -b 0.0.0.0:8088 realtime_pwsgi:app --timeout 300`) if not running; logs to `realtime_restart.log` / `realtime_nohup.out`.
- `realtime_main.py` — standalone test harness.

### 3.7 Output Creation (`output_creation/outputfilecreation_main.py`)
- Selects rows ready for reconstruction (see workflow table). `FileImageReplacer` loads the masked `pickleOutputPath`, opens the original file (`extractedFilePath`), and rebuilds:
  - PDFs via `PDFPageReplacer` (PyMuPDF `fitz`) replacing masked pages.
  - Single images saved directly (PIL).
- Output to `/data/Aadhaar/Output/`. Sets `outputFilePrepration='Completed'/'Failed'`, `outputFilePath`, timings. Retries `RETRY_COUNT`.

### 3.8 Zip (`zip/zip_Creation.py`)
- Calls `EXEC UpdateFilesFromExtractionDetails` (rolls per‑part `extractionDetails` results up to the parent `files` row; sets `.zip`/`.msg` parents to `processing_status='Zip'`).
- Bundles each `Zip` file’s parts (prefers `outputFilePath`, falls back to `extractedFilePath`) into a ZIP in `/data/Aadhaar/Output`; sets `files.processing_status='Completed'`/`Error`. Retry 3× / 5s. **DB connection string is hard‑coded** (UAT) in this file — see Troubleshooting.

### 3.9 Upload (`upload_code/upload.py`, `og_upload.py`)
- Multi‑threaded (`MAX_THREADS`). Selects pending `files`, gathers metadata from `documents` / `master_document` / `master_doc_search_id`, base64‑encodes the masked output, and calls three **OmniDocs** APIs: **Upload**, **Update** (original upload date), **Delete**. Updates `Upload_Status`, `DeleteStatus`, `purged_status`; logs to `file_logs`. `og_upload.py` is the previous version (differs only in some log levels).
- UAT/PROD selected via `ENVIRONMENT` in `.env`.

### 3.10 Storage Checkup (`storage_checkup/storage_main.py`)
- Seeds `ProcessHealthCheck` with the full process list on first run (`Download` limit 1000; others 100; all `Status='Ideal'`, `GetLimits=100`).
- Records CPU % and disk % (`psutil`) into `CPU Utilization` / `Memory Utilization` rows; marks `Critical` at ≥ 70%.

### 3.11 Scheduler (`scheduler/cron_main.py`)
- `crontab -r` then rebuilds the crontab from `ProcessHealthCheck` rows (`Action`, `ScheduleDate`). For each stage: interval `N` → `*/N * * * *` (or `* * * * *` if 1); `Action='start'` → active line, else commented out. Always includes the realtime watchdog line. **Read‑only** against `ProcessHealthCheck`.

### 3.12 Dashboard API (`dashboard_apis/app.py`)
- Flask + CORS, port **5050**. Three GET endpoints, each `EXEC`‑ing a stored procedure (see API docs below).

### 3.13 Dashboard UI (`dashboard_ui/`)
- React 19 + Vite 7 + Tailwind 4 + Ant Design + AG Grid + Chart.js. Talks to the Dashboard API via `VITE_BASE_URL` (default `http://127.0.0.1:5050/api`).

---

## 4. Folder Structure

```
aadhaar_masking_updated_code_base/
├── cronjobs.txt                  # Reference crontab (all lines commented)
├── download_utility/             # Stage 1 — download orchestration
│   ├── config.py  main.py  sp_main.py  .env.downloads
│   └── handlers/ bat_handler.py  file_handler.py  sql_server_handler.py
├── extraction/                   # Stage 2 — extraction_main.py  .env.extraction
├── worker/                       # Stage 3 — worker_main.py  .env.workers
├── identification/               # Stage 4 — identification_main.py + _application_linux.py
├── middleware/                   # Stage 5 — middleware.py  config.py  crypto_util.py
├── realtimeapi/                  # Masking ML API (Gunicorn :8088) + watchdog
├── output_creation/              # Stage 6 — outputfilecreation_main.py
├── zip/                          # Stage 7 — zip_Creation.py
├── upload_code/                  # Stage 8 — upload.py  og_upload.py  .env
├── storage_checkup/              # storage_main.py — health seeding/metrics
├── scheduler/                    # cron_main.py — dynamic crontab from DB
├── shell_scripts/                # Per-stage cron wrappers (*.sh) with PID locks
├── DatabaseSchemas/              # Table DDL + Stored Procedure scripts
│   ├── Table/                    # documents, files, extractionDetails, ...
│   └── StoreProcedures/
├── dashboard_apis/               # Flask reporting API (:5050)
└── dashboard_ui/                 # React/Vite SPA
```

---

## 5. Database Integration

**Engine**: Microsoft SQL Server. **Driver**: `ODBC Driver 18 for SQL Server` via `pyodbc` (raw) or SQLAlchemy `mssql+pyodbc` (Flask stages), with `TrustServerCertificate=yes`. Production DB is `abhi_maskv5` on `10.21.42.17,1433`.

### Core tables (`dbo` schema)

| Table | Role |
|-------|------|
| `documents` | Master document metadata + download tracking (`DownloadStatus`, `ProcessingCount`, `DownloadOn`, `OriginalUploadDate`, `ParentFolderIndex`). PK `documentindex`. |
| `files` | One row per downloaded source file. Drives extraction→upload (`processing_status`, `Upload_Status`, `purged_status`, `DeleteStatus`, `output_file_path`, `documentindex`). PK `id`. |
| `extractionDetails` | One row per *extracted leaf file*. The spine of stages 2–8: `identificationStatus`, `maskingStatus`, `processingStatus`, `outputFilePrepration`, `workers`, `binaryFilePath`, `pickleInputPath`, `pickleOutputPath`, `outputFilePath`, plus upload/delete/purge fields. PK `id`, FK `fileId → files.id`. |
| `aadhaar_occurrences` | Per‑page Aadhaar detection record written by Middleware (`file_id`, `page_number`, `aadhaar_count`, `detection_method`, `masking_status`). |
| `file_logs` | Centralised structured log (`log_type`, `log_description`, `failure_stage`, `worker_no`, `file_id`). |
| `ProcessHealthCheck` | Control plane: `ProcessName`, `ProcessLimits`, `GetLimits`, `Status`, `IsCritical`, `Action`, `ScheduleDate`, `ServerName`, timestamps. |
| `documents` view `DocumentDetailsView_Monthly` (linked server) | Eligible‑records source for download. |
| `document_details`, `DuplicateFiles`, `Document_Download_Status`, `master_document`, `master_doc_search_id` | Supporting / reference / dedup / OmniDocs‑metadata lookup tables. |

### Stored procedures (`DatabaseSchemas/StoreProcedures/`)

| SP | Used by | Purpose |
|----|---------|---------|
| `DOWNLOAD_VIEW_DATEWISE` | Download seeding | Pulls a day’s eligible docs from the linked‑server `DocumentDetailsView`, stamps `DownloadStatus='Yet to Download'`, tracks the day in `Document_Download_Status`. |
| `UpdateFilesFromExtractionDetails` | Zip | Rolls extracted‑part results up to parent `files` rows; sets multi‑part docs to `processing_status='Zip'` and single files to `Completed`/`No Aadhar Found`. |
| `sp_get_dashboard_details` | Dashboard API | Dashboard summary by date range / filter. |
| `sp_get_documents_details` | Dashboard API | Per‑document drill‑down. |
| `sp_get_month_wise_details` | Dashboard API | Month‑wise aggregation. |
| `GetDocumentStatusMetrics`, `sp_get_dashboard_metric(_updated)`, `get_files_year_wise_details` | Reporting | Additional metric SPs. |

### Status vocabulary (exact strings)

- `documents.DownloadStatus`: `Yet to Download` → `Downloaded` / `Failed`.
- `files.processing_status`: `Pending` → `Queued` → (`Zip`) → `Completed` / `No Aadhar Found` / `Invalid Files` / `No Files` / `Failed` / `Error`.
- `extractionDetails.identificationStatus`: `Yet to start` → `Completed` / `Failed`.
- `extractionDetails.maskingStatus`: `Aadhar found` / `Aadhar not found`.
- `extractionDetails.processingStatus` (masking): `Yet to Start` → `Completed` / `Aadhaar Not Found` / `Error` / `Failed`.
- `extractionDetails.outputFilePrepration`: `Yet to start` → `Completed` / `Failed` / `Not Applicable`.
- `files.Upload_Status`: `NULL`/`yet to start` → `Completed` / `Failed`; `purged_status`: `Not Purged` → `Purged` / `Failed`.
- `ProcessHealthCheck.Status`: `Running` / `Ideal` / `Critical` / `Completed`; `Action`: `start` / (anything else = disabled).

> Status strings are **case‑sensitive in places and case‑insensitive in others** (some queries use `ilike`/`LOWER`, some use `==`). When changing a status value in one stage, grep for every consumer before editing.

---

## 6. OmniDocs Integration

OmniDocs is integrated at two ends:

**Download (inbound)** — *indirect*. The pipeline does not call an OmniDocs download API from Python. It exports `documentindex` values to an Excel template and runs the external **DocumentDownloadDMS‑Utility** (`run.sh` + `trimfile.sh`, `BAT_FILEPATH` in `.env.downloads`), which fetches files from the DMS and writes a result CSV reconciled by `process_csv()`/`update_download_status()`.

**Upload (outbound)** — *direct REST* in `upload_code/upload.py`, three endpoints (URLs/credentials from `.env`, UAT shown):

| API | URL (UAT) | Auth header | Payload highlights |
|-----|-----------|-------------|--------------------|
| Upload | `…/OmniDocUploadAPI/Service1.svc/OmniUploadAPI` | `Username` / `Password` | `Metadata.Sender` + `UploadRequest[]` (`CategoryID`, `DocumentID`, `FileName`, `ByteArray` base64, `Description`, `DataClassParam[]`), `Identifier=ByteArray`. Response → `GlobalId`, `DocumentId`, `DocumentIndex`, `ImageIndex`. |
| Update | `…/OmniDocsUpdate/Service1.svc/DateUpdate` | `Username` / `Password` | `{DocumentIndex, OriginalUploadDate}` — restores original upload date. |
| Delete | `…/OmniDocsSrchDwldAPI/Service.svc/OmniDocsDeleteAPI` | `userName` / `password` | `{DocumentIndex, ParentFolderIndex, ReferenceFlag:'N'}`. |

---

## 7. API Documentation

### 7.1 Realtime Masking API (`realtimeapi`, Gunicorn :8088)

`POST /upload-file-json`

Request (AES‑CBC encrypted, base64):
```json
{ "data": "<encrypted base64 of { fileName, documentIndex, fileBytes(base64) }>" }
```
Response (AES‑CBC encrypted, base64). Decrypted shape:
```json
{
  "aadhaar_occurrences": [{ "FileName": "...", "page_number": 1, "aadhaar_count": 2, "detection_method": "OCR" }],
  "filebytearray": "<base64 masked document>",
  "processing_time": 12.34,
  "output_filepath": "/data/Aadhaar/...",
  "execution_status": { "status": "Success" }
}
```
Encryption: AES‑CBC, PKCS7, key/IV in `realtime_crypto_util.py` (must match `middleware/crypto_util.py`).

### 7.2 Dashboard API (`dashboard_apis/app.py`, Flask :5050)

| Method/Path | Query params | Backing SP |
|-------------|--------------|------------|
| `GET /api/dashboard-details` | `fromDate`, `toDate`, `filterType` (default `all`) | `dbo.sp_get_dashboard_details` |
| `GET /api/documents-details` | `referenceTable` (default `documents`), `filterType` (default `all`), `fromDate`, `toDate` | `dbo.sp_get_documents_details` |
| `GET /api/month-wise-details` | `fromDate`, `toDate`, `filterType` (default `all`) | `dbo.sp_get_month_wise_details` |

All return a JSON array of row objects; errors return `{"error": "..."}` HTTP 500. CORS open on `/api/*`.

---

## 8. Configuration Management

- Each stage loads its own dotenv file from its own directory (e.g. `extraction/.env.extraction`), falling back to `<dir>/config/<file>`.
- Common keys: `SQL_SERVER`, `SQL_DATABASE`, `SQL_USERNAME`, `SQL_PASSWORD`, `SQL_DRIVER`, `STORAGEPATH`, `MEMORY_USAGE_THRESHOLD_PERCENT`, `LIMIT`/`GET_LIMIT`, status strings, `RETRY_COUNT`/`RETRY_DELAY`.
- **Dynamic, DB‑driven config**: per‑stage batch sizes (`ProcessHealthCheck.GetLimits`), the daily download cap (`ProcessLimits`), and the cron schedule/enable flags (`Action`, `ScheduleDate`) are read from the database at runtime and **override** the static `LIMIT`. This lets operators retune throughput without editing files.
- Each `.env` keeps a commented UAT block above the active Prod block — switching environments means commenting/uncommenting.
- **Secrets are committed in plaintext** in the `.env` files (DB passwords, OmniDocs API passwords, AES key/IV). See Troubleshooting / security note.

---

## 9. Logging Strategy

| Layer | Where |
|-------|-------|
| Per‑stage app logs | `<stage>/logs/log-YYYY-MM-DD.txt` (storage: `health-…log`; zip: `/data/utility/zip_processing.log`) — format `%(asctime)s - %(levelname)s - %(message)s` (download/handlers add `%(filename)s:%(lineno)d`). |
| Cron wrapper stdout/stderr | `/data/workflow_v2/cronlogs/<stage>_cron_job.log` |
| Cron runner redirection | `/data/workflow_v2/runner_log/<suffix>_runner.log` |
| Structured DB log | `dbo.file_logs` — every stage writes INFO/ERROR rows with `failure_stage` |
| Process health | `dbo.ProcessHealthCheck` (`Status`, `ProcessDescription`, `IsCritical`) |
| Realtime API | `realtimeapi/logs/log-YYYY-MM-DD.txt`, `realtime_nohup.out`, `realtime_restart.log` |

The richest operational signal is **`file_logs` + `ProcessHealthCheck`**, surfaced through the Dashboard.

---

## 10. Exception Handling Patterns

- **Per‑item retry loop**: extraction, identification, middleware, output, zip wrap each record in a `while retries < RETRY_COUNT` loop with `time.sleep(RETRY_DELAY)`; on exhaustion the row is marked `Failed`/`Error` and a `file_logs` ERROR row is written.
- **Stage‑level guard**: each `main`/`start_process` is wrapped in try/except that flips `ProcessHealthCheck` to `Ideal` with `IsCritical=True` and the exception text.
- **Resource guard**: `memory_usage()` calls `exit()` when disk ≥ `MEMORY_USAGE_THRESHOLD_PERCENT`, marking the stage critical.
- **Concurrency guard**: shell wrappers use a `/tmp/*.lock` PID file (`kill -0`) so overlapping cron ticks no‑op.
- **DB safety**: SQLAlchemy stages `rollback()` on error; pyodbc handlers close connections in `finally`.

---

## 11. Development Setup

> Target runtime is **Linux/RHEL + Python 3.11**. Several dependencies (`python-magic`, `rarfile`+UnRAR, `pdf2image`+poppler, PaddleOCR, Ultralytics) need OS packages; full local dev is easiest on Linux. On Windows use WSL2 or a Linux VM.

1. Install Python 3.11 and system deps: `unixODBC` + `msodbcsql18`, `poppler-utils`, `unrar`/`unar`, `p7zip`, `libmagic`.
2. Create two virtualenvs:
   - **workflow venv** (lightweight): install each stage’s `requirements.txt` (`download_utility`, `extraction`, `worker`, `middleware`, `output_creation`).
   - **masking venv** (heavy ML): `identification/requirements.txt` + realtime API deps (Flask, gunicorn, ultralytics, paddleocr/paddlepaddle, pdf2image, qrdet, transformers/LayoutLM, opencv, pymupdf, joblib).
3. Copy/adjust each `.env.*` (point `SQL_*` at a dev DB; set `STORAGEPATH`; create the `/data/Aadhaar/*` working folders).
4. Apply DB schema: run the DDL in `DatabaseSchemas/Table/` then the SPs in `DatabaseSchemas/StoreProcedures/`.
5. Seed `ProcessHealthCheck`: run `storage_checkup/storage_main.py` once.
6. Place ML weights at the paths the code expects (`/data/aadhaarmask/yollox_extended_last.pt`, `yollo11m_last.pt`, `model_layoutlm`, `text_image_orientation_infer`, `.model/`).
7. Run a stage manually: `python3.11 extraction/extraction_main.py` (from its directory). Start the masking API: `gunicorn -w 1 -b 0.0.0.0:8088 realtime_pwsgi:app --timeout 300` (from `realtimeapi/`).
8. Dashboard: `cd dashboard_apis && python app.py` (5050); `cd dashboard_ui && npm install && npm run dev`.

---

## 12. Troubleshooting Guide (developer)

| Symptom | Likely cause / fix |
|---------|--------------------|
| A stage never picks up rows | Status/worker mismatch. Identification needs `workers='Worker 1'` (`WORKERS_STATUS`); confirm the Worker stage ran. Check exact status strings vs `.env`. |
| Masking returns nothing / connection refused | Middleware `API_URL` is `:8080` but Gunicorn binds `:8088`. Align them. Confirm the API is up (`pgrep -f realtime_pwsgi`). |
| Masking decrypt error | AES key/IV in `middleware/crypto_util.py` must equal `realtimeapi/realtime_crypto_util.py`. |
| Stage silently exits | `memory_usage()` tripped — disk at `STORAGEPATH` ≥ threshold; `ProcessHealthCheck` row will show `IsCritical=1`. Free space. |
| Two runs collide / nothing happens | Stale `/tmp/<stage>.lock`. Note `ext_schedule.sh`, `up_schedule.sh`, and `cron_schedule.sh` **share `/tmp/ext_script.lock`** — a bug that can serialise unrelated stages; give each its own lock file. |
| Zip stage hits wrong DB | `zip/zip_Creation.py` has a **hard‑coded UAT connection string** and `OUTPUT_ZIP_DIR`; update before prod use. |
| RAR/MSG/PDF extraction fails | Missing OS tools (UnRAR, poppler, libmagic). Install them. |
| Crontab wiped unexpectedly | `scheduler/cron_main.py` starts with `crontab -r`; it fully rebuilds from `ProcessHealthCheck`. Manage schedules via DB `Action`/`ScheduleDate`, not by hand. |
| Upload “succeeds” but files remain on disk | Local purge `os.remove()` is **commented out** in `upload.py`; only DB/API status changes. Re‑enable deliberately. |
| Secrets exposure | All `.env` files contain plaintext DB and OmniDocs credentials and the AES key. Rotate and move to a secret store before any non‑POC deployment. |

---
*Generated from source on 2026‑06‑17. Primary source of truth: the code in this repository.*

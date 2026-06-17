# Aadhaar Masking Pipeline — User & Operations Manual

This manual is for **operators, support staff, and business users** who monitor and run the Aadhaar Masking system day‑to‑day. It explains what the system does, how to follow a document through it, what each status means, and what to do when something goes wrong. No coding knowledge is assumed.

---

## 1. System Overview

The Aadhaar Masking system automatically finds Aadhaar card numbers inside documents stored in **OmniDocs** (the document management system), hides (masks) those numbers, and puts the masked copies back into OmniDocs. This protects sensitive identity information while keeping the documents usable.

The system runs **automatically and continuously** — it is not started manually for each document. Work moves through a series of **stages**, each handling one part of the job:

1. **Download** – brings eligible documents out of OmniDocs onto the processing server.
2. **Extraction** – opens archives (ZIP/MSG/RAR/7z) and splits documents into individual files/pages.
3. **Worker** – assigns each file to a processing worker so work is shared evenly.
4. **Identification** – uses AI to detect whether an Aadhaar card is present and where.
5. **Masking** – hides the Aadhaar number on the detected pages.
6. **Output Creation** – rebuilds the finished document in its original format.
7. **Zip** – bundles multi‑part documents back together.
8. **Upload** – sends the masked documents back to OmniDocs and updates records.

Each stage runs on a schedule (typically once a minute) and picks up whatever work is ready, so documents flow through the pipeline without manual intervention.

A **Dashboard** (web page) shows live counts, statuses, document details, and system health for monitoring.

---

## 2. Processing Workflow (what happens to a document)

```
OmniDocs ──► Download ──► Extraction ──► Worker ──► Identification ──► Masking
                                                                          │
OmniDocs ◄── Upload ◄── Zip ◄── Output Creation ◄────────────────────────┘
```

A single document travels like this:

1. It is **downloaded** from OmniDocs to the server.
2. If it is an archive (ZIP/MSG/RAR/7z), it is **extracted** into its individual files. Each file is tracked separately from here on.
3. The file is **assigned to a worker**.
4. The AI **checks for an Aadhaar card**. Two outcomes:
   - **Aadhaar found** → continues to masking.
   - **Aadhaar not found** → skips masking; the document is still passed through unchanged.
5. Files with Aadhaar are **masked** (the Aadhaar number is covered).
6. The masked pages are reassembled into the **finished document** in its original format.
7. Multi‑part documents are **zipped** back together.
8. The finished document is **uploaded** back to OmniDocs, the original upload date is restored, and records are updated.

> Note: QR codes on Aadhaar cards are already covered during the Identification step.

---

## 3. Status Definitions

The system tracks progress using status values. These are the ones you will see on the Dashboard and in records.

### Download status (per document)
| Status | Meaning |
|--------|---------|
| `Yet to Download` | Eligible, waiting to be downloaded. |
| `Downloaded` | Successfully downloaded to the server. |
| `Failed` | Download failed (will be retried in later batches). |

### File processing status (per file)
| Status | Meaning |
|--------|---------|
| `Pending` | Downloaded, waiting for extraction. |
| `Queued` | Extracted successfully, ready for identification. |
| `Invalid Files` | File type not supported for masking (e.g. spreadsheet/Word doc). |
| `No Files` | An archive was opened but contained nothing usable. |
| `Zip` | Multi‑part document waiting to be bundled. |
| `Completed` | Finished and ready to upload. |
| `No Aadhar Found` | Processed; no Aadhaar present (still valid output). |
| `Failed` / `Error` | Processing failed after retries. |

### Identification status
| Status | Meaning |
|--------|---------|
| `Yet to start` | Waiting for AI identification. |
| `Completed` | Identification finished. |
| `Failed` | Identification failed after retries. |

### Masking result
| Status | Meaning |
|--------|---------|
| `Aadhar found` | An Aadhaar card was detected. |
| `Aadhar not found` | No Aadhaar card detected. |

### Masking processing status
| Status | Meaning |
|--------|---------|
| `Yet to Start` | Waiting to be masked. |
| `Completed` | Masking done successfully. |
| `Aadhaar Not Found` | Nothing to mask. |
| `Error` / `Failed` | Masking failed. |

### Output preparation status
| Status | Meaning |
|--------|---------|
| `Yet to start` | Waiting to rebuild the final document. |
| `Completed` | Final document created. |
| `Failed` | Rebuild failed. |
| `Not Applicable` | No rebuild needed. |

### Upload status
| Status | Meaning |
|--------|---------|
| (blank) / `yet to start` | Ready to upload. |
| `Completed` | Uploaded to OmniDocs successfully. |
| `Failed` | Upload failed. |

### System/process health (`ProcessHealthCheck`)
| Status | Meaning |
|--------|---------|
| `Running` | The stage is currently working. |
| `Ideal` | The stage finished its run and is idle (normal between runs). |
| `Critical` | A problem (e.g. disk almost full) — needs attention. |
| `Completed` | Health check recorded. |

---

## 4. Monitoring Process

Use the **Dashboard** (web UI) as the primary monitoring tool. It auto‑refreshes (default every 3 minutes) and shows:

- **Summary counts** by date range and status (downloaded, identified, masked, uploaded, failed).
- **Document details** — drill into individual documents and their current stage.
- **Month‑wise trends**.
- **Health check** — CPU and disk utilisation, and each stage’s status.

### Daily health checklist
1. Open the Dashboard; confirm counts are moving (today’s downloaded/uploaded numbers increasing).
2. Check the **Health** view: no stage stuck on `Critical`; CPU and disk below 70%.
3. Look for a rising number of `Failed`/`Error` records — investigate if it grows.
4. Confirm the **masking API is up** (see Failure Handling) — if it is down, masking stalls but other stages keep queueing work.

### Where to look beyond the Dashboard
- **`file_logs`** in the database records every important event with a stage label and any error message — the best place to see *why* something failed.
- **`ProcessHealthCheck`** shows each stage’s last status and description.

---

## 5. Operational Procedures

> Most operations are performed by adjusting the **`ProcessHealthCheck`** table (the system’s control panel) — usually by an administrator. Business users typically only monitor.

### Start, pause, or resume a stage
- Each stage has an **`Action`** value in `ProcessHealthCheck`. Setting it to `start` enables the stage; any other value disables it.
- A schedule rebuild (driven by `ScheduleDate`) then activates or comments out that stage in the system scheduler automatically.

### Change how fast a stage runs
- **Batch size** is controlled by `GetLimits` per stage (how many items it picks up per run).
- **Frequency** is controlled by `ScheduleDate` (interval in minutes).
- **Daily download cap** is `ProcessLimits` on the `Download` row.

### Reprocess a failed document
- Identify the failed record on the Dashboard / in `file_logs`.
- An administrator resets the relevant status back to the “waiting” value for that stage (e.g. set masking `processingStatus` back to `Yet to Start`), and the next scheduled run picks it up again.

### Restart the masking service
- The masking API is monitored by a watchdog that restarts it automatically if it stops. If masking is stuck, an administrator can confirm/restart it (see Deployment guide).

---

## 6. Failure Handling

| Situation | What you’ll see | What to do |
|-----------|-----------------|------------|
| **Disk almost full** | A stage shows `Critical` in health; stages stop early | Free up space under the storage path; stages resume automatically next run. |
| **Masking API down** | Masking records stay at `Yet to Start`; identification keeps completing | The watchdog should restart it; if not, ask an administrator to restart the masking service. |
| **A document fails repeatedly** | Status `Failed`/`Error`; ERROR rows in `file_logs` | Read the error in `file_logs`; if it’s a one‑off (corrupt file), it can be skipped; otherwise reset its status to reprocess. |
| **Unsupported file** | Status `Invalid Files` | Expected for spreadsheets/Word docs — these are not masked by design. |
| **Download failures** | `documents.DownloadStatus = Failed` | These are retried automatically in later download batches; persistent failures point to a DMS/connectivity issue. |
| **Whole stage not running** | No movement in counts; stage `Action` not `start` | Confirm the stage is enabled in `ProcessHealthCheck` and the scheduler is active. |
| **Upload failures** | `Upload_Status = Failed` | Usually OmniDocs API/credentials/connectivity; check `file_logs` Upload entries and retry. |

**Automatic safeguards already built in:**
- Each item is retried several times before being marked failed.
- Only one copy of each stage runs at a time (no double‑processing).
- A failed item does not block the rest of the batch.

---

## 7. FAQs

**Q: Does the system mask the whole Aadhaar number?**
A: It hides the middle digits, typically leaving the first and last few visible, consistent with standard Aadhaar masking. QR codes on the card are also covered.

**Q: What happens to documents that don’t contain an Aadhaar?**
A: They are still processed and passed through; they are marked “No Aadhar Found” and uploaded unchanged.

**Q: Which file types are supported?**
A: PDFs and common image formats, plus archives (ZIP/MSG/RAR/7z) which are opened first. Spreadsheets and Word documents are marked “Invalid Files” and are not masked.

**Q: How long does a document take?**
A: It depends on size and queue depth. Each stage runs about once a minute and processes a batch; a document moves stage‑by‑stage, so end‑to‑end time depends on how busy the pipeline is.

**Q: Are the original documents deleted?**
A: The original is replaced in OmniDocs by the masked version (via upload + delete), and the original upload date is preserved. Local server copies are managed by the cleanup step.

**Q: Can I make the system go faster?**
A: An administrator can increase per‑stage batch sizes and frequency, within the server’s CPU/disk limits.

**Q: Is the data secure in transit between stages?**
A: The masking request/response between the orchestrator and the masking AI service is encrypted.

---

## 8. Troubleshooting Guide (quick reference)

| Question | Check |
|----------|-------|
| Is the system processing today? | Dashboard summary — today’s downloaded/uploaded counts rising. |
| Why did a document fail? | `file_logs` entry for that file (has the stage and the error). |
| Where is a document right now? | Its statuses (download → file processing → identification → masking → output → upload). |
| Is a stage turned on? | `ProcessHealthCheck.Action` = `start` for that stage. |
| Is the server healthy? | Health view — CPU/disk under 70%, no `Critical`. |
| Did masking stop? | Masking records stuck at `Yet to Start` → masking API likely down. |
| Too slow? | Increase `GetLimits` / decrease `ScheduleDate` interval (admin). |

If a problem persists after these checks, escalate to the technical/deployment team with: the document’s identifier, the stage it’s stuck on, and the related `file_logs` message.

---
*For technical internals see `README_DEVELOPER.md`; for installation/operations on the server see `README_DEPLOYMENT.md`.*

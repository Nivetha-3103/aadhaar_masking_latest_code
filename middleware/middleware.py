from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import asc
from datetime import datetime, timezone
import logging
import os
import base64
import requests
import time
from urllib.parse import quote_plus
from dotenv import load_dotenv
from config import SQL_SERVER, SQL_DATABASE, SQL_USERNAME, SQL_PASSWORD, GET_LIMIT, API_URL, OUTPUT_FOLDER, TIME_DELAY, MAX_TRY, MASKING_STATUS, PROCESSING_STATUS, OUTPUT_STATUS, MASKING_FAILED_STATUS, MASKING_COMPLETED_STATUS, MASKING_ANF_STATUS, MEMORY_USAGE_THRESHOLD_PERCENT, STORAGEPATH
from crypto_util import encrypt_payload, decrypt_payload
from sqlalchemy.orm import Session
import psutil

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
env_path = os.path.join(BASE_DIR, '.env.middleware')
if not os.path.exists(env_path):
    env_path = os.path.join(BASE_DIR, 'config', '.env.middleware')
load_dotenv(dotenv_path=env_path)

# ---------- Flask Setup ----------
app = Flask(__name__)

# ---------- Logger Setup ----------
LOG_DIR = "logs"
os.makedirs(LOG_DIR, exist_ok=True)
log_filename = f"log-{datetime.now().strftime('%Y-%m-%d')}.txt"
log_filepath = os.path.join(LOG_DIR, log_filename)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[
        logging.FileHandler(log_filepath, encoding="utf-8", mode="a"),
        logging.StreamHandler()
    ]
)

# ---------- SQLAlchemy Setup ----------
driver = "ODBC Driver 18 for SQL Server"
if SQL_USERNAME and SQL_PASSWORD:
    app.config['SQLALCHEMY_DATABASE_URI'] = (
        f"mssql+pyodbc://{SQL_USERNAME}:{quote_plus(SQL_PASSWORD)}@{SQL_SERVER}/{SQL_DATABASE}"
        f"?driver={driver}&TrustServerCertificate=yes&Encrypt=yes"
    )
else:
    app.config['SQLALCHEMY_DATABASE_URI'] = (
        f"mssql+pyodbc://@{SQL_SERVER}/{SQL_DATABASE}"
        f"?driver={driver}&Trusted_Connection=yes&TrustServerCertificate=yes"
    )
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

# ---------- Models ----------


class ExtractionDetails(db.Model):
    __tablename__ = 'extractionDetails'
    __table_args__ = {"schema": "dbo", 'implicit_returning': False}
    id = db.Column(db.Integer, primary_key=True)
    extractedFileName = db.Column(db.String)
    pickleInputPath = db.Column(db.Text)
    maskingStatus = db.Column(db.String)
    outputFilePrepration = db.Column(db.String)
    outputProcessingTime = db.Column(db.String)
    outputFileGeneratedTime = db.Column(db.DateTime)
    pickleOutputPath = db.Column(db.Text)
    fileId = db.Column(db.Integer)
    processingStatus = db.Column(db.String)
    maskingProcessTime = db.Column(db.String)
    maskedOn = db.Column(db.DateTime, default=datetime.now)
    identifiedOn = db.Column(db.DateTime, default=datetime.now)


class FileLog(db.Model):
    __tablename__ = 'file_logs'
    __table_args__ = {"schema": "dbo"}
    log_id = db.Column(db.Integer, primary_key=True)
    log_description = db.Column(db.Text)
    log_type = db.Column(db.String)
    log_datetime = db.Column(db.DateTime, default=datetime.now)
    file_id = db.Column(db.Integer)
    log_error_code = db.Column(db.String)
    log_error_description = db.Column(db.Text)
    additional_information = db.Column(db.Text)
    worker_no = db.Column(db.String)
    failure_stage = db.Column(db.String)


class AadhaarOccurrence(db.Model):
    __tablename__ = 'aadhaar_occurrences'
    __table_args__ = {"schema": "dbo"}
    id = db.Column(db.Integer, primary_key=True)
    file_id = db.Column(db.Integer)
    file_name = db.Column(db.String)
    page_number = db.Column(db.Integer)
    aadhaar_count = db.Column(db.Integer)
    detection_method = db.Column(db.String)
    masking_status = db.Column(db.String)
    masked_at = db.Column(db.DateTime, default=datetime.now)


class ProcessHealthCheck(db.Model):
    __tablename__ = "ProcessHealthCheck"
    __table_args__ = {"schema": "dbo"}
    Id = db.Column(db.Integer, primary_key=True)
    ProcessName = db.Column(db.String(255))
    ProcessDescription = db.Column(db.String(1000))
    Status = db.Column(db.String(50))
    ProcessLimits = db.Column(db.BigInteger)
    GetLimits = db.Column(db.BigInteger)
    IsCritical = db.Column(db.Boolean, default=False)
    ServerName = db.Column(db.String(100))
    CreatedOn = db.Column(db.DateTime)
    UpdatedOn = db.Column(db.DateTime)


def get_process_details():
    try:
        return db.session.query(ProcessHealthCheck).filter_by(ProcessName='Middleware').first()
    except Exception as e:
        logging.error(f"Failed to get process details: {e}")
        return None
    finally:
        #db.session.close()
        logging.info(f"Finally block")


def update_process_details(status, process_description, is_critical=False):
    try:
        db.session.query(ProcessHealthCheck).filter_by(ProcessName='Middleware').update({
            'Status': status,
            'ProcessDescription': process_description,
            'IsCritical': is_critical,
            'UpdatedOn': datetime.now(timezone.utc)
        })
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        logging.error(f"Failed to update process details: {e}")
    finally:
        #db.session.close()
        logging.info(f"Finally block")

# ---------- Helpers ----------


def read_file_as_base64(path):
    try:
        with open(path, "rb") as f:
            return base64.b64encode(f.read()).decode('utf-8')
    except Exception as e:
        logging.error(f"Error reading file at {path}: {e}")
        return None


def save_base64_to_file(base64_data, output_path):
    try:
        with open(output_path, "wb") as f:
            f.write(base64.b64decode(base64_data))
        logging.info(f"Saved output file: {output_path}")
        return True
    except Exception as e:
        logging.error(f"Error saving base64 to file: {e}")
        return False


def fetch_pending_rows():
    try:
        process_details = get_process_details()
        if process_details:
            return ExtractionDetails.query.filter(
                ExtractionDetails.maskingStatus.ilike(f"{MASKING_STATUS}"),
                ExtractionDetails.processingStatus == PROCESSING_STATUS
            ).limit(int(process_details.GetLimits)).all()
        else:
            return ExtractionDetails.query.filter(
                ExtractionDetails.maskingStatus.ilike(f"{MASKING_STATUS}"),
                ExtractionDetails.processingStatus == PROCESSING_STATUS
            ).limit(GET_LIMIT).all()
    except Exception as e:
        logging.error(f"Error fetching rows: {e}")
        return []


def insert_log(**kwargs):
    try:
        log = FileLog(**kwargs)
        db.session.add(log)
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        logging.error(f"Error inserting log: {e}")


def update_processing_status(record_id, processing_time, status):
    try:
        record = db.session.get(ExtractionDetails, record_id)
        if record:
            record.processingStatus = status
            record.maskingProcessTime = f"{processing_time}"
            db.session.commit()
    except Exception as e:
        db.session.rollback()
        logging.error(f"Failed to update processing status: {e}")


def update_file_output_path(record_id, new_path):
    try:
        record = db.session.get(ExtractionDetails, record_id)
        if record:
            record.outputFilePrepration = f"{OUTPUT_STATUS}"
            record.maskedOn = datetime.now()
            record.pickleOutputPath = new_path
            db.session.commit()
    except Exception as e:
        db.session.rollback()
        logging.error(f"Error updating output path: {e}")


def insert_aadhaar_occurrence(file_id, file_name, page_number, aadhaar_count, detection_method):
    try:
        occ = AadhaarOccurrence(
            file_id=file_id,
            file_name=file_name,
            page_number=page_number,
            aadhaar_count=aadhaar_count,
            detection_method=detection_method,
            masking_status='Masked'
        )
        db.session.add(occ)
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        logging.error(f"Error inserting Aadhaar occurrence: {e}")


def memory_usage():
    mem = psutil.disk_usage(STORAGEPATH)
    used_percent = mem.percent
    if used_percent >= MEMORY_USAGE_THRESHOLD_PERCENT:
        logging.info(
            f"Memory usage is high ({used_percent}%). Taking action...")
        update_process_details(
            status="Ideal",
            process_description=f"Memory usage is high ({used_percent}%). Taking action...",
            is_critical=True
        )
        exit()
    else:
        logging.info(
            f"Memory usage is normal ({used_percent}%).")


def start_process():

    try:
        logging.info("Process started")

        update_process_details(
            status="Running",
            process_description="Middleware process has been started.",
            is_critical=False
        )

        rows = fetch_pending_rows()

        memory_usage()

        if not rows:
            logging.info("No Pending Records found")

        for record in rows:
            file_id = record.id
            file_path = record.pickleInputPath
            file_name = os.path.basename(file_path)
            org_file_name = record.extractedFileName
            org_file_id = record.id
            org_file_id1 = record.fileId
            processing_time = "0"

            insert_log(
                file_id=org_file_id, log_description=f"{file_name} processing started", log_type="INFO", failure_stage="Masking")

            base64_data = read_file_as_base64(file_path)
            if not base64_data:
                update_processing_status(
                    file_id, processing_time, MASKING_FAILED_STATUS)
                insert_log(file_id=org_file_id, log_description=f"{file_name} file read error",
                           log_type="ERROR", log_error_description="Unable to read file", failure_stage="Masking")
                continue

            payload = {"fileName": file_name, "fileBytes": base64_data}
            encrypted_payload = encrypt_payload(payload)

            retry_count, success = 0, False

            while retry_count < int(MAX_TRY) and not success:
                try:
                    response = requests.post(
                        API_URL, json={"data": encrypted_payload})
                    if response.status_code == 200:
                        success = True
                        decrypted_data = decrypt_payload(
                            response.json().get("data"))

                        occurrences = decrypted_data.get(
                            "aadhaar_occurrences", [])
                        file_byte_array = decrypted_data.get("filebytearray")
                        processing_time = decrypted_data.get(
                            "processing_time", "0")
                        output_file_path = decrypted_data.get(
                            "output_filepath")
                        execution_status = decrypted_data.get(
                            "execution_status", {})

                        if file_byte_array:
                            os.makedirs(OUTPUT_FOLDER, exist_ok=True)
                            output_file_path = os.path.join(
                                OUTPUT_FOLDER, os.path.basename(output_file_path))
                            if save_base64_to_file(file_byte_array, output_file_path):
                                update_file_output_path(
                                    file_id, output_file_path)

                        status = execution_status.get("status", "").lower()
                        error_description = execution_status.get("error", "")

                        if status == "failed":
                            update_processing_status(
                                file_id, processing_time, 'Error')
                            insert_log(file_id=org_file_id, log_description=f"{file_name} processing failed",
                                       log_type="ERROR", log_error_description=error_description, failure_stage="Masking")
                            break

                        if occurrences:
                            for occ in occurrences:
                                insert_aadhaar_occurrence(
                                    org_file_id1,
                                    org_file_name,
                                    occ.get("page_number"),
                                    occ.get("aadhaar_count"),
                                    occ.get("detection_method")
                                )

                            update_processing_status(
                                file_id, processing_time, MASKING_COMPLETED_STATUS)
                            insert_log(file_id=org_file_id, log_description=f"{file_name} processed with Aadhaar occurrences", additional_information=str(
                                occurrences), log_type="INFO", failure_stage="Masking")
                        else:
                            update_processing_status(
                                file_id, processing_time, MASKING_ANF_STATUS)
                            insert_log(
                                file_id=org_file_id, log_description=f"{file_name} processed but no Aadhaar found", log_type="INFO", failure_stage="Masking")

                    elif response.status_code == 500:
                        logging.error(f"Server Error: {response.text}")

                except Exception as api_error:
                    retry_count += 1
                    logging.error(
                        f"API call failed. Attempt {retry_count}/{MAX_TRY}: {api_error}")
                    if retry_count >= int(MAX_TRY):
                        update_processing_status(
                            file_id, processing_time, MASKING_FAILED_STATUS)
                        insert_log(file_id=org_file_id, log_description=f"{file_name} API failed after retries", log_type="ERROR", log_error_description=str(
                            api_error), failure_stage="Masking")
                    else:
                        time.sleep(int(TIME_DELAY))

            update_process_details(
                status="Ideal",
                process_description='Middleware process completed successfully.',
                is_critical=True
            )
    except Exception as e:
        logging.error(f"An error occurred during processing: {e}")
        update_process_details(
            status="Ideal",
            process_description=str(e),
            is_critical=True
        )


if __name__ == '__main__':
    with app.app_context():
        session = db.session
        start_process()

import os
import logging
import shutil
import time
from datetime import datetime, timezone
from dotenv import load_dotenv
from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import func, asc, desc
from sqlalchemy.orm import sessionmaker
import py7zr
import rarfile
import zipfile
import tempfile
import extract_msg
from PyPDF2 import PdfReader
from urllib.parse import quote_plus
import psutil

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
env_path = os.path.join(BASE_DIR, '.env.extraction')
if not os.path.exists(env_path):
    env_path = os.path.join(BASE_DIR, 'config', '.env.extraction')
if not os.path.exists(env_path):
    print(".env.extraction file not found in root or config directory.")
load_dotenv(dotenv_path=env_path)

app = Flask(__name__)
db = SQLAlchemy()

SQL_SERVER = os.getenv("SQL_SERVER")
SQL_DATABASE = os.getenv("SQL_DATABASE")
SQL_USERNAME = os.getenv("SQL_USERNAME")
SQL_PASSWORD = quote_plus(os.getenv("SQL_PASSWORD"))
SQL_DRIVER = os.getenv("SQL_DRIVER", "ODBC Driver 18 for SQL Server")
LIMIT = int(os.getenv("LIMIT", 10))
SHARED_FOLDER = os.getenv("SHARED_FOLDER")
FILE_OPERATION = os.getenv('FILE_OPERATION', 'move').lower()
RETRY_COUNT = int(os.getenv("RETRY_COUNT", 3))
RETRY_DELAY = int(os.getenv("RETRY_DELAY", 60))
INVALID_EXTENSIONS = os.getenv(
    "INVALID_EXTENSIONS", ".xlsx,.xlx,.csv,.doc,.docx,.txt").split(',')
ARCHIVE_EXTENSIONS = os.getenv(
    "ARCHIVE_EXTENSIONS", ".msg,.zip,.rar,.7z").split(',')

STATUS_PENDING = os.getenv("STATUS_PENDING", "Pending")
STATUS_INVALID_FILES = os.getenv("STATUS_INVALID_FILES", "Invalid Files")
STATUS_NO_FILES = os.getenv("STATUS_NO_FILES", "No Files")
STATUS_QUEUED = os.getenv("STATUS_QUEUED", "Queued")
STATUS_FAILED = os.getenv("STATUS_FAILED", "Failed")
ORDER_DIRECTION = os.getenv("ORDER_DIRECTION", "desc").lower()
STORAGEPATH = os.getenv("STORAGEPATH")
STATUS_YET_TO_START = os.getenv("STATUS_YET_TO_START", "Yet to start")
MEMORY_USAGE_THRESHOLD_PERCENT = int(
    os.getenv("MEMORY_USAGE_THRESHOLD_PERCENT", 70))

attachment_dir = "attachments"

if SQL_USERNAME and SQL_PASSWORD:
    app.config["SQLALCHEMY_DATABASE_URI"] = (
        f"mssql+pyodbc://{SQL_USERNAME}:{SQL_PASSWORD}@{SQL_SERVER}/{SQL_DATABASE}"
        f"?driver=ODBC Driver 18 for SQL Server&TrustServerCertificate=yes&Encrypt=yes"
    )
else:
    app.config["SQLALCHEMY_DATABASE_URI"] = (
        f"mssql+pyodbc://@{SQL_SERVER}/{SQL_DATABASE}"
        f"?driver={SQL_DRIVER}&Trusted_Connection=yes&TrustServerCertificate=yes"
    )
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db.init_app(app)

LOG_DIR = "logs"
os.makedirs(LOG_DIR, exist_ok=True)
log_filename = f"log-{datetime.now().strftime('%Y-%m-%d')}.txt"
log_filepath = os.path.join(LOG_DIR, log_filename)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[logging.FileHandler(
        log_filepath, encoding="utf-8", mode="a"), logging.StreamHandler()]
)


class File(db.Model):
    __tablename__ = "files"
    __table_args__ = {"schema": "dbo"}
    id = db.Column(db.Integer, primary_key=True)
    file_name = db.Column(db.String(255))
    file_path = db.Column(db.String(255))
    output_file_path = db.Column(db.String(500), nullable=True)
    total_pages = db.Column(db.Integer)
    uploaded_by = db.Column(db.String(100))
    processing_status = db.Column(db.String(50))
    processing_time = db.Column(db.Float)
    uploaded_at = db.Column(db.DateTime)
    downloaded_on = db.Column(db.DateTime, nullable=True)
    processing_type = db.Column(db.String(50))
    purged_on = db.Column(db.DateTime, nullable=True)
    purged_status = db.Column(db.String(50))
   # processing_count = db.Column(db.Integer, default=0, nullable=False)
    DeleteStatus = db.Column(db.String(50), nullable=True)
    documentindex = db.Column(db.String(100), nullable=True)
    Upload_Status = db.Column(db.String(500), nullable=True)
    ProcessStartOn = db.Column(db.DateTime, nullable=True)


class ExtractionDetail(db.Model):
    __tablename__ = "extractionDetails"
    __table_args__ = {"schema": "dbo"}
    id = db.Column(db.Integer, primary_key=True)
    fileId = db.Column(db.Integer)
    orginalFileName = db.Column(db.String(255))
    extractedFileName = db.Column(db.String(255))
    extractedOn = db.Column(db.DateTime)
    extractionProcessingTime = db.Column(db.String(20))
    imageArray = db.Column(db.Text)
    identificationStatus = db.Column(db.String(50))
    identifiedOn = db.Column(db.DateTime)
    identificationProcessingTime = db.Column(db.String(20))
    binaryFilePath = db.Column(db.String(500))
    maskingStatus = db.Column(db.String(50))
    maskedOn = db.Column(db.DateTime)
    maskingProcessTime = db.Column(db.String(20))
    outputFilePrepration = db.Column(db.String(50))
    outputFileGeneratedTime = db.Column(db.DateTime)
    outputProcessingTime = db.Column(db.String(20))
    pageCount = db.Column(db.Integer, default=1)
    extractedFilePath = db.Column(db.String(500))


class FileLog(db.Model):
    __tablename__ = 'file_logs'
    __table_args__ = {"schema": "dbo"}
    log_id = db.Column(db.Integer, primary_key=True)
    log_description = db.Column(db.Text)
    log_type = db.Column(db.String)
    log_datetime = db.Column(db.DateTime, default=datetime.now)
    file_id = db.Column(db.Integer)
    extraction_id = db.Column(db.Integer)
    log_error_code = db.Column(db.String)
    log_error_description = db.Column(db.Text)
    additional_information = db.Column(db.Text)
    worker_no = db.Column(db.String)
    failure_stage = db.Column(db.String)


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
    session = Session()
    try:
        return session.query(ProcessHealthCheck).filter_by(ProcessName='Extraction').first()
    except Exception as e:
        logging.error(f"Failed to get process details: {e}")
        return None
    finally:
        session.close()


def update_process_details(status, process_description, is_critical=False):
    session = Session()
    try:
        session.query(ProcessHealthCheck).filter_by(ProcessName='Extraction').update({
            'Status': status,
            'ProcessDescription': process_description,
            'IsCritical': is_critical,
            'UpdatedOn': datetime.now(timezone.utc)
        })
        session.commit()
    except Exception as e:
        session.rollback()
        logging.error(f"Failed to update process details: {e}")
    finally:
        session.close()


def insert_file_log(file_id=None, log_type="INFO", description=None, error_code=None,
                    error_description=None, stage=None, worker_no=None, additional_info=None):
    session = Session()
    try:
        log = FileLog(
            file_id=file_id,
            log_type=log_type,
            log_description=description,
            log_error_code=error_code,
            log_error_description=error_description,
            failure_stage=stage,
            worker_no=worker_no,
            additional_information=additional_info,
        )
        session.add(log)
        session.commit()
    except Exception as e:
        session.rollback()
        logging.error(f"Failed to log to file_logs: {e}")
    finally:
        session.close()


def get_pending_files():
    session = Session()
    try:
        order_func = desc if ORDER_DIRECTION == "desc" else asc
        process_details = get_process_details()
        if process_details:
            return session.query(File).filter(func.lower(File.processing_status) == STATUS_PENDING.lower())\
                .order_by(order_func(File.id)).limit(int(process_details.GetLimits)).all()
        else:
            return session.query(File).filter(func.lower(File.processing_status) == STATUS_PENDING.lower())\
                .order_by(order_func(File.id)).limit(LIMIT).all()

    except Exception as e:
        logging.error(f"Failed to fetch pending files: {e}")
        return []
    finally:
        session.close()


def mark_file_invalid(file):
    session = Session()
    try:
        file.processing_status = STATUS_INVALID_FILES
        session.merge(file)
        session.commit()
    except Exception as e:
        session.rollback()
        logging.error(f"Failed to mark file as invalid: {e}")
    finally:
        session.close()


def mark_file_no_files(file_id):
    session = Session()
    try:
        file = session.get(File, file_id)
        if file:
            file.processing_status = STATUS_NO_FILES
            session.commit()
    except Exception as e:
        session.rollback()
        logging.error(f"Failed to mark file as no files: {e}")
    finally:
        session.close()


def update_file_after_extraction(file_id, status):
    session = Session()
    try:
        file = session.get(File, file_id)
        if file:
            file.ProcessStartOn = datetime.now()
            file.processing_status = status
            session.commit()
    except Exception as e:
        session.rollback()
        logging.error(f"Failed to update file after extraction: {e}")
    finally:
        session.close()


def insert_extraction_detail(file_id, org_file_name, moved_path, page_count):
    session = Session()
    try:
        extraction_entry = ExtractionDetail(
            fileId=file_id,
            orginalFileName=org_file_name,
            extractedFileName=os.path.basename(moved_path),
            extractedOn=datetime.now(),
            extractionProcessingTime="0",
            pageCount=page_count,
            extractedFilePath=moved_path,
            identificationStatus=STATUS_YET_TO_START
        )
        session.add(extraction_entry)
        session.commit()
    except Exception as e:
        session.rollback()
        logging.error(f"Failed to insert extraction detail: {e}")
    finally:
        session.close()


def retry(func, retries, delay, *args, **kwargs):
    for attempt in range(1, retries+1):
        try:
            return func(*args, **kwargs)
        except Exception as e:
            logging.warning(f"Attempt {attempt} failed: {e}")
            if attempt < retries:
                time.sleep(delay)
            else:
                raise


def move_file_if_valid(FILE_ID, FILE_PATH, SHARED_FOLDER, documentindex):
    if not os.path.isfile(FILE_PATH):
        insert_file_log(FILE_ID, "ERROR",
                        f"Not a valid file: {FILE_PATH}", stage="Extraction")
        raise Exception(f"File not found: {FILE_PATH}")
    try:
        current_date_folder = datetime.now().strftime("%Y-%m-%d")
        destination_folder = os.path.join(SHARED_FOLDER, current_date_folder)
        os.makedirs(destination_folder, exist_ok=True)
        original_name = os.path.basename(FILE_PATH)
        renamed_name = f"{documentindex}_{original_name}" if documentindex else original_name
        destination_path = os.path.join(destination_folder, renamed_name)

        if FILE_OPERATION == 'move':
            shutil.move(FILE_PATH, destination_path)
        elif FILE_OPERATION == 'copy':
            shutil.copy(FILE_PATH, destination_path)
        else:
            logging.error(f"Unsupported operation: {FILE_OPERATION}")
            return None
        return destination_path
    except Exception as e:
        insert_file_log(FILE_ID, "ERROR",
                        f"Failed to move {FILE_PATH}: {e}", stage="Extraction")
        raise


def extract_and_process_recursive(file_id, org_file_name, file_name, file_path, documentindex, depth=0):
    if depth > 5:
        logging.warning(f"Max recursion depth reached for: {file_path}")
        insert_file_log(
            file_id, "WARNING", f"Max recursion depth for: {file_path}", stage="Extraction")
        return

    extracted_files = []

    try:
        if file_path.lower().endswith('.zip'):
            with zipfile.ZipFile(file_path, 'r') as zip_ref:
                with tempfile.TemporaryDirectory() as temp_dir:
                    zip_ref.extractall(temp_dir)
                    for root, _, files in os.walk(temp_dir):
                        for file in files:
                            extracted_file = os.path.join(root, file)
                            extracted_files.append(extracted_file)
                            extract_and_process_recursive(
                                file_id, org_file_name, file, extracted_file, documentindex, depth+1)

        elif file_path.lower().endswith('.7z'):
            with py7zr.SevenZipFile(file_path, mode='r') as archive:
                with tempfile.TemporaryDirectory() as temp_dir:
                    archive.extractall(path=temp_dir)
                    for root, _, files in os.walk(temp_dir):
                        for file in files:
                            extracted_file = os.path.join(root, file)
                            extracted_files.append(extracted_file)
                            extract_and_process_recursive(
                                file_id, org_file_name, file, extracted_file, documentindex, depth+1)

        elif file_path.lower().endswith('.rar'):
            with rarfile.RarFile(file_path) as archive:
                with tempfile.TemporaryDirectory() as temp_dir:
                    archive.extractall(path=temp_dir)
                    for root, _, files in os.walk(temp_dir):
                        for file in files:
                            extracted_file = os.path.join(root, file)
                            extracted_files.append(extracted_file)
                            extract_and_process_recursive(
                                file_id, org_file_name, file, extracted_file, documentindex, depth+1)

        elif file_path.lower().endswith('.msg'):
            try:
                msg = extract_msg.Message(file_path)
                with tempfile.TemporaryDirectory() as temp_dir:
                    for attachment in msg.attachments:
                        attachment_filename = attachment.longFilename or attachment.shortFilename
                        if not attachment_filename:
                            continue
                        os.makedirs(attachment_dir, exist_ok=True)
                        extracted_file_path = attachment.save(
                            customPath="attachments/")[1]
                        extracted_files.append(extracted_file_path)
                        extract_and_process_recursive(
                            file_id, org_file_name, attachment_filename, extracted_file_path, documentindex, depth+1)
            except Exception as e:
                update_file_after_extraction(file_id, STATUS_FAILED)
                logging.warning(
                    f"Failed to extract .msg file: {file_path} - {e}")
                insert_file_log(
                    file_id, "ERROR", f"Failed to extract .msg file: {file_path} - {e}", stage="Extraction")
                return

        else:
            try:
                moved_path = retry(move_file_if_valid, RETRY_COUNT, RETRY_DELAY,
                                   file_id, file_path, SHARED_FOLDER, documentindex)
                if moved_path:
                    page_count = 1
                    if moved_path.lower().endswith('.pdf'):
                        try:
                            with open(moved_path, 'rb') as f:
                                reader = PdfReader(f)
                                page_count = len(reader.pages)
                        except Exception as e:
                            page_count = 1
                    insert_extraction_detail(
                        file_id, org_file_name, moved_path, page_count)
                    update_file_after_extraction(file_id, STATUS_QUEUED)
            except Exception as e:
                logging.warning(
                    f"File move or detail insertion failed: {file_path} - {e}")
                insert_file_log(
                    file_id, "ERROR", f"Failed to move or record file: {file_path} - {e}", stage="Extraction")

    except Exception as e:
        update_file_after_extraction(file_id, STATUS_FAILED)
        logging.error(f"Unexpected error during extraction: {file_path} - {e}")
        insert_file_log(
            file_id, "ERROR", f"Unexpected error during extraction: {file_path} - {e}", stage="Extraction")

    if not extracted_files and any(file_path.lower().endswith(ext) for ext in ARCHIVE_EXTENSIONS):
        mark_file_no_files(file_id)
        insert_file_log(
            file_id, "INFO", f"No valid files found inside: {file_path}", stage="Extraction")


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
    else:
        logging.info(
            f"Memory usage is normal ({used_percent}%).")


if __name__ == "__main__":
    with app.app_context():
        Session = sessionmaker(bind=db.engine)
        try:
            logging.info("Starting extraction process...")
            update_process_details(
                status="Running",
                process_description="Extraction process is running",
                is_critical=False
            )
            memory_usage()
            pending_files = get_pending_files()
            if not pending_files:
                logging.info("No Pending files")
            fileId = ''
            for file in pending_files:
                fileId = file.id
                if any(file.file_name.lower().endswith(ext) for ext in INVALID_EXTENSIONS):
                    mark_file_invalid(file)
                    insert_file_log(
                        file.id, "INFO", f"Marked as Invalid: {file.file_name}", stage="Validation")
                    continue
                if file.file_path and '\x00' not in file.file_path:
                    insert_file_log(
                        file.id, "INFO", f"Extraction started for {file.file_name}", stage="Extraction")
                    retry(
                        extract_and_process_recursive,
                        retries=RETRY_COUNT,
                        delay=RETRY_DELAY,
                        file_id=file.id,
                        org_file_name=file.file_name,
                        file_name=file.file_name,
                        file_path=file.file_path,
                        documentindex=file.documentindex
                    )
                    insert_file_log(
                        file.id, "INFO", f"Extraction Completed for {file.file_name}", stage="Extraction")
                else:
                    update_file_after_extraction(file.id, STATUS_FAILED)
                    insert_file_log(
                        file.id, "WARNING", f"Invalid path: {file.file_path}", stage="Validation")
                update_process_details(
                    status="Ideal",
                    process_description="Extraction process has been completed successfully",
                    is_critical=False
                )
        except Exception as e:
            update_file_after_extraction(file.id, STATUS_FAILED)
            insert_file_log(file_id=fileId, log_type="ERROR",
                            description=str(e), stage="Extraction")
            update_process_details(
                status="Ideal",
                process_description=str(e),
                is_critical=True
            )
        finally:
            if os.path.exists(attachment_dir):
                shutil.rmtree(attachment_dir)
                logging.info(f"Deleted: {attachment_dir}")

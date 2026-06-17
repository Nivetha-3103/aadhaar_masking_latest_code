import os
import io
import logging
from datetime import datetime, timezone
from dotenv import load_dotenv
from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import func, or_, asc
from urllib.parse import quote_plus
from pathlib import Path
import fitz
from PIL import Image
import joblib
import magic
import time
from sqlalchemy.orm import Session
import psutil

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
env_path = os.path.join(BASE_DIR, '.env.outputfilecreation')
if not os.path.exists(env_path):
    env_path = os.path.join(BASE_DIR, 'config', '.env.outputfilecreation')
load_dotenv(dotenv_path=env_path)

app = Flask(__name__)
db = SQLAlchemy()

SQL_SERVER = os.getenv("SQL_SERVER")
SQL_DATABASE = os.getenv("SQL_DATABASE")
SQL_USERNAME = os.getenv("SQL_USERNAME")
SQL_PASSWORD = quote_plus(os.getenv("SQL_PASSWORD"))
SQL_DRIVER = os.getenv("SQL_DRIVER", "ODBC Driver 18 for SQL Server")
LIMIT = os.getenv("LIMIT")
OUTPUT_FOLDER = os.getenv("OUTPUT_FOLDER")

FILE_OPERATION = os.getenv('FILE_OPERATION', 'move').lower()

OUTPUT_STATUS_COMPLETED = os.getenv("OUTPUT_CREATION_COMPLETED", "Completed")
OUTPUT_STATUS_FAILED = os.getenv("OUTPUT_CREATION_FAILED", "Failed")
RETRY_COUNT = int(os.getenv("RETRY_COUNT", "3"))
RETRY_DELAY = int(os.getenv("RETRY_DELAY", "60"))

MASKING_STATUS = os.getenv("MASKING_STATUS", "aadhar found").lower()
PROCESSING_STATUS_1 = os.getenv("PROCESSING_STATUS_1", "completed").lower()
PROCESSING_STATUS_2 = os.getenv(
    "PROCESSING_STATUS_2", "aadhar not found").lower()
OUTPUT_FILE_STATUS = os.getenv("OUTPUT_FILE_STATUS", "yet to start").lower()
MEMORY_USAGE_THRESHOLD_PERCENT = int(
    os.getenv("MEMORY_USAGE_THRESHOLD_PERCENT"))
IDENTIFICATION_STATUS_IGNORE = os.getenv(
    "IDENTIFICATION_STATUS_IGNORE", "failed").lower()
STORAGEPATH = os.getenv("STORAGEPATH")

attachment_dir = "attachments"

if SQL_USERNAME and SQL_PASSWORD:
    app.config["SQLALCHEMY_DATABASE_URI"] = (
        f"mssql+pyodbc://{SQL_USERNAME}:{SQL_PASSWORD}@{SQL_SERVER}/{SQL_DATABASE}"
        f"?driver={SQL_DRIVER}&TrustServerCertificate=yes&Encrypt=yes"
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

for handler in logging.root.handlers[:]:
    logging.root.removeHandler(handler)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[
        logging.FileHandler(log_filepath, encoding="utf-8", mode="a"),
        logging.StreamHandler()
    ]
)


class ExtractionDetail(db.Model):
    __tablename__ = "extractionDetails"
    __table_args__ = {"schema": "dbo", 'implicit_returning': False}

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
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
    outputFilePath = db.Column(db.String(500))
    pageCount = db.Column(db.Integer, default=1)
    extractedFilePath = db.Column(db.String(500))
    pickleInputPath = db.Column(db.String(500))
    pickleOutputPath = db.Column(db.String(500))
    processingStatus = db.Column(db.String(500))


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


def get_process_details(process_name='Output Creation'):
    try:
        return db.session.query(ProcessHealthCheck).filter_by(ProcessName=process_name).first()
    except Exception as e:
        logging.error(
            f"[get_process_details] Failed to get process details: {e}")
        return None


def update_process_details(status, process_description, is_critical=False, process_name='Output Creation'):
    try:
        result = db.session.query(ProcessHealthCheck).filter_by(ProcessName=process_name).update({
            'Status': status,
            'ProcessDescription': process_description,
            'IsCritical': is_critical,
            'UpdatedOn': datetime.now(timezone.utc)
        })
        if result:
            db.session.commit()
        else:
            logging.warning(
                f"[update_process_details] No record found for ProcessName='{process_name}'")
    except Exception as e:
        db.session.rollback()
        logging.error(
            f"[update_process_details] Failed to update process details: {e}")


class JoblibDataManager:
    def __init__(self, default_extension=".pkl"):
        self.default_extension = default_extension

    def load(self, filename, directory="."):
        path = Path(directory) / filename
        if not path.suffix:
            path = path.with_suffix(self.default_extension)
        if not path.exists():
            return None
        return joblib.load(path)


class PDFPageReplacer:
    def __init__(self, pdf_path):
        self.pdf_path = pdf_path
        self.doc = fitz.open(pdf_path)
        self.replacements = []

    def replace_page_with_image(self, page_number, image):
        if page_number < 1 or page_number > len(self.doc):
            raise ValueError(f"Page number {page_number} is out of range.")
        self.replacements.append((page_number, image))

    def _get_output_path_in_directory(self, output_dir):
        filename = os.path.basename(self.pdf_path)
        return os.path.join(output_dir, filename)

    def save(self, output_dir):
        if not os.path.isdir(output_dir):
            raise ValueError(f"{output_dir} is not a valid directory.")

        for page_number, image in sorted(self.replacements, reverse=True):
            img_buffer = io.BytesIO()
            image.save(img_buffer, format="PDF")
            img_buffer.seek(0)

            img_pdf = fitz.open("pdf", img_buffer)

            self.doc.delete_page(page_number - 1)
            self.doc.insert_pdf(img_pdf, from_page=0,
                                to_page=0, start_at=page_number - 1)

            img_pdf.close()

        output_path = self._get_output_path_in_directory(output_dir)
        file_path = self._get_output_path_in_directory(output_dir)
        self.doc.save(output_path)
        self.doc.close()

        print(f"PDF saved at: {output_path}")
        return output_path


class FileImageReplacer:
    def __init__(self, pickle_file, input_file, output_dir):
        self.pickle_file = pickle_file
        self.input_file = input_file
        self.output_dir = output_dir
        self.mime = magic.Magic(mime=True)
        self.data_manager = JoblibDataManager()
        self.image_data = self.load_data(pickle_file)

    def load_data(self, filename):
        return self.data_manager.load(filename=filename)

    def is_pdf_file(self, file_content: bytes):
        return file_content[:4] == b'%PDF'  # Value True or False

    def is_image_file(self, file_content: bytes):
        mime_type = self.mime.from_buffer(file_content[:1024])
        return mime_type.startswith('image/')  # Value True or False

    def process_file(self):
        file_content = open(self.input_file, 'rb').read()
        # ext = os.path.splitext(self.input_file)[1].lower()

        if self.is_pdf_file(file_content):
            return self.replace_images_in_pdf()
        elif self.is_image_file(file_content):
            return self.replace_image_file()
        else:
            raise ValueError(f"Unsupported file type {self.input_file}")

    def replace_images_in_pdf(self):
        replacer = PDFPageReplacer(self.input_file)
        for index, content in self.image_data.items():
            img = Image.open(io.BytesIO(content))
            replacer.replace_page_with_image(index, img)
        return replacer.save(self.output_dir)

    def replace_image_file(self):
        # We assume single image in the pickle file
        if not self.image_data:
            raise ValueError("Pickle file is empty.")

        # Get the first image from the pickle dict
        first_image_data = next(iter(self.image_data.values()))
        img = Image.open(io.BytesIO(first_image_data))

        self.img = img

        output_path = os.path.join(
            self.output_dir, os.path.basename(self.input_file))
        print(f"Image saved at: {output_path}")
        img.save(output_path)
        return output_path


def get_yettostart_records(limit=LIMIT):
    process_details = get_process_details('Output Creation')
    if process_details:
        return ExtractionDetail.query.filter(
            func.lower(ExtractionDetail.maskingStatus) == MASKING_STATUS,
            or_(
                func.lower(
                    ExtractionDetail.processingStatus) == PROCESSING_STATUS_1,
                func.lower(ExtractionDetail.processingStatus).like(
                    f"%{PROCESSING_STATUS_2}%")
            ),
            func.lower(
                ExtractionDetail.outputFilePrepration) == OUTPUT_FILE_STATUS,
            func.lower(
                ExtractionDetail.identificationStatus) != IDENTIFICATION_STATUS_IGNORE
        ).limit(int(process_details.GetLimits)).all()
    else:
        return ExtractionDetail.query.filter(
            func.lower(ExtractionDetail.maskingStatus) == MASKING_STATUS,
            or_(
                func.lower(
                    ExtractionDetail.processingStatus) == PROCESSING_STATUS_1,
                func.lower(ExtractionDetail.processingStatus).like(
                    f"%{PROCESSING_STATUS_2}%")
            ),
            func.lower(
                ExtractionDetail.outputFilePrepration) == OUTPUT_FILE_STATUS,
            func.lower(
                ExtractionDetail.identificationStatus) != IDENTIFICATION_STATUS_IGNORE
        ).limit(limit).all()


def insert_file_log(file_id=None, log_type="INFO", description=None, error_code=None,
                    error_description=None, stage=None, worker_no=None, additional_info=None):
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
        db.session.add(log)
        db.session.commit()
    except Exception as e:
        logging.error(f"Failed to log to file_logs: {e}")


def memory_usage():
    mem = psutil.disk_usage(STORAGEPATH)
    used_percent = mem.percent
    if used_percent >= MEMORY_USAGE_THRESHOLD_PERCENT:
        logging.info(
            f"Memory usage is high ({used_percent}%). Taking action...")
        update_process_details(
            status="Ideal",
            process_description=f"Memory usage is high ({used_percent}%). Taking action...",
            is_critical=True,
            process_name='Output Creation'
        )
        exit()
    else:
        logging.info(
            f"Memory usage is normal ({used_percent}%).")


if __name__ == "__main__":
    with app.app_context():
        session = db.session
        try:
            logging.info("Output creation process started.")

            update_process_details(
                status="Running",
                process_description="Output creation has been started.",
                is_critical=False,
                process_name='Output Creation'
            )
            
            memory_usage()
            
            extracted_files = get_yettostart_records()
            if not extracted_files:
                logging.info("No files found.")
            else:
                for file in extracted_files:
                    retries = 0
                    success = False

                    while retries < RETRY_COUNT and not success:
                        try:
                            logging.info(
                                f"Filename: {file.extractedFileName} Filepath: {file.extractedFilePath}"
                            )

                            start_time = datetime.now()

                            insert_file_log(
                                file_id=file.id,
                                description=f"Output creation started for {file.extractedFileName}",
                                log_type="INFO",
                                stage="Output"
                            )

                            replacer = FileImageReplacer(
                                pickle_file=file.pickleOutputPath,
                                input_file=file.extractedFilePath,
                                output_dir=OUTPUT_FOLDER
                            )

                            output_path = replacer.process_file()
                            end_time = datetime.now()
                            duration = (end_time - start_time).total_seconds()

                            if output_path:
                                file.outputFilePrepration = OUTPUT_STATUS_COMPLETED
                                file.outputFilePath = output_path
                                success = True
                            else:
                                raise Exception("Output path not generated.")

                            file.outputProcessingTime = f"{duration:.2f}"
                            file.outputFileGeneratedTime = end_time

                            db.session.commit()

                            logging.info(
                                f"Completed for file Name: {file.extractedFileName} in {duration:.2f} seconds")

                        except Exception as file_error:
                            retries += 1
                            logging.error(
                                f"Attempt {retries} failed for file {file.extractedFileName}: {file_error}")
                            if retries < RETRY_COUNT:
                                time.sleep(RETRY_DELAY)
                            else:
                                end_time = datetime.now()
                                duration = (
                                    end_time - start_time).total_seconds()
                                file.outputFilePrepration = OUTPUT_STATUS_FAILED
                                file.outputFilePath = ""
                                file.outputProcessingTime = f"{duration:.2f}"
                                file.outputFileGeneratedTime = end_time

                                db.session.commit()

                                insert_file_log(
                                    file_id=file.id,
                                    description=f"Output creation failed for {file.extractedFileName}",
                                    log_type="ERROR",
                                    stage="Output"
                                )

            update_process_details(
                status="Ideal",
                process_description="Output creation has been stopped.",
                is_critical=False,
                process_name='Output Creation'
            )

        except Exception as e:
            logging.error(f"Unexpected error: {e}")
            update_process_details(
                status="Ideal",
                process_description=str(e),
                is_critical=True,
                process_name='Output Creation'
            )
            insert_file_log(
                file_id=None,
                description=f'{e}',
                log_type="ERROR",
                stage="Output"
            )
        finally:
            logging.info("Output creation process completed.")

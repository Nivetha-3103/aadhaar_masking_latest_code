import os
import logging
import shutil
import time
from datetime import datetime, timezone
from dotenv import load_dotenv
from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import func, desc
from sqlalchemy.orm import sessionmaker
from urllib.parse import quote_plus

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
env_path = os.path.join(BASE_DIR, '.env.workers')
if not os.path.exists(env_path):
    env_path = os.path.join(BASE_DIR, 'config', '.env.workers')
load_dotenv(dotenv_path=env_path)

app = Flask(__name__)
db = SQLAlchemy()

SQL_SERVER = os.getenv("SQL_SERVER")
SQL_DATABASE = os.getenv("SQL_DATABASE")
SQL_USERNAME = os.getenv("SQL_USERNAME")
SQL_PASSWORD = quote_plus(os.getenv("SQL_PASSWORD"))
SQL_DRIVER = os.getenv("SQL_DRIVER", "ODBC Driver 18 for SQL Server")
LIMIT = int(os.getenv("LIMIT", 10))

RETRY_COUNT = int(os.getenv("RETRY_COUNT", 3))
RETRY_DELAY = int(os.getenv("RETRY_DELAY", 60))

IDENTIFICATION_STATUS = os.getenv("IDENTIFICATION_STATUS").lower()
NO_OF_WORKERS = int(os.getenv("NO_OF_WORKERS", 1))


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
    workers = db.Column(db.String(500))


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
        return session.query(ProcessHealthCheck).filter_by(ProcessName='Workers').first()
    except Exception as e:
        logging.error(f"Failed to get process details: {e}")
        return None
    finally:
        session.close()


def update_process_details(status, process_description, is_critical=False):
    session = Session()
    try:
        session.query(ProcessHealthCheck).filter_by(ProcessName='Workers').update({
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


def get_yettostart_records(limit=int(LIMIT)):
    process_details = get_process_details()
    if process_details:
        return ExtractionDetail.query.filter(
            func.lower(
                ExtractionDetail.identificationStatus) == IDENTIFICATION_STATUS,
            ExtractionDetail.workers.is_(None)
        ).limit(int(process_details.GetLimits)).all()
    else:
        return ExtractionDetail.query.filter(
            func.lower(
                ExtractionDetail.identificationStatus) == IDENTIFICATION_STATUS,
            ExtractionDetail.workers.is_(None)
        ).limit(limit).all()


if __name__ == "__main__":
    with app.app_context():

        try:
            Session = sessionmaker(bind=db.engine)

            update_process_details(
                status="Running",
                process_description="Workers process has been started.",
                is_critical=False
            )

            attempt = 0

            while attempt < RETRY_COUNT:
                try:
                    records = get_yettostart_records()
                    total_records = len(records)

                    if total_records == 0:
                        logging.info("No records to process.")
                    else:
                        logging.info(
                            f"Fetched {total_records} records for {NO_OF_WORKERS} workers."
                        )

                        for idx, record in enumerate(records):
                            try:
                                session = Session()
                                db_record = session.query(
                                    ExtractionDetail).get(record.id)
                                if db_record:
                                    worker_id = (idx % NO_OF_WORKERS) + 1
                                    db_record.workers = f"Worker {worker_id}"
                                    session.commit()
                                    logging.info(
                                        f"Assigned record ID {record.id} to Worker {worker_id}"
                                    )
                            except Exception as e:
                                session.rollback()
                                logging.exception(
                                    f"Failed to update record ID {record.id}: {e}"
                                )
                            finally:
                                session.close()

                    break

                except Exception as e:
                    attempt += 1
                    logging.exception(
                        f"[Attempt {attempt}] Error during main process: {e}")
                    if attempt < RETRY_COUNT:
                        logging.info(f"Retrying in {RETRY_DELAY} seconds...")
                        time.sleep(RETRY_DELAY)
                    else:
                        logging.error(
                            "Max retry attempts reached. Worker assignment failed.")

            update_process_details(
                status="Ideal",
                process_description="Workers process completed successfully.",
                is_critical=False
            )

        except Exception as e:
            logging.exception(f"Unexpected error occurred: {e}")
            update_process_details(
                status="Ideal",
                process_description=str(e),
                is_critical=True
            )

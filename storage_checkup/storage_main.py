import os
import logging
import psutil
import platform
from datetime import datetime, timezone
from dotenv import load_dotenv
from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import func
from sqlalchemy.orm import sessionmaker
from urllib.parse import quote_plus

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
env_path = os.path.join(BASE_DIR, '.env.storage')
if not os.path.exists(env_path):
    env_path = os.path.join(BASE_DIR, 'config', '.env.storage')
load_dotenv(dotenv_path=env_path)

app = Flask(__name__)
db = SQLAlchemy()

now = datetime.now(timezone.utc)

SQL_SERVER = os.getenv("SQL_SERVER", "localhost")
SQL_DATABASE = os.getenv("SQL_DATABASE", "abhi_mask1")
SQL_USERNAME = os.getenv("SQL_USERNAME")
SQL_PASSWORD = quote_plus(os.getenv("SQL_PASSWORD", ""))
SQL_DRIVER = os.getenv("SQL_DRIVER", "ODBC Driver 18 for SQL Server")
STORAGEPATH = os.getenv("STORAGEPATH")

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
log_filename = f"health-{datetime.now(timezone.utc).strftime('%Y-%m-%d')}.log"
log_filepath = os.path.join(LOG_DIR, log_filename)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[
        logging.FileHandler(log_filepath, encoding="utf-8", mode="a"),
        logging.StreamHandler()
    ]
)

PROCESS_SEQUENCE = [
    "Download",
    "Extraction",
    "Workers",
    "Identification",
    "Middleware",
    "Output Creation",
    "Upload",
    "Health Checkup",
    "CPU Utilization",
    "Memory Utilization",
    "Zip"
]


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
    ScheduleDate = db.Column(db.String(1000))


def get_process_details():
    session = Session()
    try:
        return session.query(ProcessHealthCheck).filter_by(ProcessName='Storage').first()
    except Exception as e:
        logging.error(f"Failed to get process details: {e}")
        return None
    finally:
        session.close()


def update_process_details(status, process_description, is_critical=False):
    session = Session()
    try:
        session.query(ProcessHealthCheck).filter_by(ProcessName='Storage').update({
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


def get_cpu_memory():
    cpu = psutil.cpu_percent(interval=1)
    memory = psutil.disk_usage(STORAGEPATH).percent
    return round(cpu, 2), round(memory, 2)


def initialize_all_processes(session):
    count = session.query(ProcessHealthCheck).count()
    if count > 0:
        logging.info("Initialization skipped: table already has data.")
        return

    now = datetime.now(timezone.utc)
    server_name = platform.node()

    for stage in PROCESS_SEQUENCE:
        limit = 1000 if stage.lower() == "download" else 100
        new_record = ProcessHealthCheck(
            ProcessName=stage,
            ProcessDescription=f"Ideal for {stage}",
            Status="Ideal",
            ProcessLimits=limit,
            GetLimits=100,
            IsCritical=False,
            ServerName=server_name,
            CreatedOn=now,
            UpdatedOn=now,
            ScheduleDate="1"
        )
        session.add(new_record)
        logging.info(
            f"Initialized: {stage} (Limit={limit}, Server={server_name})")

    session.commit()


def update_or_insert_cpu_memory(session, process_name, value_percent):
    today = datetime.now(timezone.utc).date()
    now = datetime.now(timezone.utc)
    is_critical = value_percent >= 70
    description = f"{value_percent}%"

    record = session.query(ProcessHealthCheck).filter(
        func.lower(ProcessHealthCheck.ProcessName) == process_name.lower()
    ).first()

    if record:
        record.ProcessDescription = description
        record.Status = "Critical" if is_critical else "Completed"
        record.IsCritical = is_critical
        record.UpdatedOn = now
        logging.info(
            f"Updated {process_name}: {description} | Critical: {is_critical}")
    else:
        base = session.query(ProcessHealthCheck).filter(
            func.lower(ProcessHealthCheck.ProcessName) == process_name.lower()
        ).first()

        if base:
            new_record = ProcessHealthCheck(
                ProcessName=process_name,
                ProcessDescription=description,
                Status="Critical" if is_critical else "Completed",
                ProcessLimits=base.ProcessLimits,
                GetLimits=value_percent,
                IsCritical=is_critical,
                ServerName=base.ServerName,
                CreatedOn=now,
                UpdatedOn=now,
                ScheduleDate=None
            )
            session.add(new_record)
            logging.info(
                f"Inserted {process_name}: {description} | Critical: {is_critical}")


def perform_health_check():
    session = Session()
    try:
        initialize_all_processes(session)

        cpu, memory = get_cpu_memory()
        update_or_insert_cpu_memory(session, "CPU Utilization", cpu)
        update_or_insert_cpu_memory(session, "Memory Utilization", memory)

        session.commit()
    except Exception as e:
        session.rollback()
        logging.exception(f"Health check failed: {e}")
    finally:
        session.close()


if __name__ == "__main__":
    with app.app_context():
        Session = sessionmaker(bind=db.engine)
        try:
            process_details = get_process_details()
            if process_details:
                update_process_details(
                    status="Running",
                    process_description="Storage health check is Started.",
                    is_critical=False
                )
            perform_health_check()
            process_details = get_process_details()
            if process_details:
                update_process_details(
                    status="Ideal",
                    process_description="Storage health check is Ideal.",
                    is_critical=False
                )
        except Exception as e:
            logging.exception(f"Error during health check: {e}")
            process_details = get_process_details()
            if process_details:
                update_process_details(
                    status="Ideal",
                    process_description=str(e),
                    is_critical=True
                )

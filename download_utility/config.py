import os
from dotenv import load_dotenv

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
env_path = os.path.join(BASE_DIR, '.env.downloads')
if not os.path.exists(env_path):
    env_path = os.path.join(BASE_DIR, 'config', '.env.downloads')
load_dotenv(dotenv_path=env_path)

SQL_SERVER = os.getenv("SQL_SERVER")
SQL_DATABASE = os.getenv("SQL_DATABASE")
SQL_USERNAME = os.getenv("SQL_USERNAME")
SQL_PASSWORD = os.getenv("SQL_PASSWORD")
SQL_VIEW_LIMIT = os.getenv("SQL_VIEW_LIMIT", "10")
STORED_PROCEDURE_NAME = os.getenv("STORED_PROCEDURE_NAME") 

INPUT_FOLDER = os.getenv("INPUT_FOLDER")
SUCCESS_FOLDER = os.getenv("SUCCESS_FOLDER")
REJECT_FOLDER = os.getenv("REJECT_FOLDER")
BAT_FILEPATH = os.getenv("BAT_FILEPATH")
SQL_VIEW_NAME = os.getenv("SQL_VIEW_NAME")
FILE_DELETE_STATUS = os.getenv("FILE_DELETE_STATUS")
SHARED_PATH = os.getenv("SHARED_PATH")
DOWNLOAD_FOLDER = os.getenv("DOWNLOAD_FOLDER")
VALID_EXTENSIONS = os.getenv("VALID_EXTENSIONS")
FILE_MOVE_STATUS = os.getenv("FILE_MOVE_STATUS","no")
DOWNLOAD_LIMIT = os.getenv("DOWNLOAD_LIMIT")
DISABLE_OPERATION = os.getenv("DISABLE_OPERATION")

DOWNLOAD_STATUS = os.getenv("DOWNLOAD_STATUS")
DOWNLOAD_COMPLETED_STATUS = os.getenv("DOWNLOAD_COMPLETED_STATUS")
FILE_PROCESSING_STATUS = os.getenv("FILE_PROCESSING_STATUS")
DOWNLOAD_FAILED_STATUS = os.getenv("DOWNLOAD_FAILED_STATUS")

UPLOAD_DATE = os.getenv("UPLOAD_DATE")
UPLOAD_DATE_ORDER = os.getenv("UPLOAD_DATE_ORDER")
MEMORY_USAGE_THRESHOLD_PERCENT = int(os.getenv("MEMORY_USAGE_THRESHOLD_PERCENT"))
STORAGEPATH = os.getenv("STORAGEPATH")
#STORAGEPATH = os.getenv("STORAGEPATH")
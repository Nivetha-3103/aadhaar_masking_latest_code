import os
from dotenv import load_dotenv

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
env_path = os.path.join(BASE_DIR, '.env.middleware')
if not os.path.exists(env_path):
    env_path = os.path.join(BASE_DIR, 'config', '.env.middleware')
load_dotenv(dotenv_path=env_path)

SQL_SERVER = os.getenv("SQL_SERVER")
SQL_DATABASE = os.getenv("SQL_DATABASE")
SQL_USERNAME = os.getenv("SQL_USERNAME")
SQL_PASSWORD = os.getenv("SQL_PASSWORD")
GET_LIMIT = os.getenv("GET_LIMIT")
API_URL = os.getenv("API_URL")
MAX_TRY = os.getenv("MAX_TRY")
TIME_DELAY = os.getenv("TIME_DELAY")

OUTPUT_FOLDER = os.getenv("OUTPUT_FOLDER")

MASKING_STATUS = os.getenv("MASKING_STATUS").lower()
PROCESSING_STATUS = os.getenv("PROCESSING_STATUS").lower()
MASKING_COMPLETED_STATUS = os.getenv("MASKING_COMPLETED_STATUS")
MASKING_ANF_STATUS = os.getenv("MASKING_ANF_STATUS")
MASKING_FAILED_STATUS = os.getenv("MASKING_FAILED_STATUS")
OUTPUT_STATUS = os.getenv("OUTPUT_STATUS")
MEMORY_USAGE_THRESHOLD_PERCENT = int(os.getenv("MEMORY_USAGE_THRESHOLD_PERCENT"))
STORAGEPATH = os.getenv("STORAGEPATH")

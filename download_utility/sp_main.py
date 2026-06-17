import logging
import os
from datetime import datetime
from handlers.sql_server_handler import call_stored_procedure

LOG_DIR = "logs"
os.makedirs(LOG_DIR, exist_ok=True)

log_filename = f"sp-log-{datetime.now().strftime('%Y-%m-%d')}.txt"
log_filepath = os.path.join(LOG_DIR, log_filename)

for handler in logging.root.handlers[:]:
    logging.root.removeHandler(handler)

logging.basicConfig(
    level=logging.DEBUG,
    format="%(asctime)s - %(levelname)s - %(filename)s:%(lineno)d - %(message)s",
    handlers=[
        logging.FileHandler(log_filepath, encoding="utf-8", mode="a"),
        logging.StreamHandler()
    ]
)


def main():
    """Main function to fetch from SQL Server and insert into MySQL in batches."""
    try:
        logging.info("Process Started.")
        #call_stored_procedure()
    except Exception as e:
        logging.error(f"Unexpected error occurred: {e}", exc_info=True)
    finally:
        logging.info("Process Completed.")


if __name__ == "__main__":
    main()

import logging
import os
import time
from datetime import datetime
from handlers.sql_server_handler import get_today_downloaded_count, get_today_process_count, get_today_pending_count, call_stored_procedure, export_mssql_data_to_excel, get_csv_file, process_csv, update_download_status, update_failed_status, update_processing_count, get_process_details, update_process_details
from handlers.file_handler import move_files_to_processed
from handlers.bat_handler import run_batch_file
from config import SUCCESS_FOLDER, REJECT_FOLDER, BAT_FILEPATH, INPUT_FOLDER, SQL_VIEW_LIMIT, DOWNLOAD_LIMIT, MEMORY_USAGE_THRESHOLD_PERCENT, STORAGEPATH
import psutil

LOG_DIR = "logs"
os.makedirs(LOG_DIR, exist_ok=True)

log_filename = f"log-{datetime.now().strftime('%Y-%m-%d')}.txt"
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


def memory_usage():
    disk = psutil.disk_usage(STORAGEPATH)
    used_percent = disk.percent

    if used_percent >= MEMORY_USAGE_THRESHOLD_PERCENT:
        logging.info(
            f"Memory usage is high ({used_percent}%). Taking action...")
        update_process_details(
            'Ideal', f"Memory usage is high ({used_percent}%). Taking action...", 1)
        exit()
    else:
        logging.info(f"Memory usage is normal ({used_percent}%).")


def main():
    """Main function to fetch from SQL Server and insert into MySQL in batches."""
    try:
        logging.info("Starting the process...")
        start_time = time.time()

        update_process_details('Running', 'Process started', 0)

        memory_usage()

        result = get_process_details()

        current_download_limit = DOWNLOAD_LIMIT
        current_sql_view_limit = SQL_VIEW_LIMIT

        if result and len(result) >= 2:
            current_download_limit = int(result[0])
            current_sql_view_limit = int(result[1])
        else:
            logging.warning(
                "Could not retrieve dynamic limits from get_process_details. Using config defaults.")

        logging.info(
            f"Configured DOWNLOAD_LIMIT: {current_download_limit}, SQL_VIEW_LIMIT: {current_sql_view_limit}")

        processed_count_today = get_today_process_count()
        logging.info(f"Today's processed count: {processed_count_today}")

        remaining_to_process = current_download_limit - processed_count_today
        logging.info(
            f"Remaining items to process to reach limit: {remaining_to_process}")

        batch_number = 1

        while remaining_to_process > 0:
            logging.info(
                f"Processing batch {batch_number}. Remaining to process: {remaining_to_process}")

            batch_size = min(current_sql_view_limit, remaining_to_process)

            print(current_sql_view_limit, remaining_to_process)

            print("Batch size", batch_size)

            if batch_size <= 0:
                logging.info(
                    f"Calculated batch size is {batch_size}. No more items to process for this iteration.")
                break

            logging.info(f"Calculated batch size for export: {batch_size}")

            max_retries = 3

            for attempt in range(1, max_retries + 1):
                logging.info(f"Attempt {attempt} of {max_retries}")

                records_exported = export_mssql_data_to_excel(
                    batch_size, batch_number)
                if not records_exported:
                    logging.warning("No records were exported to Excel.")
                    break

                logging.info("Running batch files...")
                run_batch_file(BAT_FILEPATH)
                run_batch_file(BAT_FILEPATH.replace("run.sh", "trimfile.sh"))

                csv_file = get_csv_file(SUCCESS_FOLDER)

                if csv_file:
                    df = process_csv(csv_file)
                    if df is not None and not df.empty:
                        logging.info(
                            f"Successfully processed {len(df)} records from CSV.")
                        update_download_status(df)

                        move_files_to_processed(SUCCESS_FOLDER)
                        move_files_to_processed(REJECT_FOLDER)
                        move_files_to_processed(INPUT_FOLDER)
                    else:
                        logging.warning(
                            "No data processed from CSV or DataFrame is empty.")
                else:
                    logging.warning(
                        "No CSV file found in SUCCESS_FOLDER after batch processing.")
                    if attempt < max_retries:
                        time.sleep(3)
                        continue
                    else:
                        logging.error(
                            f"No CSV file after {max_retries} attempts. Marking batch failed.")
                        update_failed_status(batch_size, batch_number)

            batch_number += 1

            if batch_number == 8:
                exit()

            processed_count_today = get_today_process_count()
            remaining_to_process = current_download_limit - processed_count_today
            logging.info(
                f"After batch {batch_number-1}, today's processed count: {processed_count_today}. Remaining: {remaining_to_process}")

            if remaining_to_process > 0 and get_today_pending_count() == 0:
                logging.info(
                    "Remaining items to process, but no more pending records in View. Exiting batch processing loop.")
                break

        logging.info("Process completed successfully.")
        update_process_details('Ideal', 'Process Ended', 0)

    except Exception as e:
        logging.error(f"Unexpected error occurred: {e}", exc_info=True)
        update_process_details('Ideal', str(e), 1)

    finally:
        logging.info("Process finished.")
        end_time = time.time()
        logging.info(f"Total Execution Time: {end_time - start_time} seconds")
        print(f"Total Execution Time: {end_time - start_time} seconds")


if __name__ == "__main__":
    main()

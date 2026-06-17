import os
import pyodbc
import zipfile
import logging
from datetime import datetime
import time

# Configuration
DB_CONN_STRING = 'DRIVER={ODBC Driver 18 for SQL Server};SERVER=10.91.102.16,1434;DATABASE=abhi_mask;UID=ABHIMASK;PWD=Mask@3214;TrustServerCertificate=yes;'
OUTPUT_ZIP_DIR = '/data/Aadhaar/Output'
STORED_PROCEDURE_NAME = 'UpdateFilesFromExtractionDetails'
LOG_FILE = '/data/utility/zip_processing.log'
RETRY_LIMIT = 3
RETRY_DELAY = 5  # seconds between retries

# Setup logging
logging.basicConfig(filename=LOG_FILE,
                    level=logging.INFO,
                    format='%(asctime)s [%(levelname)s] %(message)s')

def zip_files(zip_name, file_paths):
    zip_path = os.path.join(OUTPUT_ZIP_DIR, zip_name)
    with zipfile.ZipFile(zip_path, 'w') as zipf:
        for file in file_paths:
            if os.path.exists(file):
                arcname = os.path.basename(file)
                zipf.write(file, arcname=arcname)
            else:
                logging.warning(f"Missing file skipped: {file}")
    return zip_path

def update_file_status(cursor, conn, file_id, status, zip_path=None):
    if zip_path:
        cursor.execute("""
            UPDATE files
            SET output_file_path = ?, processing_status = ?
            WHERE id = ?
        """, zip_path, status, file_id)
    else:
        cursor.execute("""
            UPDATE files
            SET processing_status = ?
            WHERE id = ?
        """, status, file_id)
    conn.commit()

def main():
    try:
        conn = pyodbc.connect(DB_CONN_STRING)
        cursor = conn.cursor()

        # Step 0: Run stored procedure
        try:
            logging.info("Executing stored procedure...")
            cursor.execute(f"EXEC {STORED_PROCEDURE_NAME}")
            conn.commit()
            logging.info("Stored procedure executed successfully.")
        except Exception as e:
            logging.error(f"Stored procedure execution failed: {e}")
            return

        # Step 1: Fetch files with processing_status = 'Zip'
        cursor.execute("""
            SELECT id, file_name
            FROM files
            WHERE processing_status = 'Zip'
        """)
        files_to_process = cursor.fetchall()

        for file_row in files_to_process:
            file_id = file_row.id
            file_name = file_row.file_name
            base_name = os.path.splitext(os.path.basename(file_name))[0]
            zip_file_name = f"{base_name}.zip" # _{datetime.now().strftime('%Y%m%d%H%M%S')}.zip"
            retry_count = 0
            success = False

            while retry_count < RETRY_LIMIT and not success:
                try:
                    # Step 2: Collect file paths
                    cursor.execute("""
                        SELECT 
                            ISNULL(NULLIF(LTRIM(RTRIM(outputFilePath)), ''), extractedFilePath) AS path
                        FROM extractiondetails
                        WHERE fileId = ?
                    """, file_id)
                    rows = cursor.fetchall()
                    file_paths = [row.path for row in rows if row.path]

                    if not file_paths:
                        raise Exception(f"No valid files found for file_id {file_id}")

                    # Step 3: Create ZIP
                    zip_path = zip_files(zip_file_name, file_paths)

                    # Step 4: Update file record
                    update_file_status(cursor, conn, file_id, 'Completed', zip_path)
                    logging.info(f"[SUCCESS] Zipped file_id={file_id} to {zip_path}")
                    success = True

                except Exception as e:
                    retry_count += 1
                    logging.error(f"[RETRY {retry_count}] Error processing file_id={file_id}: {e}")
                    if retry_count < RETRY_LIMIT:
                        time.sleep(RETRY_DELAY)

            if not success:
                logging.error(f"[FAILURE] Max retries reached. Marking file_id={file_id} as 'Error'")
                update_file_status(cursor, conn, file_id, 'Error')

    except Exception as e:
        logging.critical(f"Unhandled exception: {e}")

    finally:
        if 'conn' in locals():
            conn.close()
            logging.info("Database connection closed.")

if __name__ == '__main__':
    main()

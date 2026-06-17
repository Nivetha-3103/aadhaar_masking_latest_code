import pyodbc
import platform
import pandas as pd
import logging
import os
from datetime import datetime
from config import (
    SQL_SERVER, SQL_DATABASE, SQL_USERNAME, SQL_PASSWORD,
    SQL_VIEW_LIMIT, SQL_VIEW_NAME, INPUT_FOLDER, DOWNLOAD_FOLDER,
    FILE_MOVE_STATUS, SHARED_PATH, STORED_PROCEDURE_NAME,
    DOWNLOAD_COMPLETED_STATUS, DOWNLOAD_STATUS,
    FILE_PROCESSING_STATUS, DOWNLOAD_FAILED_STATUS,
    UPLOAD_DATE, UPLOAD_DATE_ORDER
)
from handlers.file_handler import move_file_if_valid
import warnings

warnings.filterwarnings("ignore", message="pandas only supports SQLAlchemy")

logging.basicConfig(level=logging.DEBUG,
                    format="%(asctime)s - %(levelname)s - %(filename)s:%(lineno)d - %(message)s")


def get_sql_server_connection():
    """Establish connection to SQL Server with authentication support."""
    try:
        if SQL_USERNAME and SQL_PASSWORD:
            conn_str = f"DRIVER={{ODBC Driver 18 for SQL Server}};SERVER={SQL_SERVER};DATABASE={SQL_DATABASE};UID={SQL_USERNAME};PWD={SQL_PASSWORD};TrustServerCertificate=yes;Encrypt=yes;"
        else:
            conn_str = f"DRIVER={{SQL Server}};SERVER={SQL_SERVER};DATABASE={SQL_DATABASE};Trusted_Connection=yes;"

        conn = pyodbc.connect(conn_str)
        logging.info("Connected to SQL Server successfully.")
        return conn
    except Exception as e:
        logging.error(f"SQL Server connection error: {e}")
        return None


def call_stored_procedure(params=None):
    """Calls a stored procedure defined in the .env file using existing connection."""

    procedure_name = STORED_PROCEDURE_NAME

    if not procedure_name:
        logging.error("Stored procedure name not found in .env")
        return

    conn = get_sql_server_connection()
    if not conn:
        return

    try:
        cursor = conn.cursor()
        logging.info(f"Executing stored procedure: {procedure_name}")

        if params:
            placeholders = ", ".join("?" for _ in params)
            cursor.execute(f"EXEC {procedure_name} {placeholders}", params)
        else:
            cursor.execute(f"EXEC {procedure_name}")

        conn.commit()
        logging.info("Stored procedure executed successfully.")

    except Exception as e:
        logging.error(f"Error executing stored procedure: {e}")
    finally:
        cursor.close()
        conn.close()


def get_today_downloaded_count():
    """Get count of documents downloaded today."""
    mssql_conn = get_sql_server_connection()
    if not mssql_conn:
        return 0

    try:
        cursor = mssql_conn.cursor()

        query = """
        SELECT COUNT(*) 
        FROM documents 
        WHERE CAST([DownloadOn] AS DATE) = CAST(GETDATE() AS DATE);
        """
        cursor.execute(query)
        result = cursor.fetchone()
        mssql_conn.close()
        return result[0] if result else 0

    except pyodbc.Error as e:
        logging.error(f"Error fetching today's download count: {e}")
        mssql_conn.close()
        return 0


def get_process_details():
    """Get 'ProcessLimits' and 'GetLimits' for the 'Download' process from the ProcessHealthCheck table."""
    mssql_conn = get_sql_server_connection()
    if not mssql_conn:
        logging.error("Failed to establish connection to SQL Server.")
        return None

    try:
        cursor = mssql_conn.cursor()
        query = """
        SELECT ProcessLimits, GetLimits
        FROM [dbo].[ProcessHealthCheck]
        WHERE LOWER(ProcessName) = LOWER('download');
        """
        cursor.execute(query)
        result = cursor.fetchone()
        return result if result else None

    except pyodbc.Error as e:
        logging.error(f"Error getting download process details: {e}")
        return None

    finally:
        mssql_conn.close()


def update_process_details(status, description, iscritical):
    """Update status, description, and server name for 'Download' process in ProcessHealthCheck table."""
    mssql_conn = get_sql_server_connection()

    try:
        cursor = mssql_conn.cursor()
        server_name = platform.node()
        query = """
        UPDATE [dbo].[ProcessHealthCheck]
        SET Status = ?, ProcessDescription = ?, ServerName = ?, IsCritical = ?, UpdatedOn = GETUTCDATE()
        WHERE LOWER(ProcessName) = LOWER('download');
        """
        cursor.execute(query, (status, description, server_name, iscritical))
        mssql_conn.commit()

    except pyodbc.Error as e:
        logging.error(f"Error updating download status: {e}")

    finally:
        mssql_conn.close()


def get_today_process_count():
    """Get count of documents downloaded today."""
    mssql_conn = get_sql_server_connection()
    if not mssql_conn:
        return 0

    try:
        cursor = mssql_conn.cursor()

        query = """
        SELECT COUNT(*) 
        FROM documents 
        WHERE (LOWER(DownloadStatus) = LOWER(?) OR LOWER(DownloadStatus) = LOWER(?))  
        AND CAST([DownloadOn] AS DATE) = CAST(GETDATE() AS DATE);
        """
        cursor.execute(
            query, (DOWNLOAD_COMPLETED_STATUS, DOWNLOAD_FAILED_STATUS))
        result = cursor.fetchone()
        mssql_conn.close()
        return result[0] if result else 0

    except pyodbc.Error as e:
        logging.error(f"Error fetching today's download count: {e}")
        mssql_conn.close()
        return 0


def get_today_pending_count():
    """Get count of documents pending in documents table today."""
    mssql_conn = get_sql_server_connection()
    if not mssql_conn:
        return 0

    try:
        cursor = mssql_conn.cursor()

        query = """
        SELECT COUNT(*)
        FROM documents
        WHERE LOWER(DownloadStatus) = LOWER(?) AND CAST([DownloadOn] AS DATE) = CAST(GETDATE() AS DATE);
        """

        cursor.execute(query, (DOWNLOAD_STATUS,))
        print(query)
        result = cursor.fetchone()
        mssql_conn.close()
        return result[0] if result else 0

    except pyodbc.Error as e:
        logging.error(f"Error fetching pending for processing count: {e}")
        mssql_conn.close()
        return 0


def fetch_sql_server_data():
    """Fetch data from SQL Server View with a configurable limit."""
    sql_conn = get_sql_server_connection()
    if not sql_conn:
        return []

    try:
        cursor = sql_conn.cursor()
        query = f"SELECT TOP {SQL_VIEW_LIMIT} * FROM {SQL_VIEW_NAME};"
        cursor.execute(query)
        rows = cursor.fetchall()
        logging.info(f"Fetched {len(rows)} records from SQL Server.")
        sql_conn.close()
        return rows
    except Exception as e:
        logging.error(f"Error fetching data from SQL Server: {e}")
        sql_conn.close()
        return []


def export_mssql_data_to_excel(batch_size, batch_number):
    """Export only DocumentIndex with NA-filled template columns."""
    mssql_conn = get_sql_server_connection()
    if not mssql_conn:
        return False

    try:
        order = UPLOAD_DATE_ORDER.strip().upper()
        print(f"UPLOAD_DATE_ORDER: {order}")
        if order not in ["ASC", "DESC"]:
            logging.error(f"Invalid UPLOAD_DATE_ORDER: {order}")
            return False

        if UPLOAD_DATE:
            print(f"UPLOAD_DATE_ORDER: {order} DATE: {UPLOAD_DATE}")
            query = f"""
                SELECT TOP {batch_size} documentindex 
                FROM documents
                WHERE DownloadStatus = ? AND CAST(UploadDate AS DATE) = CAST(? AS DATE)
                ORDER BY UploadDate {order};
            """
            params = [DOWNLOAD_STATUS, UPLOAD_DATE]
        else:
            query = f"""
                SELECT TOP {batch_size} documentindex 
                FROM documents
                WHERE DownloadStatus = ?
                ORDER BY UploadDate {order};
            """
            params = [DOWNLOAD_STATUS]

        df = pd.read_sql(query, mssql_conn, params=params)

        if df.empty:
            logging.info(f"No records found in batch {batch_number}.")
            return False

        template_columns = [
            "PolicyNumber", "Description", "ClaimNumber", "ProposalNumber",
            "CaseNumber", "DocumentType", "ARFNumber", "GlobalId",
            "EndorsementNo", "LeadID", "CERTIFICATE_NUMBER", "ProviderID",
            "DocumentIndex", "FolderName"
        ]

        export_df = pd.DataFrame(columns=template_columns)
        export_df["DocumentIndex"] = df["documentindex"]
        for col in export_df.columns:
            if col != "DocumentIndex":
                export_df[col] = "NA"

        timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        filename = f"export_batch_{batch_number}_{timestamp}.xlsx"
        file_path = os.path.join(INPUT_FOLDER, filename)

        os.makedirs(INPUT_FOLDER, exist_ok=True)
        export_df.to_excel(file_path, index=False)

        logging.info(f"Batch {batch_number}: Exported template to {file_path}")
        return True

    except Exception as e:
        logging.error(f"Error exporting batch {batch_number}: {e}")
        return False

    finally:
        if mssql_conn:
            mssql_conn.close()


def update_failed_status(batch_size, batch_number):
    """Update DownloadStatus to 'Failed' for a batch of documents."""
    mssql_conn = get_sql_server_connection()
    if not mssql_conn:
        return False

    try:
        order = UPLOAD_DATE_ORDER.strip().upper()
        print(f"UPLOAD_DATE_ORDER: {order}")
        if order not in ["ASC", "DESC"]:
            logging.error(f"Invalid UPLOAD_DATE_ORDER: {order}")
            return False

        if UPLOAD_DATE:
            print(f"UPLOAD_DATE_ORDER: {order} DATE: {UPLOAD_DATE}")
            query = f"""
                SELECT TOP {batch_size} documentindex 
                FROM documents
                WHERE DownloadStatus = ? AND CAST(UploadDate AS DATE) = CAST(? AS DATE)
                ORDER BY UploadDate {order};
            """
            params = [DOWNLOAD_STATUS, UPLOAD_DATE]
        else:
            query = f"""
                SELECT TOP {batch_size} documentindex 
                FROM documents
                WHERE DownloadStatus = ?
                ORDER BY UploadDate {order};
            """
            params = [DOWNLOAD_STATUS]

        df = pd.read_sql(query, mssql_conn, params=params)

        if df.empty:
            logging.info(f"No records found in batch {batch_number}.")
            return False

        cursor = mssql_conn.cursor()
        document_indices = df["documentindex"].tolist()

        update_query = f"""
            UPDATE documents
            SET DownloadStatus = ?
            WHERE documentindex = ?
        """

        for doc_id in document_indices:
            cursor.execute(update_query, ("Failed", doc_id))

        mssql_conn.commit()
        logging.info(
            f"Batch {batch_number}: Updated {len(document_indices)} records to 'Failed'.")
        return True

    except Exception as e:
        logging.error(f"Error updating batch {batch_number}: {e}")
        return False

    finally:
        if mssql_conn:
            mssql_conn.close()


def find_latest_csv(SUCCESS_FOLDER):
    """Find the latest CSV file with today's date in SUCCESS_FOLDER."""
    today_str = datetime.now().strftime("%Y_%m_%d")
    for file in os.listdir(SUCCESS_FOLDER):
        if file.endswith(".csv") and today_str in file:
            return os.path.join(SUCCESS_FOLDER, file)
    logging.warning(
        f"No CSV file found for today's date ({today_str}) in {SUCCESS_FOLDER}.")
    return None


def get_csv_file(folder_path):
    """Returns the latest (most recently modified) CSV file in the specified folder."""
    if not os.path.exists(folder_path):
        logging.error(f"Folder does not exist: {folder_path}")
        exit()
        return None

    csv_files = [f for f in os.listdir(folder_path) if f.endswith(".csv")]
    if not csv_files:
        logging.warning(f"No CSV files found in folder: {folder_path}")
        #exit()
        return None

    latest_file = max(csv_files, key=lambda f: os.path.getmtime(
        os.path.join(folder_path, f)))
    return os.path.join(folder_path, latest_file)


def process_csv(file_path):
    """Read and clean CSV, removing empty rows."""
    try:
        df = pd.read_csv(file_path, header=None)
        df.dropna(how="all", inplace=True)
        df.iloc[:, 12] = df.iloc[:, 12].astype(str).str.extract(r"(\d+)")
        logging.info(f"Read CSV successfully, shape: {df.shape}")
        print(df)
        return df
    except Exception as e:
        logging.error(f"Error reading CSV file: {e}")
        return None


def update_download_status(df):
    """Update DownloadStatus, move file, and insert file details into the files table in bulk."""
    mssql_conn = get_sql_server_connection()
    if not mssql_conn:
        return

    file_records = []

    try:
        cursor = mssql_conn.cursor()
        for _, row in df.iterrows():
            document_index = row.iloc[12]
            print(document_index)
            fetch_query = """
            SELECT FileName, RTRIM(FileExtension) as FileExtension, NoOfPages, documentindex, UploadDate 
            FROM documents 
            WHERE documentindex = ?;
            """
            cursor.execute(fetch_query, document_index)
            file_data = cursor.fetchone()

            if file_data:
                FileName, FileExtension, NoOfPages, documentindex, UploadDate = file_data
                file_name_with_ext = f"{document_index}_{FileName}.{FileExtension}"
                doc_index = f"{documentindex}"
                SOURCEFILE = os.path.join(DOWNLOAD_FOLDER, file_name_with_ext)
                logging.info(f"Exact file path: {SOURCEFILE}")

                update_query = """
                UPDATE documents
                SET DownloadStatus = ?, ProcessingCount = ISNULL(ProcessingCount, 0) + 1, DownloadOn = CAST(GETDATE() AS DATETIME)
                WHERE documentindex = ?;
                """
                cursor.execute(
                    update_query, (DOWNLOAD_COMPLETED_STATUS, document_index))

                if FILE_MOVE_STATUS.lower() == "yes":
                    moved_file_path = move_file_if_valid(
                        SOURCEFILE, SHARED_PATH)
                    if moved_file_path:
                        file_records.append((
                            file_name_with_ext,
                            moved_file_path,
                            NoOfPages,
                            FILE_PROCESSING_STATUS,
                            datetime.now(),
                            "Historical",
                            "Not Purged",
                            "System",
                            doc_index,
                            UploadDate
                        ))

        if file_records:
            file_records = list(dict.fromkeys(file_records))
            insert_file_record_bulk(cursor, file_records)

        mssql_conn.commit()
        logging.info(
            "Download statuses updated and files recorded successfully.")

    except pyodbc.Error as e:
        logging.error(f"MSSQL update error: {e}")
    finally:
        mssql_conn.close()


def insert_file_record_bulk(cursor, file_records):
    try:
        """
        Inserts multiple file records into the database in bulk.
        """
        insert_query = """
        INSERT INTO files (
            file_name, file_path, total_pages, processing_status,
            downloaded_on, processing_type, purged_status, uploaded_by, documentindex, uploaded_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
        """
        cursor.executemany(insert_query, file_records)
        logging.info(
            f"Inserted {len(file_records)} file records into files table.")
    except pyodbc.Error as e:
        logging.error(f"MSSQL bulk insert error: {e}")


def update_processing_count():
    """Update DownloadStatus to 'Failed' if ProcessingCount >= 3, else increase ProcessingCount by 1."""
    mssql_conn = get_sql_server_connection()
    if not mssql_conn:
        return

    try:
        cursor = mssql_conn.cursor()

        update_failed_query = """
        UPDATE documents
        SET DownloadStatus = 'Failed'
        WHERE ISNULL(ProcessingCount, 0) >= 3 AND DownloadStatus = {DOWNLOAD_STATUS};
        """
        cursor.execute(update_failed_query)
        logging.info(
            f"Marked {cursor.rowcount} documents as 'Failed' due to high ProcessingCount.")

        update_count_query = """
        UPDATE documents
        SET ProcessingCount = ISNULL(ProcessingCount, 0) + 1
        WHERE ISNULL(ProcessingCount, 0) < 3 AND DownloadStatus = {DOWNLOAD_STATUS};
        """
        cursor.execute(update_count_query)
        logging.info(
            f"Incremented ProcessingCount for {cursor.rowcount} documents.")

        mssql_conn.commit()

    except pyodbc.Error as e:
        logging.error(f"MSSQL update error: {e}")
    finally:
        mssql_conn.close()

import base64
import os
import pyodbc
from dotenv import load_dotenv
from datetime import datetime
import requests
from pytz import timezone

load_dotenv()

ENV = os.getenv("ENVIRONMENT", "UAT").upper()

NUM_THREADS = int(os.getenv("MAX_THREADS"))

DB_CONFIG = {
    "driver": os.getenv(f"{ENV}_DB_DRIVER"),
    "server": os.getenv(f"{ENV}_DB_HOST"),
    "database": os.getenv(f"{ENV}_DB_NAME"),
    "username": os.getenv(f"{ENV}_DB_USER"),
    "password": os.getenv(f"{ENV}_DB_PASSWORD")
}

UPLOAD_API_URL = os.getenv(f"{ENV}_UPLOAD_API_URL")
UPLOAD_API_USERNAME = os.getenv(f"{ENV}_UPLOAD_API_USERNAME")
UPLOAD_API_PASSWORD = os.getenv(f"{ENV}_UPLOAD_API_PASSWORD")

UPDATE_API_URL = os.getenv(f"{ENV}_UPDATE_API_URL")
UPDATE_API_USERNAME = os.getenv(f"{ENV}_UPDATE_API_USERNAME")
UPDATE_API_PASSWORD = os.getenv(f"{ENV}_UPDATE_API_PASSWORD")

DELETE_API_URL = os.getenv(f"{ENV}_DELETE_API_URL")
DELETE_API_USERNAME = os.getenv(f"{ENV}_DELETE_API_USERNAME")
DELETE_API_PASSWORD = os.getenv(f"{ENV}_DELETE_API_PASSWORD")

def get_connection():
    conn_str = (
        f"DRIVER={{{DB_CONFIG['driver']}}};"
        f"SERVER={DB_CONFIG['server']};"
        f"DATABASE={DB_CONFIG['database']};"
        f"UID={DB_CONFIG['username']};"
        f"PWD={DB_CONFIG['password']};"
        f"TrustServerCertificate=yes;"
    )
    return pyodbc.connect(conn_str)

def get_current_ist_time():
    india_tz = timezone("Asia/Kolkata")
    return datetime.now(india_tz).strftime('%Y-%m-%d %H:%M:%S')

def _rows_to_dicts(cursor, rows):
    if not rows:
        return []
    columns = [column[0] for column in cursor.description]
    return [dict(zip(columns, row)) for row in rows]

def get_document_metadata(document_index):
    """
    Fetches document metadata. If the DocumentType does not have a corresponding
    DocumentID in the master_document table, it fetches the DocumentID for 'Others' as a fallback.
    """
    try:
        conn = get_connection()
        cursor = conn.cursor()
        query = """
            SELECT TOP 1 
                d.*, 
                COALESCE(
                    md.DocumentID, 
                    (SELECT TOP 1 DocumentID FROM master_document WHERE Name = 'Others')
                ) AS DocumentID
            FROM 
                documents d
            LEFT JOIN 
                master_document md ON d.DocumentType = md.Name
            WHERE 
                d.documentindex = ?
            ORDER BY 
                d.UploadDate DESC
        """       
        cursor.execute(query, (document_index,))
        row = cursor.fetchone()
        columns = [column[0] for column in cursor.description]
        metadata = dict(zip(columns, row)) if row else None
        if metadata and 'OriginalUploadDate' in metadata and metadata['OriginalUploadDate']:
            upload_dt = metadata['OriginalUploadDate']
            if isinstance(upload_dt, datetime):
                # This format is required by the new Update API
                metadata['OriginalUploadDate'] = metadata['OriginalUploadDate'].strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]            
        cursor.close()
        conn.close()
        return metadata
    except Exception as e:
        print(f"DB Error in get_document_metadata: {e}")
        return None

def get_doc_search_param_id(description):
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT DocSearchParamId FROM master_doc_search_id WHERE Description = ?", (description,))
        result = cursor.fetchone()
        cursor.close()
        conn.close()
        return str(result[0]) if result else ""
    except Exception as e:
        print(f"DocSearchParamId Error ({description}): {e}")
        return ""

def get_pending_files():
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT documentindex, file_name, file_path, output_file_path, id, processing_status
            FROM files 
            WHERE 
                (
                    LOWER(processing_status) = 'completed' 
                )
                AND (
                    Upload_Status IS NULL 
                    OR LOWER(Upload_Status) = 'yet to start' 
                )
               AND purged_status = 'Not Purged'
            ORDER BY uploaded_at DESC
        """)
        rows = cursor.fetchall()
        columns = [column[0] for column in cursor.description]
        files = [dict(zip(columns, row)) for row in rows]
        cursor.close()
        conn.close()
        return files
    except Exception as e:
        print(f"Fetch Error: {e}")
        return []

def encode_file_to_base64(file_path):
    with open(file_path, "rb") as f:
        return base64.b64encode(f.read()).decode("utf-8")

def log_upload(file_id, log_type, description, error_code=None, error_description=None, additional_info=None, worker_no=None, failure_stage=None):
    try:
        conn = get_connection()
        cursor = conn.cursor()
        now = get_current_ist_time()
        cursor.execute("""
            INSERT INTO file_logs 
            (log_description, log_type, log_datetime, file_id, log_error_code, log_error_description, additional_information, worker_no, failure_stage)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            description, log_type, now, file_id, 
            error_code, error_description, additional_info, worker_no, failure_stage
        ))
        conn.commit()
        cursor.close()
        conn.close()
    except Exception as e:
        print(f"Log Error: {e}")

def build_data_class_params(metadata):
    params = []
    exclude_ids_permanent = {"5","6","15","20"}
    for key, value in metadata.items():
        if key in ["documentindex", "UploadDate", "FileName", "FileExtension", "ParentFolderIndex", "DocumentID"]:
            continue
        if value not in [None, ""]:
            doc_search_param_id = get_doc_search_param_id(key)
            if doc_search_param_id and doc_search_param_id not in exclude_ids_permanent:
                params.append({
                    "DocSearchParamId": doc_search_param_id,
                    "Value": str(value)
                })
    return params

def update_uploaded_status(document_index, status, reference_id=None, todid=None, p_global_id=None):
    try:
        conn = get_connection()
        cursor = conn.cursor()
        now = get_current_ist_time()

        if status == "Completed":
            cursor.execute("""
                UPDATE files 
                SET Upload_Status = ?, UploadedOn = ?, reference_id = ?, todid = ?, PGlobalID = ?
                WHERE documentindex = ?
            """, (status, now, reference_id, todid, p_global_id, document_index))
        else:
            cursor.execute("""
                UPDATE files 
                SET Upload_Status = ?, UploadedOn = ?
                WHERE documentindex = ?
            """, (status, now, document_index))

        conn.commit()
        cursor.close()
        conn.close()
    except Exception as e:
        print(f"Upload Status Update Error: {e}")

def update_delete_status(document_index, status):
    """Updates DeleteStatus in both files and all related extractionDetails records."""
    try:
        conn = get_connection()
        cursor = conn.cursor()
        timestamp = get_current_ist_time()
        
        # Update files table
        cursor.execute("""
            UPDATE files 
            SET DeleteStatus = ?, DeletedTimestamp = ?
            WHERE documentindex = ?
        """, (status, timestamp, document_index))
        print(f"Updated files.DeleteStatus for doc_index {document_index}. Rows: {cursor.rowcount}")

        # Update extractionDetails table for all associated parts
        cursor.execute("""
            UPDATE extractionDetails
            SET deleteStatus = ?, deleteOn = ?
            WHERE fileId IN (SELECT id FROM files WHERE documentindex = ?)
        """, (status, timestamp, document_index))
        print(f"Updated extractionDetails.deleteStatus for doc_index {document_index}. Rows: {cursor.rowcount}")

        conn.commit()
        cursor.close()
        conn.close()
    except Exception as e:
        print(f"Combined Delete Status Update Error: {e}")

def update_purged_status(document_index, status):
    """Updates purged_status in both files and all related extractionDetails records."""
    try:
        conn = get_connection()
        cursor = conn.cursor()
        now = get_current_ist_time()
        
        # Update files table
        cursor.execute("""
            UPDATE files 
            SET purged_status = ?,
                purged_on = ?
            WHERE documentindex = ?
        """, (status, now, document_index))
        print(f"Updated files.purged_status for doc_index {document_index}. Rows: {cursor.rowcount}")

        # Update extractionDetails table for all associated parts
        cursor.execute("""
            UPDATE extractionDetails
            SET purgedStatus = ?, purgedOn = ?
            WHERE fileId IN (SELECT id FROM files WHERE documentindex = ?)
        """, (status, now, document_index))
        print(f"Updated extractionDetails.purgedStatus for doc_index {document_index}. Rows: {cursor.rowcount}")

        conn.commit()
        cursor.close()
        conn.close()
    except Exception as e:
        print(f"Combined Purged Status Update Error: {e}")

def _delete_single_local_file(file_id_for_log, local_file_path, file_description_for_log, original_file_name_for_log):
    """Helper to delete one local file and log the action."""
    if local_file_path and os.path.exists(local_file_path):
        try:
            # os.remove(local_file_path) # Uncomment to enable actual deletion
            log_upload(file_id_for_log, "INFO", f"{file_description_for_log} deleted from disk at {local_file_path}", failure_stage="Delete Local File")
            print(f"{original_file_name_for_log}: {file_description_for_log} at path '{local_file_path}' has been deleted (simulation).")
        except Exception as e:
            log_upload(file_id_for_log, "ERROR", f"Error deleting {file_description_for_log} at {local_file_path}: {str(e)}", failure_stage="Delete Local File")
            print(f"{original_file_name_for_log}: Error deleting {file_description_for_log} - {str(e)}")
            raise 
    elif local_file_path:
        log_upload(file_id_for_log, "ERROR", f"{file_description_for_log} already missing at {local_file_path} during deletion attempt.", failure_stage="Delete Local File")
        print(f"{original_file_name_for_log}: {file_description_for_log} missing during deletion attempt.")

def delete_all_related_local_files(file_info):
    """
    Deletes all local files associated with a record from the 'files' table.
    This includes the paths from the 'files' table itself and all related
    paths from the 'extractionDetails' table.
    """
    file_id = file_info['id']
    file_name = file_info['file_name']
    context = f"FileID: {file_id}, Name: {file_name}"
    print(f"Initiating comprehensive deletion for {context}")

    try:
        # 1. Fetch all related paths from extractionDetails
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT extractedFilePath, outputFilePath, binaryFilePath, 
                   pickleInputPath, pickleOutputPath 
            FROM extractionDetails 
            WHERE fileId = ?
        """, (file_id,))
        rows = cursor.fetchall()
        ed_paths_list = _rows_to_dicts(cursor, rows)
        cursor.close()
        conn.close()

        # 2. Delete paths from the main 'files' table record
        _delete_single_local_file(file_id, file_info['file_path'], "files table source file_path", file_name)
        _delete_single_local_file(file_id, file_info['output_file_path'], "files table output_file_path", file_name)
        
        # 3. Iterate and delete all paths from related 'extractionDetails' records
        if ed_paths_list:
            print(f"Found {len(ed_paths_list)} related extractionDetails records to purge paths from.")
            for i, ed_paths in enumerate(ed_paths_list):
                print(f"  Purging paths for extractionDetails record {i+1}...")
                _delete_single_local_file(file_id, ed_paths['binaryFilePath'], "extractionDetails binary file", file_name)
                _delete_single_local_file(file_id, ed_paths['extractedFilePath'], "extractionDetails extracted source file", file_name)
                _delete_single_local_file(file_id, ed_paths['outputFilePath'], "extractionDetails processed output (masked) file", file_name)
                _delete_single_local_file(file_id, ed_paths['pickleInputPath'], "extractionDetails pickle input file", file_name)
                _delete_single_local_file(file_id, ed_paths['pickleOutputPath'], "extractionDetails pickle output file", file_name)
        else:
            print("No related extractionDetails records found to purge paths from.")

        print(f"Completed deletion attempt for {context}")

    except Exception as e:
        log_upload(file_id, "ERROR", f"Failed during comprehensive deletion process for {context}", additional_info=str(e), failure_stage="Comprehensive Delete")
        print(f"Error during comprehensive deletion for {context}: {e}")
        raise # Re-raise the exception to be caught by the calling block

# --- NEW FUNCTION TO CALL UPDATE API ---
def call_update_api(file_id, ndocument_index, original_upload_date):
    """Calls the OmniDocs Date Update API after a successful upload."""
    if not UPDATE_API_URL:
        print("Update API URL is not configured. Skipping date update.")
        log_upload(file_id, "ERROR", "UPDATE_API_URL not configured, skipping date update.", failure_stage="Update")
        return

    print(f"Preparing to call Date Update API for document index: {ndocument_index}")
    
    payload = {
        "DocumentIndex": str(ndocument_index),
        "OriginalUploadDate": original_upload_date
    }
    
    try:
        response = requests.post(
            UPDATE_API_URL,
            json=payload,
            headers={"Content-Type": "application/json", "Username": UPDATE_API_USERNAME, "Password": UPDATE_API_PASSWORD}
        )

        if response.status_code == 200:
            log_upload(file_id, "INFO", f"Date Update API call successful for doc_index {ndocument_index}", additional_info=response.text, failure_stage="Update")
            print(f"Successfully called Date Update API for doc_index {ndocument_index}. Response: {response.text}")
        else:
            log_upload(file_id, "ERROR", f"Date Update API call failed for doc_index {ndocument_index}", str(response.status_code), response.text, failure_stage="Update")
            print(f"Error calling Date Update API for doc_index {ndocument_index}. Status: {response.status_code}, Response: {response.text}")

    except Exception as e:
        log_upload(file_id, "ERROR", "Exception during Date Update API call", additional_info=str(e), failure_stage="Update")
        print(f"An exception occurred during the Date Update API call for doc_index {ndocument_index}: {e}")



# --- MODIFIED main() FUNCTION ---
def main(thread_id):
    print(f"Thread-{thread_id} starting")
    print("Inside main func...................")
    files = get_pending_files()
    if not files:
        print("No pending files to upload.")
        return

    # This now correctly iterates through the list of file dictionaries.
    for file_info in files:
        document_index = file_info['documentindex']
        file_name = file_info['file_name']
        file_id = file_info['id']
        file_path = file_info['file_path']
        output_file_path = file_info['output_file_path']
        print("Inside main func for file condition...................")

        if not os.path.exists(output_file_path): # Check the output file path which is uploaded
            log_upload(file_id, "ERROR", f"Output file path does not exist: {output_file_path}", failure_stage="Upload")
            continue

        if file_name.lower().endswith('.msg'):
            file_name = file_name[:-4] + '.zip'
            print(f"File Extension changed .zip for: {file_name}")

        metadata = get_document_metadata(document_index)
        if not metadata:
            log_upload(file_id, "ERROR", "No metadata found", failure_stage="Upload")
            print("Inside main func not metadata ERROR, No metadata found,...................")
            continue

        file_base64 = encode_file_to_base64(output_file_path)
        reference_id = "1234567890123456"
        todid = "1234567890123456"
        data_class_params = build_data_class_params(metadata)
        p_global_id = metadata.get("GlobalID")
        print(reference_id, todid, p_global_id,'Inside main func all the get document metadata') 

        payload = { 
            "Metadata": { 
                "Sender": { 
                    "LogicalID": "AADHARMASKING", 
                    "TaskID": "MASKING", 
                    "ReferenceID": reference_id, 
                    "CreationDateTime": metadata.get("UploadDate").strftime("%d/%m/%Y %H:%M:%S") if metadata.get("UploadDate") else "", 
                    "TODID": todid 
                } 
            }, 
            "UploadRequest": [{ 
                "CategoryID": "1015", 
                "DocumentID": str(metadata.get("DocumentID", "")), 
                "ReferenceID": "", 
                "SharedPath": "", 
                "FileName": file_name, 
                "ByteArray": file_base64, 
                "Description": str(metadata.get("Description", "")), 
                "DataClassParam": data_class_params 
            }], 
            "SourceSystemName": str(metadata.get("SourceSystem", "")),
            "Identifier": "ByteArray" 
        }

        try:
            response = requests.post(
                UPLOAD_API_URL, json=payload,
                headers={ "Content-Type": "application/json", "Username": UPLOAD_API_USERNAME, "Password": UPLOAD_API_PASSWORD }
            )
            
            upload_status = ""
            if response.status_code == 200:
                upload_response = response.json()
                upload_data = upload_response.get("UploadResponse", [])[0] if "UploadResponse" in upload_response else {}
                global_id = upload_data.get("GlobalId")
                document_id = upload_data.get("DocumentId")
                ndocument_index = upload_data.get("DocumentIndex")
                image_index = upload_data.get("ImageIndex")
                upload_status = upload_data.get("Status")
                upload_err = upload_data.get("Error")
                print(response.text)
                log_upload(file_id, "INFO", "Uploaded to OmniDocs successfully", additional_info=response.text, failure_stage="Upload")
                if upload_status != "FAILURE":
                    log_upload(file_id, "INFO", "Uploaded successfully", failure_stage="Upload")
                    update_uploaded_status(document_index, "Completed", reference_id, todid, p_global_id)
                else:
                    log_upload(file_id, "ERROR", "Upload Failed", failure_stage="Upload")
                    update_uploaded_status(document_index, "Failed", reference_id, todid, p_global_id)

                if upload_status != "FAILURE":
                    print("Inside main func if upload status is for updating response in files table...................")
                    try:
                        conn = get_connection()
                        cursor = conn.cursor()
                        cursor.execute("""
                            UPDATE files
                            SET GlobalID = ?, documentID = ?, Ndocumentindex = ?, imageIndex = ?
                            WHERE documentindex = ?
                        """, (global_id, document_id, ndocument_index, image_index, document_index))
                        conn.commit()
                        cursor.close()
                        conn.close()
                    except Exception as e:
                        print(f"Upload Response Column Update Error: {e}")

                    # ---  DATE UPDATE API CALL ---
                    original_upload_date = metadata.get("OriginalUploadDate")
                    if original_upload_date:
                        print("Attempting to call the Date Update API...")
                        call_update_api(file_id, ndocument_index, original_upload_date)

                        if metadata.get("ParentFolderIndex"):
                            try:
                                print("Inside main func for delete before hitting api...................")
                                delete_payload = { "DocumentIndex": str(document_index), "ParentFolderIndex": str(metadata["ParentFolderIndex"]), "ReferenceFlag": "N" }
                                delete_response = requests.post(
                                    DELETE_API_URL, json=delete_payload,
                                    headers={ "Content-Type": "application/json", "userName": DELETE_API_USERNAME, "password": DELETE_API_PASSWORD }
                                )
                                if delete_response.status_code == 200:
                                    log_upload(file_id, "INFO", f"Deleted from OmniDocs", additional_info=delete_response.text, failure_stage="Delete")
                                    update_delete_status(document_index, "Completed")
                                    print('upload_delete status in main func if success......................')

                                    try:
                                        # --- USE NEW COMPREHENSIVE DELETE FUNCTION ---
                                        delete_all_related_local_files(file_info)
                                        update_purged_status(document_index, "Purged") # Set status to Completed
                                    except Exception as e:
                                        log_upload(file_id, "ERROR", "Exception while deleting local file(s)", additional_info=str(e), failure_stage="Delete Local File")
                                        print(f"{file_name}: Exception during local file deletion - {str(e)}")
                                        update_purged_status(document_index, "Failed")
                                else:
                                    log_upload(file_id, "ERROR", "Delete API failed", str(delete_response.status_code), "Delete Failed", delete_response.text, failure_stage="Delete")
                                    update_delete_status(document_index, "Failed")
                                    print("Inside main func if delete api success status is not 200...................")
                            except Exception as e:
                                log_upload(file_id, "ERROR", "Exception during Delete API", additional_info=str(e), failure_stage="Delete")
                                update_delete_status(document_index, "Failed")
                                print("Inside main func final exception for delete API...................")
                        else:
                            log_upload(file_id, "ERROR", "ParentFolderIndex missing, skipping delete", failure_stage="Delete")
                            print("Inside main func final else for delete api...................")
                    else:
                        log_upload(file_id, "ERROR", "OriginalUploadDate not found, skipping Date Update API call.", failure_stage="Update")
                        print(f"Skipping Date Update API for doc_index {document_index} as OriginalUploadDate is missing.")
                else:
                    log_upload(file_id, "ERROR", f"HTTP {response.status_code}", str(response.status_code), "Upload Failed", upload_err, failure_stage="Upload")
                    update_uploaded_status(document_index, "Failed")
                    print("Inside main func final else for if upload_status not Failure upload api...................")
            else:
                log_upload(file_id, "ERROR", f"HTTP {response.status_code}", str(response.status_code), "Upload Failed", response.text, failure_stage="Upload")
                update_uploaded_status(document_index, "Failed")
                print("Inside main func final else for upload api...................")
        except Exception as e:
            log_upload(file_id, "ERROR", "Exception during upload", additional_info=str(e), failure_stage="Upload")
            update_uploaded_status(document_index, "Failed")
            print(f"Inside main func final exception................... Error: {e}")
    print(f"Thread-{thread_id} finished")

if __name__ == "__main__":
    main(1)
    print("All threads completed.")
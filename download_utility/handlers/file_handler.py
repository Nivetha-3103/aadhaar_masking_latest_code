import os
import shutil
import logging
import zipfile
import extract_msg
import re
from config import VALID_EXTENSIONS
from datetime import datetime

if isinstance(VALID_EXTENSIONS, str):
    valid_extensions = {ext.lower().strip() for ext in VALID_EXTENSIONS.split(",")}
elif isinstance(VALID_EXTENSIONS, (list, set)):
    valid_extensions = {ext.lower().strip() for ext in VALID_EXTENSIONS}
else:
    raise ValueError("VALID_EXTENSIONS must be a string or a list")

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")

def move_files_to_processed(folder_path):
    """Moves all files and folders into processed_files directory with rename if exists."""
    logging.info(f"Processing folder: {folder_path}")

    if not folder_path or not os.path.exists(folder_path):
        logging.error(f"Invalid or non-existent folder path: {folder_path}")
        return

    processed_folder = os.path.join(folder_path, "processed_files")

    try:
        os.makedirs(processed_folder, exist_ok=True)

        for item in os.listdir(folder_path):
            item_path = os.path.join(folder_path, item)

            if item == "processed_files":
                continue

            destination_path = os.path.join(processed_folder, item)
            if os.path.exists(destination_path):
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                base, ext = os.path.splitext(item)
                new_name = f"{base}_{timestamp}{ext}"
                destination_path = os.path.join(processed_folder, new_name)
                logging.info(f"File already exists. Renaming to: {new_name}")

            try:
                shutil.move(item_path, destination_path)
                logging.info(f"Moved: {item_path} ➝ {destination_path}")
            except Exception as e:
                logging.error(f"Failed to move {item_path}: {e}")

    except Exception as e:
        logging.error(f"Error processing folder {folder_path}: {e}")
        
def sanitize_filename(filename):
    """Sanitizes filenames to avoid invalid characters."""
    if filename:
        filename = filename.replace("\x00", "")
        filename = re.sub(r'[<>:"/\\|?*]', "_", filename)
        return filename.strip()
    return "attachment.bin"

def move_files_to_sharedfolder(DOWNLOADED_PATH, SHARED_FOLDER, DELETE_STATUS):
    """Processes files from the downloaded path."""
    if not os.path.exists(DOWNLOADED_PATH):
        logging.warning(f"Downloaded path does not exist or is empty.")
        return
    
    for file in os.listdir(DOWNLOADED_PATH):
        FILE_PATH = os.path.join(DOWNLOADED_PATH, file)
        updated_file_path = ""

        try:
            if file.lower().endswith(".pdf"):
                destination_path = os.path.join(SHARED_FOLDER, file)
                shutil.copy(FILE_PATH, destination_path)
                updated_file_path = destination_path
                logging.info(f"Moved PDF: {destination_path}")

            elif file.lower().endswith(".msg"):
                extract_pdfs_from_msg(FILE_PATH, SHARED_FOLDER)

            elif file.lower().endswith(".zip"):
                extract_pdfs_from_zip(FILE_PATH, SHARED_FOLDER)

            logging.info(f"Updated file path: {updated_file_path}")

            if DELETE_STATUS == "yes":
                os.remove(FILE_PATH)
                logging.info(f"Deleted: {FILE_PATH}")

        except Exception as e:
            logging.error(f"Error processing file {FILE_PATH}: {e}")

def extract_pdfs_from_msg(MSG_FILE, SHARED_FOLDER):
    """Extracts PDF attachments from .msg files."""
    try:
        msg = extract_msg.Message(MSG_FILE)
        for attachment in msg.attachments:
            clean_filename = sanitize_filename(attachment.longFilename)
            attachment_path = os.path.join(SHARED_FOLDER, clean_filename)

            if clean_filename.lower().endswith(".pdf"):
                with open(attachment_path, "wb") as f:
                    f.write(attachment.data)
                logging.info(f"Extracted PDF from MSG: {attachment_path}")
    except Exception as e:
        logging.error(f"Error processing .msg file {MSG_FILE}: {e}")

def extract_pdfs_from_zip(ZIP_FILE, SHARED_FOLDER):
    """Extracts PDF files from ZIP archives."""
    try:
        with zipfile.ZipFile(ZIP_FILE, 'r') as zip_ref:
            zip_ref.extractall(SHARED_FOLDER)

            for extracted_file in os.listdir(SHARED_FOLDER):
                extracted_file_path = os.path.join(SHARED_FOLDER, extracted_file)
                if extracted_file.lower().endswith(".pdf"):
                    logging.info(f"Extracted PDF from ZIP: {extracted_file_path}")
                else:
                    os.remove(extracted_file_path)

    except Exception as e:
        logging.error(f"Error extracting ZIP {ZIP_FILE}: {e}")
        
def is_valid_file(file_name):
    """Check if the file has a valid extension."""
    if '.' not in file_name:
        return False
    ext = file_name.rsplit('.', 1)[-1].lower()
    return ext in valid_extensions

def move_file_if_valid(FILE_PATH, SHARED_FOLDER):
    """
    Moves the file to a date-specific folder inside SHARED_FOLDER if it has a valid extension.
    Returns the new file path if successful, else returns None.
    """
    if not os.path.isfile(FILE_PATH):
        logging.error(f"Not a valid file: {FILE_PATH}123")
        return None

    if not is_valid_file(FILE_PATH):
        logging.warning(f"Skipped (invalid extension): {FILE_PATH}")
        return None

    try:
        # Generate today's date folder (YYYY-MM-DD)
        current_date_folder = datetime.now().strftime("%Y-%m-%d")
        destination_folder = os.path.join(SHARED_FOLDER, current_date_folder)
        os.makedirs(destination_folder, exist_ok=True)  # Create if not exists

        # Define new file path
        destination_path = os.path.join(destination_folder, os.path.basename(FILE_PATH))

        # Move the file
        shutil.move(FILE_PATH, destination_path)
        logging.info(f"Moved: {FILE_PATH} ➝ {destination_path}")
        return destination_path  # Return the new file path

    except Exception as e:
        logging.error(f"Failed to move {FILE_PATH}: {e}")
        return None

def move_files_to_sharedpath(DOWNLOADED_PATH, SHARED_FOLDER):
    """
    Copies each valid file from DOWNLOADED_PATH to SHARED_FOLDER.
    Invalid files are skipped with a warning.
    """
    if not os.path.isdir(DOWNLOADED_PATH):
        logging.error(f"Source is not a valid folder: {DOWNLOADED_PATH}")
        return

    files = [f for f in os.listdir(DOWNLOADED_PATH)
             if os.path.isfile(os.path.join(DOWNLOADED_PATH, f))]

    if not files:
        logging.warning(f"No files found in: {DOWNLOADED_PATH}")
        return

    os.makedirs(SHARED_FOLDER, exist_ok=True)

    for file_name in files:
        src_path = os.path.join(DOWNLOADED_PATH, file_name)

        if is_valid_file(file_name):
            try:
                dest_path = os.path.join(SHARED_FOLDER, file_name)
                shutil.copy2(src_path, dest_path)
                logging.info(f"Copied: {src_path} ➝ {dest_path}")
            except Exception as e:
                logging.error(f"Failed to copy {src_path}: {e}")
        else:
            logging.warning(f"Skipped invalid file: {file_name}")

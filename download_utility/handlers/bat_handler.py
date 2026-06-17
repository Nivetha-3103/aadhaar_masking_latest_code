import os
import subprocess
import logging
import traceback

logging.basicConfig(level=logging.DEBUG, format="%(asctime)s - %(levelname)s - %(filename)s:%(lineno)d - %(message)s")

def run_batch_file(BAT_FILEPATH):
    """Runs the specified batch file."""
    try:
        print(os.path.exists(BAT_FILEPATH))
        if BAT_FILEPATH and os.path.exists(BAT_FILEPATH):
            logging.info(f"Running batch file: {BAT_FILEPATH}")
            #subprocess.run(BAT_FILEPATH, shell=True, check=True)
            working_dir = os.path.dirname(os.path.abspath(BAT_FILEPATH))
            print(working_dir)
            result = subprocess.run(['bash', BAT_FILEPATH], cwd=working_dir, capture_output=True, text=True, check=True)
            with open("utilitylog.log","w") as out_file:
                out_file.write("STDOUT:\n")
                out_file.write(result.stdout)
                out_file.write("\nSTDERR:\n")
                out_file.write(result.stderr)
            # subprocess.run(['bash', BAT_FILEPATH], check=True)
        else:
            logging.warning("Batch file path is invalid or does not exist.")
            exit(1)
    except subprocess.CalledProcessError as e:
        logging.error(f"Failed to run the batch file: {e}")
        logging.error(f"Return code: {e.returncode}")
        logging.error(f"Command output: {e.output if hasattr(e, 'output') else 'N/A'}")
        exit(1)
    except Exception as ex:
        logging.error(f"An unexpected error occurred: {ex}")
        logging.error(traceback.format_exc())
        exit(1)

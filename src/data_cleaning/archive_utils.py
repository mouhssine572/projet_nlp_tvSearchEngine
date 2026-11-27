import logging
import os
import zipfile

logger = logging.getLogger(__name__)


def unzip_all_folder(folder_path):
    """
    This function extracts the zipped files in the folder located at folder_path. It is used to decompress the srt files
    compressed in each series folder.
    The function unzip_all_folder returns a list of files that could not be unzipped.
    """
    bad_zip_files = []
    for root, _dirs, files in os.walk(folder_path):
        for file in files:
            if file.endswith(".zip"):
                zip_path = os.path.join(root, file)
                try:
                    with zipfile.ZipFile(zip_path, "r") as zip_ref:
                        zip_ref.extractall(root)
                except zipfile.BadZipFile:  # Sometimes extraction fails due to file encoding issues
                    logger.warning("%s is not a valid zip file. Ignored.", zip_path)
                    bad_zip_files.append(file)
    return bad_zip_files


def delete_txt_files(folder_path):
    """
    This function deletes all text files (.txt, .text) in the specified folder and its subfolders.
    """
    for root, _dirs, files in os.walk(folder_path):
        for file in files:
            if file.endswith((".txt", ".text")):  # Use a tuple for multiple extensions
                file_path = os.path.join(root, file)  # Construct the full file path
                os.remove(file_path)  # Delete the file
                logger.info("The file %s has been deleted.", file_path)

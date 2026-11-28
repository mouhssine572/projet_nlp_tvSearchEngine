"""Décompression des archives de sous-titres."""

import logging
import os
import zipfile

from src.utile import StrPath

logger = logging.getLogger(__name__)


def unzip_all_folder(folder_path: StrPath) -> list[str]:
    """
    Extrait toutes les archives .zip trouvées dans folder_path et ses sous-dossiers (une archive par
    série contient ses fichiers .srt). Renvoie la liste des archives qui n'ont pas pu être décompressées.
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


def delete_txt_files(folder_path: StrPath) -> None:
    """Supprime tous les fichiers texte (.txt, .text) de folder_path et de ses sous-dossiers."""
    for root, _dirs, files in os.walk(folder_path):
        for file in files:
            if file.endswith((".txt", ".text")):
                file_path = os.path.join(root, file)
                os.remove(file_path)
                logger.info("The file %s has been deleted.", file_path)

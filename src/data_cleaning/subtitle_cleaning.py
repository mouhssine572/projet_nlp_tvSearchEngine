"""Nettoyage des fichiers .srt et regroupement des sous-titres par série et par langue."""

import logging
import os
import re

import pysrt

from src.data_cleaning.encoding_utils import detect_encoding
from src.data_cleaning.language_detection import detect_text_language
from src.utile import StrPath

logger = logging.getLogger(__name__)

# Fichiers créés dans le dossier de chaque série, par code de langue
GROUPED_FILES = {"fr": "subtitles_fr.txt", "en": "subtitles_en.txt"}


def clean_text(text: str) -> str:
    """
    Met le texte en minuscules et retire les balises HTML, les parenthèses, les caractères non
    alphabétiques (les lettres accentuées et les apostrophes sont gardées) et les espaces en trop.
    """
    text = text.lower()
    text = re.sub(r"<.*?>", "", text)  # Remove HTML tags
    text = re.sub(r"[()]", "", text)  # Remove parentheses
    # Keep letters, spaces, apostrophes, and accented letters
    text = re.sub(r"[^a-zA-Z\s'éèêëàâäîïôöùûüçœæ]", "", text)
    text = re.sub(r"\s+", " ", text).strip()  # Remove multiple spaces
    return text


def clean_subtitles(file_path: StrPath) -> str:
    """Charge le fichier .srt, nettoie chaque sous-titre avec clean_text et les renvoie en une seule chaîne."""
    subs = pysrt.open(file_path, encoding=detect_encoding(file_path))
    return " ".join(clean_text(sub.text) for sub in subs)


def create_subtitles_file(folder_path: StrPath, file_name: str, content: str) -> str:
    """Écrit content dans folder_path/file_name en UTF-8 (le dossier est créé si besoin) et renvoie son chemin."""
    os.makedirs(folder_path, exist_ok=True)
    file_path = os.path.join(folder_path, file_name)
    with open(file_path, "w", encoding="utf-8") as file:
        file.write(content)
    logger.info("File successfully created: %s", file_path)
    return file_path


def group_subtitles_by_series(folder_path: StrPath) -> int:
    """
    Pour chaque dossier de série de folder_path, nettoie chaque fichier .srt et les regroupe par langue
    dans subtitles_fr.txt et subtitles_en.txt. Les fichiers illisibles ou dans une autre langue sont ignorés.
    Renvoie le nombre de fichiers ignorés.
    """
    ignored_files = 0

    for series_folder in os.listdir(folder_path):
        series_path = os.path.join(folder_path, series_folder)
        if not os.path.isdir(series_path):
            continue

        logger.info("Processing series: %s", series_folder)
        corpus: dict[str, list[str]] = {lang: [] for lang in GROUPED_FILES}

        for filename in os.listdir(series_path):
            file_path = os.path.join(series_path, filename)
            if not (os.path.isfile(file_path) and filename.endswith(".srt")):
                continue

            logger.debug("Processing file: %s", filename)
            try:
                cleaned_content = clean_subtitles(file_path)
                language, _ = detect_text_language(cleaned_content)
            except (OSError, UnicodeError, ValueError) as e:
                logger.warning("Error processing file %s: %s", filename, e)
                ignored_files += 1
                continue

            if language in corpus:
                corpus[language].append(cleaned_content)
            else:
                logger.warning("File %s ignored: unsupported language %r", filename, language)
                ignored_files += 1

        for lang, texts in corpus.items():
            if texts:
                create_subtitles_file(series_path, GROUPED_FILES[lang], "\n\n".join(texts))

    logger.info("Subtitles have been grouped for each series. %d file(s) were ignored.", ignored_files)
    return ignored_files

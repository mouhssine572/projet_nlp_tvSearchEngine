"""Création de la table 'series' et insertion des sous-titres regroupés par subtitle_cleaning."""

import logging
import os

from src import utile
from src.data_cleaning.encoding_utils import detect_encoding
from src.data_cleaning.subtitle_cleaning import GROUPED_FILES
from src.utile import StrPath

logger = logging.getLogger(__name__)

CREATE_SERIES_TABLE = """
CREATE TABLE IF NOT EXISTS series (
    serie_id INTEGER PRIMARY KEY AUTOINCREMENT,  -- identifiant de la série
    serie_nom TEXT NOT NULL,                     -- nom de la série (nom de son dossier)
    serie_sub_fr TEXT,                           -- sous-titres en français
    serie_sub_en TEXT,                           -- sous-titres en anglais
    serie_kw_fr TEXT,                            -- mots-clés TF-IDF en français
    serie_kw_en TEXT                             -- mots-clés TF-IDF en anglais
);
"""


def create_database(db_path: StrPath) -> None:
    """Crée la table 'series' dans la base SQLite si elle n'existe pas."""
    conn = utile.connect_to_database(db_path)
    try:
        conn.execute(CREATE_SERIES_TABLE)
        conn.commit()
    finally:
        conn.close()


def read_text_file(file_path: StrPath) -> str | None:
    """Contenu du fichier (avec son encodage détecté), ou None s'il n'existe pas."""
    if not os.path.isfile(file_path):
        return None
    with open(file_path, encoding=detect_encoding(file_path)) as f:
        return f.read()


def insert_into_database(db_path: StrPath, subtitles_path: StrPath) -> list[str]:
    """
    Insère une ligne par dossier de série de subtitles_path, remplie avec ses fichiers subtitles_fr.txt
    et subtitles_en.txt (NULL si un fichier est absent). Renvoie les noms des séries insérées.
    """
    series_list = []
    conn = utile.connect_to_database(db_path)
    try:
        for series in sorted(os.listdir(subtitles_path)):
            series_path = os.path.join(subtitles_path, series)
            if not os.path.isdir(series_path):
                continue

            logger.info("Inserting series: %s", series)
            content_fr = read_text_file(os.path.join(series_path, GROUPED_FILES["fr"]))
            content_en = read_text_file(os.path.join(series_path, GROUPED_FILES["en"]))
            conn.execute(
                "INSERT INTO series (serie_nom, serie_sub_fr, serie_sub_en) VALUES (?, ?, ?);",
                (series, content_fr, content_en),
            )
            series_list.append(series)
        conn.commit()
    finally:
        conn.close()

    logger.info("%d series have been inserted.", len(series_list))
    return series_list

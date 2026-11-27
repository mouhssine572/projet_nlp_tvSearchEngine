import logging
import os
import sqlite3

from encoding_utils import detect_encoding

logger = logging.getLogger(__name__)


def create_database(db_path):
    """
    Creates the 'series' table (serie_id, serie_name, serie_sub_fr, serie_sub_en) in the SQLite
    database located at db_path, if it does not already exist.
    """
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    cur.execute("""
    CREATE TABLE IF NOT EXISTS series (
        serie_id INTEGER PRIMARY KEY AUTOINCREMENT,                     -- ID for each series
        serie_name TEXT NOT NULL,                                       -- Name of the series
        serie_sub_fr TEXT,                                              -- Corpus of subtitles in French
        serie_sub_en TEXT                                               -- Corpus of subtitles in English
    );
    """)

    conn.close()


def insert_into_database(db_path, subtitles_path):
    """
    Inserts one row per series folder found in subtitles_path, filled with the content of its
    grouped French (*fr.txt) and English (*en.txt) subtitle files.
    """
    # Connect to the database
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    series_list = []  # Store the names of the series for future reference

    # Traverse the subdirectories
    for series in os.listdir(subtitles_path):
        series_path = os.path.join(subtitles_path, series)

        if os.path.isdir(series_path):  # Check if it's a subdirectory
            # Traverse the files in the subdirectory
            for subtitle_file in os.listdir(series_path):
                subtitle_file_path = os.path.join(series_path, subtitle_file)

                # Check if it's a text file
                if os.path.isfile(subtitle_file_path) and subtitle_file.endswith("fr.txt"):
                    logger.info("Processing file: %s", subtitle_file)
                    file_encoding = detect_encoding(subtitle_file_path)
                    with open(subtitle_file_path, encoding=file_encoding) as f:
                        content_fr = f.read()  # Read the file content

                if os.path.isfile(subtitle_file_path) and subtitle_file.endswith("en.txt"):
                    logger.info("Processing file: %s", subtitle_file)
                    file_encoding = detect_encoding(subtitle_file_path)
                    with open(subtitle_file_path, encoding=file_encoding) as f:
                        content_en = f.read()  # Read the file content

        # Insert the series name and subtitle content into the table
        cur.execute(
            """
        INSERT INTO series (serie_name, serie_sub_fr, serie_sub_en) VALUES (?, ?, ?);
        """,
            (series, content_fr, content_en),
        )

        series_list.append(series)

    # Commit the changes
    conn.commit()
    conn.close()

    logger.info("Data has been successfully inserted.")

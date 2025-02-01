import useful_functions_1
import sqlite3
import os

def create_database(db_path):
    # Create the series table with 3 columns: serie_id, serie_name, serie_sub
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
                if os.path.isfile(subtitle_file_path) and subtitle_file.endswith('fr.txt'):
                    print(f"Processing file: {subtitle_file}")
                    file_encoding = useful_functions_1.detect_encoding(subtitle_file_path)
                    with open(subtitle_file_path, 'r', encoding=file_encoding) as f:
                        content_fr = f.read()  # Read the file content

                if os.path.isfile(subtitle_file_path) and subtitle_file.endswith('en.txt'):
                    print(f"Processing file: {subtitle_file}")
                    file_encoding = useful_functions_1.detect_encoding(subtitle_file_path)
                    with open(subtitle_file_path, 'r', encoding=file_encoding) as f:
                        content_en = f.read()  # Read the file content

        # Insert the series name and subtitle content into the table
        cur.execute("""
        INSERT INTO series (serie_name, serie_sub_fr, serie_sub_en) VALUES (?, ?, ?);
        """, (series, content_fr, content_en))
        
        series_list.append(series)

    # Commit the changes
    conn.commit()
    conn.close()

    print("Data has been successfully inserted.")
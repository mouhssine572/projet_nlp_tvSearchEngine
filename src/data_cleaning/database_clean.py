import logging
import os
import sys
import sqlite3
import text_preprocessing
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from config import DB_PATH

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logger = logging.getLogger(__name__)

bdd_path = DB_PATH

try:
    conn = sqlite3.connect(bdd_path)
    cursor = conn.cursor()

    cursor.execute("SELECT serie_id, serie_name, serie_sub_fr, serie_sub_en FROM series;")
    rows = cursor.fetchall()

    for row in rows:
        serie_id, serie_name, serie_sub_fr, serie_sub_en = row
        logger.info("Processing series: %s", serie_name)
        
        # Apply the processing function to clean the paragraphs
        cleaned_text_fr = text_preprocessing.nettoyer_texte(serie_sub_fr, "fr")
        cleaned_text_en = text_preprocessing.nettoyer_texte(serie_sub_en, "en")

        lemmatized_text_fr = text_preprocessing.lemmatize_text(cleaned_text_fr)
        lemmatized_text_en = text_preprocessing.lemmatize_text(cleaned_text_en)
        
        # Update the table with the cleaned text
        cursor.execute(
            "UPDATE series SET serie_sub_fr = ?, serie_sub_en = ? WHERE serie_id = ?",
            (lemmatized_text_fr, lemmatized_text_en, serie_id)
        )

    conn.commit()
except sqlite3.Error as e:
    logger.error("An error occurred: %s", e)
finally:
    if cursor:
        cursor.close()
    if conn:
        conn.close()

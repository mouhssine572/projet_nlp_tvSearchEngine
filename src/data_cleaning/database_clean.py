"""
Retire les mots vides et lemmatise les sous-titres de la base.

Usage (depuis la racine du projet) : python -m src.data_cleaning.database_clean [--db chemin]
"""

import argparse
import logging

from src import utile
from src.config import DB_PATH
from src.data_cleaning import text_preprocessing
from src.utile import StrPath

logger = logging.getLogger(__name__)


def clean_database(db_path: StrPath) -> int:
    """Nettoie et lemmatise les sous-titres français et anglais de chaque série. Renvoie le nombre de séries."""
    text_preprocessing.ensure_nltk_resources()
    conn = utile.connect_to_database(db_path)
    try:
        rows = conn.execute("SELECT serie_id, serie_nom, serie_sub_fr, serie_sub_en FROM series;").fetchall()
        for serie_id, serie_name, serie_sub_fr, serie_sub_en in rows:
            logger.info("Processing series: %s", serie_name)
            text_fr = text_preprocessing.lemmatize_text(text_preprocessing.clean_text(serie_sub_fr, "fr"))
            text_en = text_preprocessing.lemmatize_text(text_preprocessing.clean_text(serie_sub_en, "en"))
            conn.execute(
                "UPDATE series SET serie_sub_fr = ?, serie_sub_en = ? WHERE serie_id = ?;",
                (text_fr, text_en, serie_id),
            )
        conn.commit()
    finally:
        conn.close()
    return len(rows)


def main() -> None:
    parser = argparse.ArgumentParser(description="Nettoie et lemmatise les sous-titres de la base.")
    parser.add_argument("--db", default=DB_PATH, help="base SQLite (défaut : %(default)s)")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    count = clean_database(args.db)
    logger.info("%d series cleaned.", count)


if __name__ == "__main__":
    main()

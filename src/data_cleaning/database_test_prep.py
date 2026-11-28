"""
Crée une petite base de test à partir de quelques séries de la base principale.

Usage (depuis la racine du projet) : python -m src.data_cleaning.database_test_prep [--db chemin] [--out chemin]
"""

import argparse
import logging

from src import utile
from src.config import DB_PATH, TEST_DB_PATH
from src.utile import StrPath

logger = logging.getLogger(__name__)

# Séries copiées par défaut dans la base de test
DEFAULT_TEST_SERIES = [
    "breakingbad",
    "lost",
    "californication",
    "thevampirediaries",
    "thesopranos",
    "prisonbreak",
    "greysanatomy",
    "friends",
    "futurama",
    "dexter",
]

COLUMNS = ("serie_id", "serie_nom", "serie_sub_fr", "serie_sub_en", "serie_kw_fr", "serie_kw_en")


def create_test_database(db_path: StrPath, test_db_path: StrPath, series_names: list[str]) -> int:
    """
    Copie les séries demandées de la base principale dans la base de test (table 'series' créée si besoin).
    Renvoie le nombre de séries copiées.
    """
    columns = ", ".join(COLUMNS)
    placeholders = ", ".join("?" for _ in series_names)

    conn_main = utile.connect_to_database(db_path)
    try:
        rows = conn_main.execute(
            f"SELECT {columns} FROM series WHERE serie_nom IN ({placeholders});", series_names
        ).fetchall()
    finally:
        conn_main.close()

    conn_test = utile.connect_to_database(test_db_path)
    try:
        conn_test.execute("""
            CREATE TABLE IF NOT EXISTS series (
                serie_id INTEGER PRIMARY KEY,
                serie_nom TEXT,
                serie_sub_fr TEXT,
                serie_sub_en TEXT,
                serie_kw_fr TEXT,
                serie_kw_en TEXT
            );
            """)
        conn_test.executemany(
            f"INSERT INTO series ({columns}) VALUES ({', '.join('?' for _ in COLUMNS)});",
            rows,
        )
        conn_test.commit()
    finally:
        conn_test.close()

    logger.info("Test database created at %s with %d series.", test_db_path, len(rows))
    return len(rows)


def main() -> None:
    parser = argparse.ArgumentParser(description="Crée une base de test à partir de la base principale.")
    parser.add_argument("--db", default=DB_PATH, help="base principale (défaut : %(default)s)")
    parser.add_argument("--out", default=TEST_DB_PATH, help="base de test à créer (défaut : %(default)s)")
    parser.add_argument("--series", nargs="+", default=DEFAULT_TEST_SERIES, help="séries à copier")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    create_test_database(args.db, args.out, args.series)


if __name__ == "__main__":
    main()

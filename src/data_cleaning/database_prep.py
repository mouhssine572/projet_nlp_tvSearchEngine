"""
Construit la base SQLite à partir des archives de sous-titres (long).

Usage (depuis la racine du projet) : python -m src.data_cleaning.database_prep [--subtitles dossier] [--db chemin]
"""

import argparse
import logging

from src.config import DB_PATH, SUBTITLES_DIR
from src.data_cleaning import archive_utils, database_builder, subtitle_cleaning
from src.utile import StrPath

logger = logging.getLogger(__name__)


def prepare_database(subtitles_path: StrPath, db_path: StrPath) -> None:
    """Décompresse les archives, regroupe les sous-titres par série et par langue, puis remplit la base."""
    # Step 1: Extract the zipped files
    bad_zip_files = archive_utils.unzip_all_folder(subtitles_path)
    if bad_zip_files:
        logger.warning("The following files could not be decompressed: %s", ", ".join(bad_zip_files))
    else:
        logger.info("All ZIP files were successfully decompressed.")

    # Step 2: Group the subtitles into text files (this takes a lot of time)
    subtitle_cleaning.group_subtitles_by_series(subtitles_path)

    # Step 3: Create the database and insert the grouped subtitles
    database_builder.create_database(db_path)
    database_builder.insert_into_database(db_path, subtitles_path)


def main() -> None:
    parser = argparse.ArgumentParser(description="Construit la base SQLite à partir des sous-titres.")
    parser.add_argument("--subtitles", default=SUBTITLES_DIR, help="dossier des sous-titres (défaut : %(default)s)")
    parser.add_argument("--db", default=DB_PATH, help="base SQLite à créer (défaut : %(default)s)")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    prepare_database(args.subtitles, args.db)


if __name__ == "__main__":
    main()

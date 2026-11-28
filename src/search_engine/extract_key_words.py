"""
Extrait les mots-clés TF-IDF des sous-titres et les enregistre dans la base.

Usage (depuis la racine du projet) : python -m src.search_engine.extract_key_words --lang fr|en [--top-k N]
"""

import argparse
import logging

from src.config import DB_PATH
from src.search_engine import key_words_functions

STOPWORDS_LANGUAGE = {"fr": "french", "en": "english"}


def main() -> None:
    parser = argparse.ArgumentParser(description="Extrait les mots-clés TF-IDF des sous-titres.")
    parser.add_argument("--lang", choices=["fr", "en"], required=True, help="langue des sous-titres")
    parser.add_argument("--top-k", type=int, default=1000, help="nombre de mots-clés par série")
    parser.add_argument("--db", default=DB_PATH, help="base SQLite (défaut : %(default)s)")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    stop_words = key_words_functions.download_stopwords(STOPWORDS_LANGUAGE[args.lang])
    key_words_functions.process_subtitles_to_keywords(
        db_path=args.db,
        stop_words=stop_words,
        subtitle_column=f"serie_sub_{args.lang}",
        keyword_column=f"serie_kw_{args.lang}",
        top_k=args.top_k,
    )


if __name__ == "__main__":
    main()

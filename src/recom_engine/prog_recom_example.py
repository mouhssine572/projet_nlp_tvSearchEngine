"""
Recommandations pour un utilisateur, en ligne de commande.

Usage (depuis la racine du projet) : python -m src.recom_engine.prog_recom_example [--user ID] [--top-n N]
"""

import argparse

from src.config import DB_PATH, EMBEDDINGS_PATHS
from src.recom_engine.prog_recom import recommend_related_series
from src.recom_engine.series_rating import DEFAULT_USER


def main() -> None:
    parser = argparse.ArgumentParser(description="Recommande des séries à un utilisateur.")
    parser.add_argument("--user", default=DEFAULT_USER, help="identifiant de l'utilisateur")
    parser.add_argument("--top-n", type=int, default=10, help="nombre de recommandations")
    parser.add_argument("--db", default=DB_PATH, help="base SQLite (défaut : %(default)s)")
    args = parser.parse_args()

    # Same index as the API: English keywords (the keyword column must match the index folder)
    recommendations = recommend_related_series(
        args.db, "serie_nom", "serie_kw_en", EMBEDDINGS_PATHS["en"], args.top_n, user_id=args.user
    )
    print(f"Top recommendations for {args.user}:")
    for series_name, score in recommendations:
        print(f"Series: {series_name} | Score: {score:.2f}")


if __name__ == "__main__":
    main()

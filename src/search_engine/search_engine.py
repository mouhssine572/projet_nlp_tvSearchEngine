"""
Recherche de séries en ligne de commande.

Usage (depuis la racine du projet) : python -m src.search_engine.search_engine [requête] [--lang fr|en] [--top-n N]
"""

import argparse

from src.config import DB_PATH, INDEX_METHOD, SEARCH_TOP_N
from src.search_engine.indexing import check_index_method, get_index_path, load_or_create_index
from src.search_engine.query_processing import detect_query_language
from src.search_engine.search_engine_functions import search_series


def main() -> None:
    parser = argparse.ArgumentParser(description="Recherche des séries à partir de mots-clés.")
    parser.add_argument("query", nargs="?", help="requête (demandée si absente)")
    parser.add_argument("--lang", choices=["fr", "en"], help="langue de la requête (détectée si absente)")
    parser.add_argument("--top-n", type=int, default=SEARCH_TOP_N, help="nombre de résultats")
    parser.add_argument("--db", default=DB_PATH, help="base SQLite (défaut : %(default)s)")
    args = parser.parse_args()

    query = args.query or input("Enter keywords: ")
    lang = args.lang or detect_query_language(query)
    method = check_index_method(INDEX_METHOD)
    embeddings, rows = load_or_create_index(args.db, lang, method)

    results = search_series(
        query,
        args.db,
        "serie_nom",
        f"serie_kw_{lang}",
        get_index_path(lang, method),
        embeddings,
        rows,
        lang=lang,
        top_n=args.top_n,
        excerpt_column=f"serie_sub_{lang}",
    )

    print(f"Top {len(results)} search results ({lang}):")
    for result in results:
        print(f"Series: {result.serie} | Relevance score: {result.score:.2f} | Keywords: {', '.join(result.keywords)}")
        if result.excerpt:
            print(f"    {result.excerpt}")


if __name__ == "__main__":
    main()

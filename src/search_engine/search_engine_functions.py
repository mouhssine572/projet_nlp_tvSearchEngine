import logging
import sqlite3
from typing import NamedTuple

from fastapi import HTTPException
from txtai.embeddings import Embeddings

from src import utile
from src.config import SEARCH_KEYWORD_BONUS, SEARCH_TOP_N
from src.metadata.tmdb import fetch_metadata
from src.search_engine.indexing import row_index_of
from src.search_engine.query_processing import (
    Lang,
    detect_query_language,
    extract_excerpt,
    normalize_query,
    normalize_word,
)
from src.utile import SeriesRows, StrPath

logger = logging.getLogger(__name__)


class SearchResult(NamedTuple):
    serie: str
    score: float
    keywords: list[str]  # mots-clés de la série présents dans la requête
    excerpt: str | None = None  # extrait des sous-titres autour d'un mot de la requête
    year: int | None = None  # année de première diffusion (métadonnées TMDB)
    genre: str | None = None  # genres séparés par des virgules (métadonnées TMDB)


def fetch_excerpts(
    db_path: StrPath, name_column: str, excerpt_column: str, series_names: list[str], search_terms: dict[str, list[str]]
) -> dict[str, str | None]:
    """Extrait des sous-titres de chaque série, centré sur le premier terme de recherche trouvé."""
    utile.validate_column(name_column)
    utile.validate_column(excerpt_column)
    placeholders = ", ".join("?" for _ in series_names)
    conn = utile.connect_to_database(db_path)
    try:
        rows = conn.execute(
            f"SELECT {name_column}, {excerpt_column} FROM series WHERE {name_column} IN ({placeholders})", series_names
        ).fetchall()
    finally:
        conn.close()
    return {name: extract_excerpt(text, search_terms[name]) for name, text in rows}


# Search function; embeddings and rows can be passed preloaded to avoid reading the index on each call
def search_series(
    query: str,
    db_path: StrPath,
    name_column: str,
    subtitle_column: str,
    index_path: StrPath,
    embeddings: Embeddings | None = None,
    rows: SeriesRows | None = None,
    *,
    lang: Lang | None = None,
    top_n: int = SEARCH_TOP_N,
    keyword_bonus: float = SEARCH_KEYWORD_BONUS,
    excerpt_column: str | None = None,
) -> list[SearchResult]:
    """
    Renvoie les `top_n` séries les plus proches de la requête. La langue est détectée si `lang` est None.
    Si `excerpt_column` est donnée (ex. 'serie_sub_fr'), chaque résultat contient un extrait de sous-titres.
    """
    try:
        if embeddings is None or rows is None:
            embeddings, rows = utile.load_or_create_embeddings(db_path, name_column, subtitle_column, index_path)

        if embeddings is None or not callable(getattr(embeddings, "search", None)):
            raise Exception("Embeddings are not properly initialized or loaded.")

        if lang is None:
            lang = detect_query_language(query)

        # Normalize the query: lowercase, split on spaces and commas, remove stopwords
        query_tokens = normalize_query(query, lang)
        query_keywords = {normalize_word(token) for token in query_tokens}

        # Perform the search in txtai (the raw query is kept if it only contained stopwords)
        results = embeddings.search(" ".join(query_tokens) or query, embeddings.count())

        # Best score of each series (an excerpt index contains several entries per series)
        best_scores: dict[int, float] = {}
        for uid, score in results:
            row_index = row_index_of(uid)
            best_scores[row_index] = max(score, best_scores.get(row_index, score))

        # Create a list of series with their scores
        scored_results = []
        for index, score in best_scores.items():
            series_name, series_keywords_text = rows[index]

            # Series keywords, indexed by their normalized form (no accents) to compare them with the query
            series_keywords = {
                normalize_word(keyword): keyword.strip()
                for keyword in (series_keywords_text or "").split(",")
                if keyword.strip()
            }
            matched = [series_keywords[keyword] for keyword in sorted(query_keywords & series_keywords.keys())]

            # Bonus for each query keyword found among the series keywords
            score = round(score + len(matched) * keyword_bonus, 2)
            scored_results.append(SearchResult(series_name, score, matched))

        # Sort the results by score (highest to lowest) and keep the best ones
        scored_results.sort(key=lambda result: result.score, reverse=True)
        top_results = scored_results[:top_n]

        if excerpt_column and top_results:
            # Look first for the matched keywords, then for the other query words
            search_terms = {result.serie: result.keywords + query_tokens for result in top_results}
            try:
                excerpts = fetch_excerpts(db_path, name_column, excerpt_column, list(search_terms), search_terms)
            except sqlite3.Error as e:
                logger.warning("Excerpts unavailable: %s", e)
                excerpts = {}
            top_results = [result._replace(excerpt=excerpts.get(result.serie)) for result in top_results]

        if top_results:
            try:
                metadata = fetch_metadata(db_path, [result.serie for result in top_results])
            except sqlite3.Error as e:
                logger.warning("Metadata unavailable: %s", e)
                metadata = {}
            for i, result in enumerate(top_results):
                year, genre = metadata.get(result.serie, (None, None))
                top_results[i] = result._replace(year=year, genre=genre)

        return top_results
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error during search: {e}") from e

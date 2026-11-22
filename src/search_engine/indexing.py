"""
Méthodes d'indexation des séries :
- "keywords" : un vecteur par série, calculé sur sa liste de mots-clés TF-IDF ;
- "excerpts" : plusieurs vecteurs par série, calculés sur des extraits de ses sous-titres.
"""
import logging
import os
import pickle
from typing import Literal, get_args

from txtai.embeddings import Embeddings

from src import utile
from src.config import EMBEDDINGS_PATHS, EXCERPT_EMBEDDINGS_PATHS, EXCERPT_WORDS, EXCERPTS_PER_SERIES
from src.search_engine.query_processing import Lang
from src.utile import SeriesRows, StrPath

logger = logging.getLogger(__name__)

IndexMethod = Literal["keywords", "excerpts"]
INDEX_METHODS: tuple[str, ...] = get_args(IndexMethod)


def check_index_method(method: str) -> IndexMethod:
    """Vérifie que la méthode d'indexation existe."""
    if method not in INDEX_METHODS:
        raise ValueError(f"Unknown index method {method!r}, expected one of {INDEX_METHODS}")
    return method


def get_index_path(lang: Lang, method: IndexMethod) -> StrPath:
    """Chemin du fichier pkl de l'index pour une langue et une méthode."""
    return EMBEDDINGS_PATHS[lang] if method == "keywords" else EXCERPT_EMBEDDINGS_PATHS[lang]


def split_into_excerpts(text: str, words_per_excerpt: int, max_excerpts: int) -> list[str]:
    """Découpe le texte en extraits de `words_per_excerpt` mots, répartis sur tout le texte."""
    words = (text or "").split()
    starts = range(0, len(words), words_per_excerpt)
    if len(starts) > max_excerpts:
        # Garde des extraits régulièrement espacés plutôt que seulement le début du texte
        step = len(starts) / max_excerpts
        starts = [starts[int(i * step)] for i in range(max_excerpts)]
    return [" ".join(words[start:start + words_per_excerpt]) for start in starts]


def excerpt_id(row_index: int, excerpt_index: int) -> str:
    """Identifiant d'un extrait dans l'index : '<indice de la série>:<indice de l'extrait>'."""
    return f"{row_index}:{excerpt_index}"


def row_index_of(uid: int | str) -> int:
    """Indice de la série à partir d'un identifiant de l'index (entier ou identifiant d'extrait)."""
    return uid if isinstance(uid, int) else int(str(uid).split(":")[0])


def create_and_save_excerpt_embeddings(db_path: StrPath, name_column: str, subtitle_column: str, keyword_column: str,
                                       pkl_path: StrPath, words_per_excerpt: int = EXCERPT_WORDS,
                                       max_excerpts: int = EXCERPTS_PER_SERIES) -> tuple[Embeddings, SeriesRows]:
    """
    Indexe des extraits de sous-titres de chaque série. Les lignes renvoyées gardent les mots-clés
    de chaque série (nom, mots-clés) pour le bonus de la recherche.
    """
    utile.validate_column(subtitle_column)
    conn = utile.connect_to_database(db_path)
    try:
        cursor = conn.cursor()
        rows = utile.fetch_series_data(cursor, name_column, keyword_column)
        subtitles = dict(utile.fetch_series_data(cursor, name_column, subtitle_column))
    finally:
        conn.close()

    documents = [(excerpt_id(row_index, excerpt_index), excerpt, None)
                 for row_index, (name, _) in enumerate(rows)
                 for excerpt_index, excerpt in enumerate(
                     split_into_excerpts(subtitles.get(name), words_per_excerpt, max_excerpts))]
    logger.info("Indexing %d excerpts of %d series", len(documents), len(rows))

    embeddings = utile.initialize_embeddings()
    embeddings.index(documents)

    with open(pkl_path, "wb") as f:
        pickle.dump({"embeddings": embeddings, "rows": rows}, f)
    return embeddings, rows


def load_or_create_index(db_path: StrPath, lang: Lang, method: IndexMethod,
                         pkl_path: StrPath | None = None) -> tuple[Embeddings, SeriesRows]:
    """Charge l'index de la méthode demandée, ou le crée à partir de la base s'il n'existe pas."""
    check_index_method(method)
    pkl_path = pkl_path or get_index_path(lang, method)
    keyword_column = f"serie_kw_{lang}"
    if method == "keywords":
        return utile.load_or_create_embeddings(db_path, "serie_nom", keyword_column, pkl_path)
    if os.path.exists(pkl_path):
        with open(pkl_path, "rb") as f:
            data = pickle.load(f)
        return data["embeddings"], data["rows"]
    return create_and_save_excerpt_embeddings(db_path, "serie_nom", f"serie_sub_{lang}", keyword_column, pkl_path)

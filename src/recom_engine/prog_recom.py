"""
Recommandation de séries pour un utilisateur.

Si l'utilisateur a bien noté des séries (note >= min_rating), les séries recommandées sont celles qui
ressemblent le plus à ces séries : le score d'une série candidate est la moyenne de ses similarités avec
les séries bien notées, pondérée par leurs notes. Sinon, les séries les plus proches des autres séries
du catalogue sont proposées. Dans les deux cas, les séries déjà notées par l'utilisateur sont exclues.
"""

from txtai.embeddings import Embeddings

from src import utile
from src.config import RECOMMEND_MIN_RATING
from src.recom_engine.series_rating import fetch_rated_series
from src.utile import SeriesRows, StrPath


def similarities(embeddings: Embeddings, rows: SeriesRows, idx: int) -> dict[int, float]:
    """Similarité de la série `idx` avec chacune des autres séries de l'index."""
    results = embeddings.search(rows[idx][1] or rows[idx][0], limit=len(rows))
    return {result_id: score for result_id, score in results if result_id != idx}


def score_from_liked_series(
    embeddings: Embeddings, rows: SeriesRows, liked: dict[int, float], excluded: set[int]
) -> dict[int, float]:
    """Moyenne des similarités avec les séries bien notées, pondérée par leurs notes."""
    total_weight = sum(liked.values())
    scores: dict[int, float] = {}
    for idx, rating in liked.items():
        for result_id, score in similarities(embeddings, rows, idx).items():
            if result_id not in excluded:
                scores[result_id] = scores.get(result_id, 0.0) + score * rating / total_weight
    return scores


def score_from_catalog(embeddings: Embeddings, rows: SeriesRows, excluded: set[int]) -> dict[int, float]:
    """Sans série bien notée : meilleure similarité de chaque série avec une autre série du catalogue."""
    scores: dict[int, float] = {}
    for idx in range(len(rows)):
        if idx not in excluded:
            scores[idx] = max(similarities(embeddings, rows, idx).values(), default=0.0)
    return scores


# embeddings and rows can be passed preloaded to avoid reading the index on each call
def recommend_related_series(
    db_path: StrPath,
    name_column: str,
    subtitle_column: str,
    index_path: StrPath,
    top_n: int = 10,
    embeddings: Embeddings | None = None,
    rows: SeriesRows | None = None,
    *,
    user_id: str,
    min_rating: float = RECOMMEND_MIN_RATING,
) -> list[tuple[str, float]]:
    """Renvoie les `top_n` séries recommandées à l'utilisateur, triées par score décroissant."""
    try:
        if embeddings is None or rows is None:
            embeddings, rows = utile.load_or_create_embeddings(db_path, name_column, subtitle_column, index_path)

        if embeddings is None:
            raise Exception("Embeddings are not properly initialized or loaded.")

        series_index = {row[0]: idx for idx, row in enumerate(rows)}  # Map serie_nom -> index
        ratings = {
            series_index[name]: rating
            for name, rating in fetch_rated_series(db_path, user_id).items()
            if name in series_index
        }
        liked = {idx: rating for idx, rating in ratings.items() if rating >= min_rating}
        excluded = set(ratings)  # series already rated by the user

        if liked:
            scores = score_from_liked_series(embeddings, rows, liked, excluded)
        else:
            scores = score_from_catalog(embeddings, rows, excluded)

        ranked = sorted(scores.items(), key=lambda item: item[1], reverse=True)
        return [(rows[idx][0], float(score)) for idx, score in ranked[:top_n]]
    except Exception as e:
        raise Exception(f"Error during recommendation: {e}") from e

from fastapi import HTTPException
from txtai.embeddings import Embeddings
from src import utile
from src.utile import SeriesRows, StrPath

# Search function; embeddings and rows can be passed preloaded to avoid reading the pkl on each call
def search_series(query: str, db_path: StrPath, name_column: str, subtitle_column: str, pkl_path: StrPath,
                  embeddings: Embeddings | None = None, rows: SeriesRows | None = None) -> list[tuple[str, float]]:
    try:
        if embeddings is None or rows is None:
            embeddings, rows = utile.load_or_create_embeddings(db_path, name_column, subtitle_column, pkl_path)

        if embeddings is None or not callable(getattr(embeddings, "search", None)):
            raise Exception("Embeddings are not properly initialized or loaded.")

        # Preprocess the query to extract keywords
        query_keywords = utile.preprocess_text(query)

        # Perform the search in txtai
        results = embeddings.search(query, 128)

        # Create a list of series with their scores
        scored_results = []
        for result in results:
            series_name = rows[result[0]][0]  # Series name
            score = result[1]

            # Extract keywords from the series
            series_keywords = utile.preprocess_text(rows[result[0]][1])  # Series keywords

            # Calculate a bonus based on the presence of keywords in the series
            bonus = len(query_keywords.intersection(series_keywords)) * 0.3  # Bonus of 0.3 per keyword found
            score += bonus

            score = round(score, 2)

            scored_results.append((series_name, score))

        # Sort the results by score (highest to lowest)
        scored_results.sort(key=lambda x: x[1], reverse=True)

        # Keep only the top 3 series
        top_3_results = scored_results[:3]

        return top_3_results
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error during search: {e}")

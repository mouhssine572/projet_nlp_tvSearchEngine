from txtai.embeddings import Embeddings
from src import utile
from src.utile import SeriesRows, StrPath

# embeddings and rows can be passed preloaded to avoid reading the pkl on each call
def recommend_related_series(db_path: StrPath, name_column: str, subtitle_column: str, pkl_path: StrPath,
                             top_n: int = 10, embeddings: Embeddings | None = None,
                             rows: SeriesRows | None = None) -> list[tuple[str, float]]:
    conn = utile.connect_to_database(db_path)
    cursor = conn.cursor()
    try:
        if embeddings is None or rows is None:
            embeddings, rows = utile.load_or_create_embeddings(db_path, name_column, subtitle_column, pkl_path)

        # Ensure embeddings are properly loaded
        if embeddings is None:
            raise Exception("Embeddings are not properly initialized or loaded.")

        # Fetch ratings data (the 'serie_note' column may not exist yet if no series has been rated)
        cursor.execute("PRAGMA table_info(series);")
        columns = [col[1] for col in cursor.fetchall()]
        ratings = {}
        if 'serie_note' in columns:
            cursor.execute("SELECT serie_nom, serie_note FROM series;")
            ratings = {nom: note for nom, note in cursor.fetchall() if note is not None}

        # Create a mapping of series names to their index in the rows list
        series_index = {row[0]: idx for idx, row in enumerate(rows)}  # Map serie_nom -> index

        recommendations = []
        for serie_nom, idx in series_index.items():
            # Get the subtitle for the current series
            subtitle = rows[idx][1]  # Get the subtitle

            # Query the embeddings for similar series
            similar_series = embeddings.search(subtitle, limit=top_n + 1)  # Use embeddings.search

            # Process the results
            for result in similar_series:
                result_id, score = result  # Unpack the tuple (id, score)
                if result_id != idx:  # Exclude the series itself
                    similar_serie_nom = rows[result_id][0]
                    # Get the rating for the similar series (default to 5.0 if not found)
                    rating = ratings.get(similar_serie_nom, 5.0)
                    # Add the weighted score to recommendations
                    recommendations.append((similar_serie_nom, score * (rating / 10)))

        # Sort and deduplicate recommendations
        recommendations = sorted(recommendations, key=lambda x: x[1], reverse=True)
        unique_recommendations = []
        seen = set()
        for name, score in recommendations:
            if name not in seen:
                unique_recommendations.append((name, score))
                seen.add(name)

        return unique_recommendations[:top_n]

    except Exception as e:
        raise Exception(f"Error during recommendation: {e}")
    finally:
        if conn:
            conn.close()
import txtai
import pandas as pd
import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
import utile

def recommend_related_series(db_path, name_column, subtitle_column, pkl_path, top_n=10):
    conn = utile.connect_to_database(db_path)
    cursor = conn.cursor()
    try:
        # Load or create embeddings using the utility function
        embeddings, rows = utile.load_or_create_embeddings(db_path, name_column, subtitle_column, pkl_path)

        # Ensure embeddings are properly loaded
        if embeddings is None:
            raise Exception("Embeddings are not properly initialized or loaded.")

        # Fetch ratings data
        cursor.execute("SELECT serie_nom, serie_note FROM series;")
        ratings_data = cursor.fetchall()
        ratings_df = pd.DataFrame(ratings_data, columns=["serie_nom", "serie_note"])

        # Create a mapping of series names to their index in the rows list
        series_index = {row[0]: idx for idx, row in enumerate(rows)}  # Map série_nom -> index

        recommendations = []
        for serie_nom, idx in series_index.items():
            # Get the subtitle for the current series
            subtitle = rows[idx][1]  # Récupérer le sous-titre

            # Query the embeddings for similar series
            similar_series = embeddings.search(subtitle, limit=top_n + 1)  # Use embeddings.search

            # Process the results
            for result in similar_series:
                result_id, score = result  # Unpack the tuple (id, score)
                if result_id != idx:  # Exclude the series itself
                    similar_serie_nom = rows[result_id][0]
                    # Get the rating for the similar series (default to 5.0 if not found)
                    rating = ratings_df.loc[ratings_df["serie_nom"] == similar_serie_nom, "serie_note"].fillna(5.0).iloc[0]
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
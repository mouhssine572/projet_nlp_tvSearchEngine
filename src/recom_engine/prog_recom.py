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
        embeddings, rows = utile.load_or_create_embeddings(db_path, name_column, subtitle_column, pkl_path)

        # Fetch ratings data
        cursor.execute("SELECT serie_nom, serie_note FROM series;")
        ratings_data = cursor.fetchall()
        ratings_df = pd.DataFrame(ratings_data, columns=["serie_nom", "serie_note"])

        # Index des séries
        series_index = {row[0]: idx for idx, row in enumerate(rows)}  # Map série_nom -> index

        recommendations = []
        for serie_nom in series_index.keys():
            # Recherche des séries similaires dans l'index txtai
            subtitle = rows[series_index[serie_nom]][1]  # Récupérer le sous-titre
            similar_series = embeddings.query(subtitle, top_n=top_n + 1)
            for result_id, score in similar_series:
                if result_id != series_index[serie_nom]:  # Exclure la série elle-même
                    similar_serie_nom = rows[result_id][0]
                    # Ajouter le score pondéré par la note
                    rating = ratings_df.loc[ratings_df["serie_nom"] == similar_serie_nom, "serie_note"].fillna(5.0).iloc[0]
                    recommendations.append((similar_serie_nom, score * (rating / 10)))

        # Trier et dédupliquer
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

if __name__ == "__main__":
    db_path = '../../data/subtitleData.db'
    name_column = 'serie_nom'
    subtitle_column = 'serie_kw_en'
    pkl_path = '../precomputed_embeddings_en.plk'  # Utiliser uniquement la version anglaise pour les recommandations
    top_n = 10
    
    embeddings, rows = utile.load_or_create_embeddings(db_path, name_column, subtitle_column, pkl_path)
    series_index = {row[0]: idx for idx, row in enumerate(rows)} 

    for serie_nom in series_index.keys():
        subtitle = rows[series_index[serie_nom]][1] 
        similar_series = embeddings.query(subtitle, top_n=top_n + 1)
        print(similar_series)

    """
        rows contient (serie_nom, serie_kw_en)
        rows[0] c'est les serie_nom et rows[1] c'est les serie_kw_en
        """
    """
    db_path = '../../data/subtitleData.db'
    name_column = 'serie_nom'
    subtitle_column = 'serie_kw_en'
    pkl_path = '../precomputed_embeddings_en.plk'  # Utiliser uniquement la version anglaise pour les recommandations
    top_n = 10  # Définir le nombre de recommandations à retourner
    recommendations = recommend_related_series(db_path, name_column, subtitle_column, pkl_path, top_n)
    
    # Extraire les noms des séries recommandées
    series_names = [rec[0] for rec in recommendations]
    
    print("Top recommendations:", series_names)

    """



import txtai
import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
import utile

# Fonction de recherche avec une requête en français
async def rechercher_series(query, db_path, name_column, subtitle_column, pkl_path):
    conn = utile.connect_to_database(db_path)
    cursor = conn.cursor()
    try:
        # Charger ou créer les embeddings
        embeddings, rows = utile.load_or_create_embeddings(db_path, name_column, subtitle_column, pkl_path)

        if embeddings is None or not callable(getattr(embeddings, "search", None)):
            raise Exception("Embeddings are not properly initialized or loaded.")

        # Pré-traiter la requête pour extraire les mots-clés
        query_keywords = utile.preprocess_text(query)

        # Effectuer la recherche dans txtai
        results = embeddings.search(query, 128)

        # Créer une liste des séries avec leurs scores
        scored_results = []
        for result in results:
            serie_nom = rows[result[0]][0]  # Nom de la série
            score = result[1]

            # Extraire les mots-clés de la série
            serie_keywords = utile.preprocess_text(rows[result[0]][1])  # Mots-clés de la série

            # Calculer un bonus basé sur la présence des mots-clés dans la série
            bonus = len(query_keywords.intersection(serie_keywords)) * 0.3  # Bonus de 0.3 par mot-clé trouvé
            score += bonus

            score = round(score, 2)

            scored_results.append((serie_nom, score))

        # Trier les résultats par score (du plus haut au plus bas)
        scored_results.sort(key=lambda x: x[1], reverse=True)

        # Ne conserver que les 3 meilleures séries
        top_3_results = scored_results[:3]

        return top_3_results
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error during search: {e}")
    finally:
        if conn:
            conn.close()

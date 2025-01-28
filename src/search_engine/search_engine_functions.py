"""
import txtai
import sqlite3
import utile


# Fonction de pré-traitement de texte pour extraire les mots-clés
def preprocess_text(text):
    return set(text.lower().split(', '))  # Divise la chaîne de mots-clés en un set

# Fonction pour initialiser l'instance des embeddings txtai
def initialize_embeddings():
    return txtai.embeddings.Embeddings()

# Fonction pour extraire les sous-titres et indexer dans txtai
def index_subtitles(embeddings, rows):
    data = [row[1] for row in rows]  # Extraction des sous-titres
    embeddings.index((i, text, None) for i, text in enumerate(data))

# Fonction principale pour orchestrer le processus
def process_subtitles_with_embeddings(db_path, name_column, subtitle_column):
    # Initialiser les embeddings
    embeddings = initialize_embeddings()
    
    # Connexion à la base de données
    conn = utile.connect_to_database(db_path)
    cursor = conn.cursor()
    
    # Récupérer les données des séries
    rows = utile.fetch_series_data(cursor, name_column, subtitle_column)
    #print(f"{len(rows)} séries récupérées depuis la base de données.")
    
    # Indexer les sous-titres dans txtai
    index_subtitles(embeddings, rows)
    #print("Indexation des sous-titres terminée.")
    
    # Fermer la connexion à la base de données
    conn.close()
    
    return embeddings, rows  # Retourne les embeddings et les données des séries

# Fonction de recherche avec une requête en français
async def rechercher_series(query, db_path, name_column, subtitle_column):
    try : 
        # Initialiser les embeddings et charger les données
        embeddings, rows = process_subtitles_with_embeddings(db_path, name_column, subtitle_column)

        # Pré-traiter la requête pour extraire les mots-clés
        query_keywords = preprocess_text(query)

        # Effectuer la recherche dans txtai
        results = embeddings.search(query, 128)

        # Créer une liste des séries avec leurs scores
        scored_results = []
        for result in results:
            serie_nom = rows[result[0]][0]  # Nom de la série
            score = result[1]
            
            # Extraire les mots-clés de la série
            serie_keywords = preprocess_text(rows[result[0]][1])  # Mots-clés de la série
            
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
"""

import txtai
import pickle
import utile
import os

# Fonction de pré-traitement de texte pour extraire les mots-clés
def preprocess_text(text):
    return set(text.lower().split(', '))  # Divise la chaîne de mots-clés en un set

# Fonction pour initialiser l'instance des embeddings txtai
def initialize_embeddings():
    return txtai.embeddings.Embeddings()

# Fonction pour créer et sauvegarder les embeddings sous forme de fichier pkl
def create_and_save_embeddings(db_path, name_column, subtitle_column, pkl_path):
    # Initialiser les embeddings
    embeddings = initialize_embeddings()

    # Connexion à la base de données
    conn = utile.connect_to_database(db_path)
    cursor = conn.cursor()

    # Récupérer les données des séries
    rows = utile.fetch_series_data(cursor, name_column, subtitle_column)

    # Indexer les sous-titres dans txtai
    data = [row[1] for row in rows]  # Extraction des sous-titres
    embeddings.index((i, text, None) for i, text in enumerate(data))

    # Sauvegarder les embeddings et les données dans un fichier pkl
    with open(pkl_path, 'wb') as f:
        pickle.dump({'embeddings': embeddings, 'rows': rows}, f)

    # Fermer la connexion à la base de données
    conn.close()

    return embeddings, rows

# Fonction principale pour charger ou créer les embeddings
def load_or_create_embeddings(db_path, name_column, subtitle_column, pkl_path):
    if os.path.exists(pkl_path):
        # Charger les embeddings à partir du fichier pkl
        with open(pkl_path, 'rb') as f:
            data = pickle.load(f)
        return data['embeddings'], data['rows']
    else:
        # Créer et sauvegarder les embeddings
        return create_and_save_embeddings(db_path, name_column, subtitle_column, pkl_path)

# Fonction de recherche avec une requête en français
async def rechercher_series(query, db_path, name_column, subtitle_column, pkl_path):
    try:
        # Charger ou créer les embeddings
        embeddings, rows = load_or_create_embeddings(db_path, name_column, subtitle_column, pkl_path)

        # Pré-traiter la requête pour extraire les mots-clés
        query_keywords = preprocess_text(query)

        # Effectuer la recherche dans txtai
        results = embeddings.search(query, 128)

        # Créer une liste des séries avec leurs scores
        scored_results = []
        for result in results:
            serie_nom = rows[result[0]][0]  # Nom de la série
            score = result[1]

            # Extraire les mots-clés de la série
            serie_keywords = preprocess_text(rows[result[0]][1])  # Mots-clés de la série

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

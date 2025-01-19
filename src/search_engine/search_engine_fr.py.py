
import txtai
import sqlite3

# Initialiser l'instance des embeddings
embeddings = txtai.embeddings.Embeddings()

# Connexion à la base de données SQLite
conn = sqlite3.connect('../../data/subtitleData.db')
cursor = conn.cursor()

# Récupérer les données des séries (sous-titres et noms)
cursor.execute("SELECT serie_nom, serie_kw_fr FROM series;")
rows = cursor.fetchall()

# Indexer les sous-titres dans txtai
data = []
for row in rows:
    serie_nom, serie_sub_fr = row
    data.append(serie_sub_fr)

# Indexer les sous-titres dans txtai (en utilisant la série comme identifiant)
embeddings.index((i, text, None) for i, text in enumerate(data))

# Fonction de pré-traitement de texte pour extraire les mots-clés
def preprocess_text(text):
    return set(text.lower().split(', '))  # Divise la chaîne de mots-clés en un set

# Fonction de recherche avec une requête en français
def rechercher_series(query):
    # Pré-traiter la requête pour extraire les mots-clés
    query_keywords = preprocess_text(query)

    # Effectuer la recherche dans txtai
    results = embeddings.search(query, 20)  # Limite à 20 résultats

    # Créer une liste des séries avec leurs scores
    scored_results = []
    for result in results:
        serie_nom = rows[result[0]][0]  # Nom de la série
        score = result[1]
        
        # Extraire les mots-clés de la série
        serie_keywords = preprocess_text(rows[result[0]][1])  # Mots-clés de la série
        
        # Calculer un bonus basé sur la présence des mots-clés dans la série
        bonus = len(query_keywords.intersection(serie_keywords)) * 0.2  # Bonus de 0.2 par mot-clé trouvé
        score += bonus
        
        scored_results.append((serie_nom, score))

    # Trier les résultats par score (du plus haut au plus bas)
    scored_results.sort(key=lambda x: x[1], reverse=True)

    # Ne conserver que les 3 meilleures séries
    top_3_results = scored_results[:128]

    # Afficher les 3 meilleures séries
    print(f"Query: {query}")
    print("Top 3 résultats de recherche:")
    for serie_nom, score in top_3_results:
        print(f"Série: {serie_nom} | Score de pertinence: {score:.4f}")

# Demander à l'utilisateur d'entrer une requête
query = input("Entrez les mots-clés : ")

# Effectuer la recherche avec la requête de l'utilisateur
rechercher_series(query)

# Fermer la connexion à la base de données
conn.close()
